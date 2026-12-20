from __future__ import annotations

import json
import re
from pathlib import Path

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))

OPENING = sw(
    "$friend's text came in a little after 4:00am, lost among the emergency alerts while $player finished a late-night shift. She missed it by minutes. When she read it, her stomach dropped. Every call back failed, and she told herself what she could: the networks were swamped, the whole city was shouting at once, and a dead line meant nothing by itself. Panic would not get her there any faster. She ran for her truck anyway, and she drove as hard as the streets allowed, past sirens, ambulances, police cars, and intersections blocked for no reason anyone would explain, keeping her hands steady on the wheel and her mind off the worst answers. When she got to $friend's place, she knocked hard. The front door was unlocked, and she let herself in — making herself walk into the kitchen instead of bursting through it."  # noqa: E501
)  # noqa: E501
GLANCE = sw(
    "The house was wrong at a glance. $friend's chair lay tipped over at her workstation across the room, and her tablet and work bag were nowhere in sight. A mug, still lightly steaming, sat on the workstation above its one shallow drawer. Her stack of manuscript pages were dumped on the floor next to the chair. $player could see to the next room that the back door was ajar.\n\n"  # noqa: E501
    "Yet under the wrongness was something stranger, which $player couldn't put a name to. A room where something terrible had just happened ought to have looked worse than this. Nothing had been dragged. Even the manuscript on the floor looked like it had just been pushed off the desk. Little else was out of place, and the chair lay there almost neatly. $player was too keyed up to consider any more than first impressions, and she didn't trust what her fears offered. She took one slow breath and called for $friend.nickname."  # noqa: E501
)  # noqa: E501


def _claim_sentence(index: int) -> str:
    passage = story_text("claim:k_sl_1a_a_r1.text", package=PACKAGE)
    return re.split(r"(?<=[.!?])\s+", passage)[index]


CLAIM_EVIDENCE = tuple(_claim_sentence(index) for index in (1, 2, 3))
STEADY_AFTER_CARD = story_text("beat:player_steadies_1a.say[0].text", package=PACKAGE)
STEADY = story_text("beat:player_steadies_1a.say[1].text", package=PACKAGE)
STEADY_FROM_YARD = story_text("beat:player_steadies_1a.say[1].elsewhere", package=PACKAGE)
WALLS = story_text("beat:kitchen_walls_seen_from_door_1a.say[0].text", package=PACKAGE)
WITHHELD = [
    "splinter",
    "outward",
    "lukewarm",
    "warm",
    "glasses",
    "Saturday",
    "birthday",
    "KMS",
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
    assert GLANCE in entry
    assert entry.endswith("\n\n")


def test_the_glance_names_the_room_and_withholds_every_meaning() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    glance = entry.split(OPENING, 1)[1].strip()
    assert all(word in glance for word in ("workstation", "chair", "tablet", "manuscript", "back door"))
    assert not any(word in glance.casefold() for word in WITHHELD)
    lowered = entry.casefold()
    assert all(word not in lowered for word in ("phone", "kms"))


def test_the_opening_shows_kristin_holding_herself_together() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    assert "making herself walk into the kitchen" in entry
    assert "The front door was unlocked" in entry
    assert "Panic would not get her there any faster" in entry
    assert "the back door was ajar" in entry


def test_the_glance_says_the_room_is_odd_before_anything_is_staged() -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    glance = entry.split(OPENING, 1)[1]
    assert "something stranger" in glance
    assert "ought to have looked worse than this" in glance
    assert "almost neatly" in glance
    lowered = entry.casefold()
    assert not any(word in lowered for word in ("stage", "staged", "inside job", "from inside"))


def test_kristin_steadies_event_is_declared() -> None:
    event = next(event for event in PACKAGE.pacing.events if event.id == "player_steadies_1a")
    assert (event.scene_id, event.at_turn, event.trailing, event.where) == ("1A", 4, True, "friend_home")
    assert [(condition.fact_id, condition.equals) for condition in event.when] == [
        ("back_door_examined", False),
        ("patrol_in_house", False),
    ]
    assert [(effect.fact_id, effect.equals) for effect in event.effects] == [
        ("friend_abduction_suspicion", True),
        ("back_door_examined", True),
    ]
    assert [realization.verbatim for realization in event.realizations] == [True, True]
    for realization in event.realizations:
        assert all(sentence in realization.text for sentence in CLAIM_EVIDENCE)
        assert all(sentence in realization.elsewhere for sentence in CLAIM_EVIDENCE)
    assert "drawer" not in STEADY_AFTER_CARD
    assert "drawer" in STEADY
    assert "drawer" not in STEADY_FROM_YARD


def test_the_kitchen_walls_follow_the_door_once() -> None:
    event = next(event for event in PACKAGE.pacing.events if event.id == "kitchen_walls_seen_from_door_1a")
    assert (event.trailing, event.where) == (True, "kitchen")
    assert [(condition.fact_id, condition.equals) for condition in event.when] == [
        ("back_door_examined", True),
        ("lemon_cake_calendar_read", False),
        ("patrol_in_house", False),
    ]
    assert [(effect.fact_id, effect.equals) for effect in event.effects] == [("lemon_cake_calendar_read", True)]
    assert all(word in WALLS for word in ("calendar", "Saturday", "lemon cake", "birthday", "lake"))


def test_kristin_steadies_at_turn_four_when_nothing_earned_it(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Wait and observe.") for _ in range(6)]
    assert all(STEADY not in _texts(turn) for turn in turns[:3])
    assert _texts(turns[3])[-1] == STEADY
    assert _texts(turns[4])[-1] == WALLS
    assert sum(text == WALLS for turn in turns for text in _texts(turn)) == 1
    assert _has_fact(state, "friend_abduction_suspicion", True)
    assert _has_fact(state, "lemon_cake_calendar_read", True)


def test_the_door_reaches_a_player_who_stays_outside(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Go outside.")] + [engine.turn("Wait and observe.") for _ in range(4)]
    assert _texts(turns[3])[-1] == STEADY_FROM_YARD
    assert _has_fact(state, "back_door_examined", True)
    assert not _has_fact(state, "lemon_cake_calendar_read", True)
    assert all(WALLS not in text for turn in turns for text in _texts(turn))


def test_the_steadying_moment_does_not_repeat_walls_already_read(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Look closely at the wall calendar.")]
    assert _has_fact(state, "lemon_cake_calendar_read", True)
    turns += [engine.turn("Wait and observe.") for _ in range(4)]
    assert _texts(turns[3])[-1] == STEADY
    assert all(WALLS not in text for turn in turns for text in _texts(turn))


def test_examining_the_door_early_earns_the_deduction_and_the_beat_stays_silent_control(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn(command) for command in ("Inspect the back door.", "Wait and observe.", "Wait and observe.")]
    all_text = " ".join(text for turn in turns for text in _texts(turn))
    assert all_text.count(_claim_sentence(1)) == 1
    assert all_text.count(WALLS) == 1
    assert STEADY not in all_text
    assert _has_fact(state, "friend_abduction_suspicion", True)
    assert _has_fact(state, "lemon_cake_calendar_read", True)


def test_orienting_commands_do_not_earn_the_deduction_on_turn_one_control(monkeypatch) -> None:
    for command in (
        "Look around.",
        "Examine the room.",
        sw("Search the house for $friend.first."),
        sw("Call out for $friend.first."),
    ):
        _, engine = _engine(monkeypatch)
        assert not any("splinters" in text.casefold() for text in _texts(engine.turn(command)))


def test_the_drawer_hint_names_only_the_carving(monkeypatch) -> None:
    delivery = next(
        item for item in PACKAGE.deliveries if item.scene_id == "1A" and item.fact_id == "federal_program_known"
    )
    assert delivery.cue_text == sw(
        "$player.first's eyes keep going back to the drawer in $friend.first's workstation. Something small is scratched low on its front, the kind of mark you would only see from the chair."  # noqa: E501
    )
    assert "KMS" not in delivery.cue_text
    assert "gap" not in delivery.cue_text
    assert "lower edge" not in delivery.cue_text
    state, engine = _engine(monkeypatch)
    state.facts.assert_fact(Fact(predicate="back_door_examined", subject="story", value="true"))
    texts = _texts(engine.turn("Look around."))
    assert delivery.cue_text in texts
    assert "gap" not in " ".join(texts).casefold()


def test_the_workstation_is_named_in_the_opening_before_the_hint(monkeypatch) -> None:
    entry = PACKAGE.scenes[0].metadata.entry_text
    assert "workstation" in entry
    delivery = next(
        item for item in PACKAGE.deliveries if item.scene_id == "1A" and item.fact_id == "federal_program_known"
    )
    state, engine = _engine(monkeypatch)
    state.facts.assert_fact(Fact(predicate="back_door_examined", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="lemon_cake_calendar_read", subject="story", value="true"))
    assert _texts(engine.turn("Look around."))[-1] == delivery.cue_text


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


def test_the_mug_steams_early_and_is_faintly_warm_after_it_cools(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    early = " ".join(_texts(engine.turn("Look closely at the mug.")))
    assert "still lightly steaming" in early
    assert "faintly warm" not in early
    assert world_for(PACKAGE, state.facts).axis_values("friend_tea_mug") == {"steaming": "steaming"}

    state, engine = _engine(monkeypatch)
    for _ in range(2):
        engine.turn("Wait and observe.")
    assert not _has_fact(state, "friend_tea_cooled", True)
    late = " ".join(_texts(engine.turn("Look closely at the mug.")))
    assert _has_fact(state, "friend_tea_cooled", True)
    assert "faintly warm" in late
    assert "steaming" not in late
    assert world_for(PACKAGE, state.facts).axis_values("friend_tea_mug") == {"steaming": "faintly warm"}


def test_reading_the_workstation_first_still_leaves_the_door_for_the_steadying_moment(monkeypatch) -> None:
    state, engine = _engine(monkeypatch)
    turns = [engine.turn("Look closely at the mug.")]
    assert _has_fact(state, "kitchen_last_hour_read", True)
    turns += [engine.turn("Wait and observe.") for _ in range(4)]
    assert _texts(turns[3])[-1] == STEADY
    assert _has_fact(state, "back_door_examined", True)
