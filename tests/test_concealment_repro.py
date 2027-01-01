"""Characterization of the memory-card discovery, custody, and visibility paths."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CARD_NAME = sw("$friend.first's $key_evidence.noun")


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _narration_response(text: str = "The scene continues.") -> dict[str, str]:
    return {"narration": json.dumps({"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []})}


def _discovered_state(monkeypatch: pytest.MonkeyPatch) -> tuple[RuntimeState, list[dict[str, object]]]:
    requests: list[dict[str, object]] = []

    def urlopen(request: object, **_kwargs: object) -> _Response:
        requests.append(json.loads(request.data))
        return _Response(_narration_response())

    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", urlopen)
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    world = world_for(PACKAGE, state.facts)
    assert {
        "hidden": world.is_hidden("key_evidence"),
        "parent": world.parent("key_evidence"),
        "relation": world.relation("key_evidence"),
        "visible": world.is_visible("key_evidence"),
    } == {"hidden": True, "parent": "friend_drawer", "relation": "under", "visible": False}

    result = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    ).turn("Search the gap beneath the drawer.")

    assert result.selected_knowledge_ids == ("k_sl_1a_b_r0",)
    return state, requests


def _card_facts(state: RuntimeState) -> tuple[tuple[str, str | None, str | None, str | None], ...]:
    return tuple(
        sorted(
            (fact.predicate, fact.subject, fact.object, fact.value)
            for fact in state.facts.asserted
            if fact.subject == "key_evidence" or fact.predicate == "key_evidence_recovered"
        )
    )


def test_discovery_removes_hidden_fact_and_carries_card(monkeypatch: pytest.MonkeyPatch) -> None:
    state, requests = _discovered_state(monkeypatch)
    world = world_for(PACKAGE, state.facts)

    assert _card_facts(state) == (
        ("key_evidence_recovered", "story", None, "true"),
        ("wk_first_parent", "key_evidence", None, "friend_drawer"),
        ("wk_first_relation", "key_evidence", None, "under"),
        ("wk_parent", "key_evidence", None, "player"),
        ("wk_place_text", "key_evidence", None, sw("with $player.first")),
        ("wk_relation", "key_evidence", None, "carried_by"),
        ("wk_was_hidden", "key_evidence", None, "true"),
    )
    assert {
        "hidden": world.is_hidden("key_evidence"),
        "parent": world.parent("key_evidence"),
        "relation": world.relation("key_evidence"),
        "holder": world.holder("key_evidence"),
        "visible": world.is_visible("key_evidence"),
    } == {
        "hidden": False,
        "parent": "player",
        "relation": "carried_by",
        "holder": "player",
        "visible": True,
    }
    assert len(requests) == 1


def test_item_facts_move_card_without_rehiding(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _requests = _discovered_state(monkeypatch)
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )

    taken, take_issues = provider.apply_item_facts(
        {CARD_NAME: {"held_by": sw("$player.first")}},
        player_input=sw("$player.first pockets the $key_evidence.noun."),
        story=sw("$player.first pockets the $key_evidence.noun."),
    )
    world = world_for(PACKAGE, state.facts)
    assert take_issues == []
    assert taken[CARD_NAME]["place"] == sw("$player.first")
    assert (world.parent("key_evidence"), world.relation("key_evidence"), world.is_hidden("key_evidence")) == (
        "player",
        "carried_by",
        False,
    )

    under_seat, under_issues = provider.apply_item_facts(
        {CARD_NAME: {"place": "passenger seat", "under": True}},
        player_input=sw("$player.first hides the card under the passenger seat."),
        story=sw("$player.first hides the card under the passenger seat."),
    )
    world = world_for(PACKAGE, state.facts)
    assert under_issues == []
    assert under_seat[CARD_NAME]["place"] == "passenger seat"
    assert (world.parent("key_evidence"), world.relation("key_evidence"), world.is_hidden("key_evidence")) == (
        "truck_passenger_seat",
        "under",
        False,
    )
    assert world.is_visible("key_evidence")


def test_unresolved_glovebox_is_created_as_normal_container_move(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _requests = _discovered_state(monkeypatch)

    def urlopen(_request: object, **_kwargs: object) -> _Response:
        return _Response({"same_as": {"glovebox": "new"}, "kind": {"glovebox": "thing"}})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", urlopen)
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )

    facts, issues = provider.apply_item_facts(
        {CARD_NAME: {"place": "glovebox"}},
        player_input=sw("$player.first hides the card in the glovebox."),
        story=sw("$player.first hides the card in the glovebox."),
    )
    world = world_for(PACKAGE, state.facts)
    glovebox = world.resolve("glovebox")

    assert issues == []
    assert facts[CARD_NAME]["place"] == "glovebox"
    assert glovebox is not None
    assert world.parent("key_evidence") == glovebox
    assert world.relation("key_evidence") == "in"
    assert not world.is_hidden("key_evidence")
    assert world.is_visible("key_evidence")


def test_authored_place_operation_cannot_restore_discovery_hidden_fact(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _requests = _discovered_state(monkeypatch)
    world = world_for(PACKAGE, state.facts)

    result = world.place("key_evidence", "friend_drawer", under=True)

    assert result.ok
    assert not world.is_hidden("key_evidence")
    assert not any(fact.predicate == "wk_hidden" and fact.subject == "key_evidence" for fact in state.facts.asserted)
    assert not hasattr(world, "hide")


def test_1b_narrator_request_omits_carried_card_and_npc_card_knowledge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, requests = _discovered_state(monkeypatch)
    state.current_scene_id = "1B"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "1B")
    apply_scene_placements(PACKAGE, state.facts, "1B")
    world = world_for(PACKAGE, state.facts)
    assert world.parent("key_evidence") == "player"
    assert world.is_visible("key_evidence")

    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    assembled = provider.assemble_turn_prompt(sw("Talk to $theorist.first."))
    speaker_context = assembled["context"]["knowledge_context"]["speakers"]
    assert speaker_context["theorist"] == {"sayable_knowledge": []}
    assert CARD_NAME.casefold() not in json.dumps(speaker_context).casefold()

    provider(sw("Talk to $theorist.first."))
    narrator_request = requests[-1]
    user_prompt = narrator_request["user"]
    assert sw("- $player.first. Place: Los Angeles park.") in user_prompt
    for clue_name in (sw("$route_clue.noun.cap"), sw("handwritten $coded_clue.noun"), sw("$friend.first's photograph")):
        assert clue_name.casefold() not in user_prompt.casefold()
    assert CARD_NAME.casefold() not in user_prompt.casefold()
