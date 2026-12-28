from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest

from storygame.runtime import draft_wire
from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.capture import WorldCapture
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.delivery_text import resolve_delivery_text, true_fact_ids
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw
from tests.test_observation_mode import _state_at
from tests.test_observation_open_step import _real_capture

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
OPEN_IDS = ("k_sl_1a_f_r1",)  # k_sl_1a_b_r0w is the witnessed card recovery, not an open-drawer reply
OPEN_TEXT = story_text("claim:k_sl_1a_f_r1.text", package=PACKAGE)
CLOSE_ID = "k_sl_1a_f_r3"
CLOSE_TEXT = story_text("claim:k_sl_1a_f_r3.text", package=PACKAGE)
GAP_FACT = "drawer_gap_pointed_out"
OPENED_FACT = "drawer_opened"
CARD_FACT = "key_evidence_recovered"
STORYLET = "SL-1A-F"
CARD_FIND = "k_sl_1a_b_r0"
RAM_EVENT = "officer_rams_drawer_1a"
RAM_TEXT = story_text("beat:officer_rams_drawer_1a.say[0].text", package=PACKAGE)
BARE_DRAWER_COMMANDS = (
    "Inspect the drawer.",
    "Examine the drawer.",
    "Search the drawer.",
    "Check the drawer.",
    "Look at the drawer.",
    "Study the drawer.",
    "Examine the carved initials.",
    "Examine my initials.",
)
COMMANDS = (
    "Turn on the phone.",
    "Unlock the phone.",
    "Type in the password.",
    sw("Type the password into $friend.first's phone."),
    "Turn off the phone.",
    "Greet the officer.",
    sw("Ask the officer where Dr. $friend.last is."),
)


def _handoff(state: RuntimeState, command: str):
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, command)
    return uniquely_matched_authored_handoff(command, projection.reveal_universe)


def _gap_state() -> RuntimeState:
    state = _state_at("kitchen")
    state.active_event_ids.add(STORYLET)
    return state


def _set_fact(state: RuntimeState, predicate: str, value: bool) -> None:
    state.facts.assert_fact(Fact(predicate=predicate, subject="story", value=str(value).lower()))


def _true_fact_ids(knowledge_id: str) -> set[str]:
    knowledge = next(item for item in PACKAGE.knowledge.knowledge if item.id == knowledge_id)
    return {operation.fact_id for operation in knowledge.establishes}


def test_opening_the_drawer_shows_contents_and_no_gap() -> None:
    entries = {item.id: item for item in PACKAGE.knowledge.knowledge}
    for knowledge_id in OPEN_IDS:
        entry = entries[knowledge_id]
        assert entry.delivery_text == OPEN_TEXT
        assert "gap" not in entry.delivery_text.lower()
        assert "lower edge" not in entry.delivery_text.lower()
        assert OPENED_FACT in _true_fact_ids(knowledge_id)
        assert GAP_FACT not in _true_fact_ids(knowledge_id)


def test_the_opened_drawer_reveal_shows_everything_neatly_arranged() -> None:
    assert OPEN_TEXT.startswith(
        sw(
            "The drawer slides out. Everything in it is arranged the way $friend always keeps it: the pens lined up side by side, the binder clips gathered in one corner, the spare batteries in a tidy row, the stapler squared to the front edge. Nothing in it has been touched."  # noqa: E501
        )
    )
    assert all(name in OPEN_TEXT for name in ("stapler", "spare batteries", "pens", "binder clips"))


def test_the_opened_drawer_reveal_ends_with_the_initials_beside_the_handle() -> None:
    assert OPEN_TEXT.endswith(
        sw(
            sw(
                "Beside the handle, three letters are scratched small enough to miss: $player.ini"
                "tials.upper. The cuts are pale and new. They are $player's initials, and $player"
                " did not make them."
            )  # noqa: E501
        )
    )
    assert "drawer_initials_found" in _true_fact_ids("k_sl_1a_f_r1")


def test_the_opened_drawer_reveal_withholds_the_gap_and_the_staging() -> None:
    lowered = OPEN_TEXT.casefold()
    assert not any(word in lowered for word in ("gap", "lower edge", "stage", "searched", "rifled", "card"))


@pytest.mark.parametrize("item_id", ("drawer_pens", "drawer_binder_clips", "drawer_stapler", "drawer_spare_batteries"))
def test_each_drawer_item_is_declared_with_a_description(item_id: str) -> None:
    item = next(item for item in PACKAGE.world.items if item.id == item_id)
    assert item.description
    assert len(item.description) <= 300
    assert world_for(PACKAGE, RuntimeState.bootstrap(PACKAGE).facts).parent(item_id) == "friend_drawer"
    drawer = next(item for item in PACKAGE.world.items if item.id == "friend_drawer")
    assert drawer.contents == []


def test_the_drawer_item_description_reaches_the_request_when_the_command_names_it() -> None:
    state = _state_at("kitchen")
    assert world_for(state.package, state.facts).set_axis("friend_drawer", "open").ok
    requests = []
    reply = deepcopy(draft_wire.EXAMPLE)
    reply["prose"] = "I examine the stapler."
    reply["attempt"] = {"about": ["stapler"], "relocates": []}
    reply["changes"] = []

    def model(request):
        requests.append(request)
        if request.kind == "review":
            return json.dumps({"answers_command": "yes", "conflicts": [], "changes_match": "yes"})
        return json.dumps(reply)

    run_draft_line(state, "Examine the stapler.", model)
    _system, user = draft_wire.render_draft(requests[0].payload)
    things = user.split("\n\nTHINGS:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    stapler = next(line for line in things if line.startswith("- stapler."))
    pens = next(line for line in things if line.startswith("- pens."))
    assert "Its magazine is full." in stapler
    assert "Description:" not in pens


def _shipped_turn_prompt_for_drawer_command(monkeypatch: pytest.MonkeyPatch, command: str) -> str:
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://w.example")
    _state, provider, _record = _real_capture(monkeypatch, "Open the drawer.", {"opens_container": True})
    monkeypatch.setattr(
        CloudflareTurnProvider,
        "_request_item_facts",
        lambda _self, _payload: {"refers": ["stapler"] if "stapler" in command.casefold() else [], "same_as": {}},
    )

    def ask(_state: object, questions: dict[str, object]) -> dict[str, dict[str, float]]:
        return {key: {"noul": 0.0} for key in questions}

    WorldCapture(provider, ask).before_turn(command)
    return provider._section_user_prompt({})


def test_shipped_turn_examine_prompt_carries_the_item_description(monkeypatch: pytest.MonkeyPatch) -> None:
    prompt = _shipped_turn_prompt_for_drawer_command(monkeypatch, "Examine the stapler.")
    things = prompt.split("\n\nTHINGS:\n", 1)[1].split("\n\n", 1)[0]
    stapler = next(line for line in things.splitlines() if line.startswith("- stapler."))
    pens = next((line for line in things.splitlines() if line.startswith("- pens.")), None)

    assert " Description: A heavy gray desk stapler" in stapler
    assert "Its magazine is full." in stapler
    assert pens is None or "Description:" not in pens


def test_shipped_turn_prompt_omits_description_when_command_does_not_name_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompt = _shipped_turn_prompt_for_drawer_command(monkeypatch, "Look around.")
    things = prompt.split("\n\nTHINGS:\n", 1)[1].split("\n\n", 1)[0]

    assert " Description:" not in things


def test_shipped_turn_description_follows_the_place_part(monkeypatch: pytest.MonkeyPatch) -> None:
    prompt = _shipped_turn_prompt_for_drawer_command(monkeypatch, "Examine the stapler.")
    things = prompt.split("\n\nTHINGS:\n", 1)[1].split("\n\n", 1)[0]
    stapler = next(line for line in things.splitlines() if line.startswith("- stapler."))
    description = next(item.description for item in PACKAGE.world.items if item.id == "drawer_stapler")

    assert stapler.startswith("- stapler. Place: drawer. Description: " + description)


def test_opening_after_reading_the_initials_does_not_repeat_them() -> None:
    item = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_1a_f_r1")
    assert resolve_delivery_text(item, true_fact_ids(RuntimeState.bootstrap(PACKAGE).facts)) == OPEN_TEXT
    short_text = resolve_delivery_text(item, {"drawer_initials_found"})
    assert isinstance(short_text, str)
    assert sw("$player.initials.upper") not in short_text
    assert "initials" not in short_text
    assert "scratched" not in short_text
    assert "Nothing in it has been touched." in short_text
    assert OPEN_TEXT.startswith(short_text)
    assert len(item.delivery_variants) == 1
    assert item.delivery_variants[0].requires == ("drawer_initials_found",)


def test_reading_the_initials_first_then_opening_delivers_the_short_text() -> None:
    state = _gap_state()
    _set_fact(state, "drawer_initials_found", True)
    _set_fact(state, CARD_FACT, False)
    handoff = _handoff(state, "Open the drawer.")
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_1a_f_r1"
    assert sw("$player.initials.upper") not in handoff.delivery_text

    state = _gap_state()
    _set_fact(state, "drawer_initials_found", False)
    _set_fact(state, CARD_FACT, False)
    handoff = _handoff(state, "Open the drawer.")
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_1a_f_r1"
    assert sw("$player.initials.upper") in handoff.delivery_text


@pytest.mark.parametrize("command", ("Close the drawer.", "Shut the drawer.", "Push the drawer closed."))
def test_closing_the_drawer_after_opening_finds_the_gap(command: str) -> None:
    state = _gap_state()
    _set_fact(state, OPENED_FACT, True)
    _set_fact(state, CARD_FACT, False)
    handoff = _handoff(state, command)
    assert handoff is not None
    assert handoff.candidate.id == CLOSE_ID
    assert handoff.delivery_text == CLOSE_TEXT
    assert _true_fact_ids(CLOSE_ID) == {GAP_FACT}


def test_closing_without_opening_finds_nothing() -> None:
    state = _gap_state()
    _set_fact(state, OPENED_FACT, False)
    assert any(item.id == CLOSE_ID for item in PACKAGE.knowledge.knowledge)
    handoff = _handoff(state, "Close the drawer.")
    candidate_ids = {
        candidate.id
        for candidate in KnowledgeProjector().project(state, PLAYER_AUDIENCE, "Close the drawer.").candidates
    }
    assert handoff is None or handoff.candidate.id != CLOSE_ID
    assert CLOSE_ID not in candidate_ids


def test_closing_after_the_card_is_recovered_finds_nothing_control() -> None:
    state = _gap_state()
    _set_fact(state, OPENED_FACT, True)
    _set_fact(state, CARD_FACT, True)
    handoff = _handoff(state, "Close the drawer.")
    assert handoff is None or handoff.candidate.id != CLOSE_ID


@pytest.mark.parametrize("command", BARE_DRAWER_COMMANDS)
def test_bare_examine_gives_no_gap_before_the_drawer_is_closed(command: str) -> None:
    before = _gap_state()
    _set_fact(before, GAP_FACT, False)
    handoff = _handoff(before, command)
    assert handoff is None or handoff.candidate.id != "k_sl_1a_f_r2"
    after = _gap_state()
    _set_fact(after, GAP_FACT, True)
    handoff = _handoff(after, command)
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_1a_f_r2"


@pytest.mark.parametrize("command", ("Search under the drawer.", "Feel beneath the drawer."))
def test_searching_under_the_drawer_still_finds_the_card_control(command: str) -> None:
    state = _gap_state()
    state.active_event_ids.add("SL-1A-E")
    _set_fact(state, OPENED_FACT, False)
    handoff = _handoff(state, command)
    assert handoff is not None
    assert handoff.candidate.id == CARD_FIND


def test_drawer_opened_is_declared_everywhere_and_the_storylet_has_three_realizations() -> None:
    route = next(route for route in PACKAGE.storylet_routes.storylets if route.id == STORYLET)
    assert OPENED_FACT in {fact.id for fact in PACKAGE.knowledge.facts}
    assert OPENED_FACT in set(PACKAGE.world.facts)
    assert OPENED_FACT in {
        operation.fact_id
        for storylet in PACKAGE.storylet_routes.storylets
        for realization in storylet.realizations
        for operation in realization.operations
    }
    assert [option.id for option in route.realizations] == [
        "SL-1A-F-R1",
        "SL-1A-F-R2",
        "SL-1A-F-R3",
    ]


def test_officer_rams_the_drawer_event_is_declared() -> None:
    event = next(event for event in PACKAGE.pacing.events if event.id == RAM_EVENT)
    assert event.scene_id == "1A"
    assert event.trailing is True
    assert event.at_turn == 8
    assert {(condition.fact_id, condition.equals) for condition in event.when} == {
        ("patrol_in_house", True),
        (GAP_FACT, False),
        (CARD_FACT, False),
    }
    assert [(effect.fact_id, effect.equals) for effect in event.effects] == [(GAP_FACT, True)]
    assert len(event.realizations) == 1
    assert event.realizations[0].verbatim is True
    assert event.realizations[0].text == RAM_TEXT
    assert "card" not in event.realizations[0].text.casefold()


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _run_scene_1a(monkeypatch: pytest.MonkeyPatch, *, turns: int, gap_found: bool = False):
    state = RuntimeState.bootstrap(PACKAGE)
    if gap_found:
        _set_fact(state, GAP_FACT, True)
    observations: list[str] = []

    def open_request(_request, **_kwargs: object) -> _Response:
        observations.append(world_for(PACKAGE, state.facts).parent("officer"))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    engine.narration_validator.validate = lambda *_args, **_kwargs: None
    engine.opening()
    proposals = [engine.turn(command, clock_seconds=1) for command in (*COMMANDS, "Wait and observe.")[:turns]]
    return state, observations, proposals


def _texts(proposal: object) -> tuple[str, ...]:
    return tuple(segment.text for segment in proposal.segments)


def test_officer_rams_the_drawer_when_nobody_found_the_gap(monkeypatch: pytest.MonkeyPatch) -> None:
    state, observations, proposals = _run_scene_1a(monkeypatch, turns=8)
    assert RAM_EVENT in state.fired_event_ids
    assert Fact(predicate=GAP_FACT, subject="story", value="true") in state.facts.asserted
    assert _texts(proposals[-1])[-1] == RAM_TEXT
    assert _texts(proposals[-1]).count(RAM_TEXT) == 1
    assert observations[-1] == "kitchen"


def test_officer_does_not_ram_the_drawer_after_the_gap_is_found_control(monkeypatch: pytest.MonkeyPatch) -> None:
    state, _observations, proposals = _run_scene_1a(monkeypatch, turns=8, gap_found=True)
    assert RAM_EVENT not in state.fired_event_ids
    assert all(RAM_TEXT not in _texts(proposal) for proposal in proposals)


@pytest.mark.parametrize("turns", (5, 6, 7))
def test_officer_does_not_ram_the_drawer_before_turn_8_control(monkeypatch: pytest.MonkeyPatch, turns: int) -> None:
    state, _observations, _proposals = _run_scene_1a(monkeypatch, turns=turns)
    assert RAM_EVENT not in state.fired_event_ids


def test_scene_1a_budget_pins_are_untouched_control() -> None:
    budget = json.loads((Path(__file__).parent / "fixtures/deep_turn_budget.json").read_text(encoding="utf-8"))
    scene = budget["scenes"]["1A"]
    assert scene["narration_chars"] == 5485
    assert scene["narration_chars_all_alternates"] == 5597
