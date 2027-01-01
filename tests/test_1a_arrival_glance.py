from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))

OPENING = sw(
    "$friend's text came in a little after 4:00am, lost among the emergency alerts that already had $player up too early. When she finally found $friend's message among the others, her stomach dropped. Every call back failed, and she told herself what she could: the networks were swamped, the whole city was shouting at once, and a dead line meant nothing by itself. Panic would not get her there any faster. She ran for her truck anyway, and she drove as hard as the streets allowed, past sirens, ambulances, police cars, and intersections blocked for no reason anyone would explain, keeping her hands steady on the wheel and her mind off the worst answers. When she got to $friend's place, she knocked hard. The front door was unlocked, and she let herself in — making herself walk into the kitchen instead of bursting through it."  # noqa: E501
)  # noqa: E501
STEADY = story_text("beat:player_steadies_1a.say[0].text", package=PACKAGE)
DEDUCTION = story_text("claim:k_sl_1a_a_r1.text", package=PACKAGE)
WITHHELD = [
    "splinter",
    "outward",
    "lukewarm",
    "Saturday",
    "birthday",
    sw("$player.initials.upper"),
    "initials",
    "carved",
    "gap",
    "phone",
    "card",
    "deadbolt",
]


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _neutral_provider(_command: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": "The house remains quiet."}]}


def _texts(proposal: object) -> tuple[str, ...]:
    return tuple(segment.text for segment in proposal.segments)


def _has_fact(state: RuntimeState, fact_id: str, value: bool) -> bool:
    expected = str(value).lower()
    return Fact(predicate=fact_id, subject="story", value=expected) in state.facts.asserted


def _engine(monkeypatch) -> tuple[RuntimeState, RuntimeEngine]:
    captured: list[str] = []
    engine = _cloudflare_engine(monkeypatch, captured)
    engine.opening()
    return engine.state, engine


def _cloudflare_engine(monkeypatch, captured: list[str]) -> RuntimeEngine:
    def open_request(request, **_kwargs: object) -> _Response:
        captured.append(request.data.decode())
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    return RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )


def test_entry_text_is_the_opening_then_the_glance() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    assert entry.startswith(OPENING)
    assert len(entry.strip().split("\n\n")) == 3
    assert entry.endswith("\n\n")


def test_the_glance_names_the_room_and_withholds_every_meaning() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    glance = entry.split(OPENING, 1)[1].strip()
    assert all(word in glance for word in ("workstation", "chair", "tablet", "manuscript pages", "lightly steaming"))
    assert not any(word in glance.casefold() for word in WITHHELD)
    lowered = entry.casefold()
    assert all(word not in lowered for word in ("phone", sw("$player.initials.lower")))


def test_the_opening_shows_player_holding_herself_together() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    assert "making herself walk into the kitchen" in entry
    assert "The front door was unlocked" in entry
    assert "Panic would not get her there any faster" in entry
    assert "back door" not in OPENING


def test_the_glance_says_the_room_is_odd_before_anything_is_staged() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    glance = entry.split(OPENING, 1)[1]
    assert "ought to have looked worse than this" in glance
    assert "almost neatly" in glance
    lowered = entry.casefold()
    assert not any(word in lowered for word in ("stage", "staged", "inside job", "from inside"))


def test_player_steadies_event_is_declared() -> None:
    event = next(event for event in PACKAGE.pacing.events if event.id == "player_steadies_1a")
    assert event.scene_id == "1A"
    assert event.trailing is True
    assert event.at_turn == 4
    assert {(condition.fact_id, condition.equals) for condition in event.when} == {
        ("back_door_examined", False),
        ("patrol_in_house", False),
        ("patrol_on_scene", False),
    }
    assert {(effect.fact_id, effect.equals) for effect in event.effects} == {
        ("back_door_examined", True),
        ("friend_abduction_suspicion", True),
    }
    assert event.realizations[0].verbatim is True
    # The timed passage leaves out the chair, pages and bag the opening already told.
    seen = DEDUCTION.split(sw(" $player thinks"))[0]
    assert STEADY.startswith(f"{sw('$player')}'s eyes go to the back door. {seen} She doubts ")
    assert "almost neatly" not in STEADY and "work bag" not in STEADY


def test_player_steadies_at_turn_four_when_nothing_earned_it(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [
        engine.turn(command)
        for command in (
            sw("Call for $friend.first."),
            "Look around the kitchen.",
            "Check the floor.",
            "Look at the chair.",
        )
    ]
    assert all(STEADY not in _texts(turn) for turn in turns[:3])
    assert _texts(turns[3])[-1] == STEADY
    assert _has_fact(state, "back_door_examined", True)


def test_examining_the_door_early_earns_the_deduction_and_the_beat_stays_silent_control(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [
        engine.turn(command)
        for command in (
            "Inspect the back door.",
            sw("Call for $friend.first."),
            "Check the floor.",
            "Look at the chair.",
        )
    ]
    assert _texts(turns[0]).count(DEDUCTION) == 1
    assert all(DEDUCTION not in _texts(turn) and STEADY not in _texts(turn) for turn in turns[1:])
    assert _has_fact(state, "back_door_examined", True)


def test_orienting_commands_do_not_earn_the_deduction_on_turn_one_control(monkeypatch) -> None:
    for command in (
        "Look around.",
        "Examine the room.",
        sw("Search the house for $friend.first."),
        sw("Call out for $friend.first."),
    ):
        _, engine = _engine(monkeypatch)
        assert not any("splinters" in text.casefold() for text in _texts(engine.turn(command)))


def test_the_drawer_hint_points_to_the_workstation_without_giving_the_initials(monkeypatch) -> None:
    cue = story_text("delivery:federal_program_known.cue_text", package=PACKAGE)
    assert sw("$friend.first's workstation") in cue
    assert "under desk drawers" in cue
    assert "gap" not in cue
    assert "lower edge" not in cue
    _, engine = _engine(monkeypatch)
    texts = _texts(engine.turn("Inspect the room."))
    assert cue not in texts
    assert sw("$player.initials.upper") not in " ".join(texts)


def test_setting_facts_gain_the_house_line() -> None:
    assert PACKAGE.scenes[0].metadata.setting_facts == (
        "Sirens carry from the next street.",
        "A dog barks behind the empty house next door.",
        sw("The rest of the house is quiet. $friend.first is not in it."),
    )


def test_the_house_line_reaches_the_narrator_on_a_house_search(monkeypatch) -> None:
    captured: list[str] = []
    engine = _cloudflare_engine(monkeypatch, captured)
    engine.turn(sw("Search the house for $friend.first."))
    assert captured
    assert sw("The rest of the house is quiet. $friend.first is not in it.") in captured[-1]


def test_scene_1a_budget_pins_are_untouched_control() -> None:
    budget = json.loads(Path("tests/fixtures/deep_turn_budget.json").read_text())
    assert budget["scenes"]["1A"] == {
        "narration_chars": 5485,
        "narration_chars_all_alternates": 5597,
    }
