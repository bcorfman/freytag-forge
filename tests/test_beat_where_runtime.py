from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.capture import WorldCapture
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactPredicate, PacingEvent, PacingRealization
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
EFFECT = Fact(predicate="where_pressure", subject="story", value="true")


def _package(*, realizations=None, where="kitchen"):
    if realizations is None:
        realizations = (PacingRealization(text="The kitchen pressure arrives.", verbatim=True),)
    event = PacingEvent(
        id="where_pressure",
        scene_id="1A",
        at_turn=1,
        effects=(FactPredicate(fact_id="where_pressure", equals=True),),
        where=where,
        realizations=realizations,
    )
    pacing = PACKAGE.pacing.model_copy(update={"events": (event,)})
    return PACKAGE.model_copy(update={"pacing": pacing})


def _reply(*, changes=(), prose=sw("$player.first studies the kitchen.")) -> str:  # noqa: B008
    return json.dumps(
        {
            "prose": prose,
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": list(changes),
            "commitments": [],
            "discovery": None,
        }
    )


def _draft(state: RuntimeState, *, changes=()):
    return run_draft_line(state, "Walk there.", lambda _request: _reply(changes=changes))


def test_where_beat_waits_and_fires_once() -> None:
    state = RuntimeState.bootstrap(_package())
    first = _draft(
        state,
        changes=({"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")},),
    )

    assert first.records[0].stop is None
    assert world_for(state.package, state.facts).area("player") == "outside_house"
    assert "where_pressure" not in state.fired_event_ids
    assert EFFECT not in state.facts.asserted
    assert state.last_turn_delivery.complication_text is None

    _draft(state, changes=({"op": "place", "thing": sw("$player.first"), "to": "kitchen", "by": sw("$player.first")},))
    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."

    _draft(state)
    assert list(state.fired_event_ids).count("where_pressure") == 1
    assert list(state.facts.asserted).count(EFFECT) == 1


def test_where_beat_is_judged_after_the_move() -> None:
    state = RuntimeState.bootstrap(_package())
    result = _draft(
        state,
        changes=({"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")},),
    )

    assert result.records[0].changes[0].thing == "player"
    assert "where_pressure" not in state.fired_event_ids
    assert EFFECT not in state.facts.asserted
    assert state.last_turn_delivery.complication_text is None


def test_beat_realization_effect_guard_is_consistent_with_where() -> None:
    realizations = (
        PacingRealization(
            text="The guarded pressure arrives.",
            when=(FactPredicate(fact_id="where_pressure", equals=True),),
            verbatim=True,
        ),
        PacingRealization(text="The fallback pressure arrives.", verbatim=True),
    )

    for where in (None, "kitchen"):
        state = RuntimeState.bootstrap(_package(where=where, realizations=realizations))
        RuntimeEngine(
            state, lambda _command: {"segments": [{"kind": "narration", "text": "The house is quiet."}]}
        ).turn("Search the kitchen.")

        assert state.last_turn_delivery.complication_text == "The guarded pressure arrives."


def test_where_beat_shows_elsewhere() -> None:
    package = _package(
        realizations=(
            PacingRealization(
                text="The kitchen pressure arrives.",
                elsewhere="Somewhere else, the kitchen pressure goes unnoticed.",
                verbatim=True,
            ),
        )
    )
    state = RuntimeState.bootstrap(package)
    assert world_for(package, state.facts).move("player", "outside_house").ok

    RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The yard is quiet."}]}).turn(
        "Search the yard."
    )

    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "Somewhere else, the kitchen pressure goes unnoticed."


def test_where_beat_counts_a_sub_area_as_inside() -> None:
    package = _package(where="friend_home")
    state = RuntimeState.bootstrap(package)

    RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The kitchen is warm."}]}).turn(
        "Search the kitchen."
    )

    assert "where_pressure" in state.fired_event_ids
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."


def test_where_beat_works_in_todays_game() -> None:
    state = RuntimeState.bootstrap(_package())
    engine = RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The house is quiet."}]})

    proposal = engine.turn("Search the kitchen.")

    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."
    assert proposal.segments[-1].text == "The kitchen pressure arrives."


def test_narrated_move_out_of_where_makes_a_beat_wait(monkeypatch) -> None:
    state = RuntimeState.bootstrap(_package())
    narrator = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    capture_provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )

    class _Response:
        def __init__(self, payload):
            self.payload = json.dumps(payload).encode()

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return self.payload

    def open_request(request, **_kwargs):
        payload = json.loads(request.data)
        system = payload["system"]
        if "You match names in a story game." in system:
            reply = {"refers": [], "same_as": {}}
        elif "You keep track of things in a story." in system:
            reply = {
                "segments": [{"kind": "narration", "text": sw("$player.first walks outside.")}],
                "item_facts": {sw("$player.first"): {"place": "outside the house"}},
            }
        else:
            reply = {"segments": [{"kind": "narration", "text": sw("$player.first walks outside.")}]}
        return _Response(reply)

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    capture = WorldCapture(
        capture_provider,
        lambda _state, questions: {question: True for question in questions},
    )
    proposal = RuntimeEngine(state, narrator, capture=capture).turn("Walk outside.")

    assert world_for(state.package, state.facts).area("player") == "outside_house"
    assert "where_pressure" not in state.fired_event_ids
    assert EFFECT not in state.facts.asserted
    assert all(segment.text != "The kitchen pressure arrives." for segment in proposal.segments)
