from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state(*, seated: bool = False, outside: bool = False) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    if outside:
        assert world.move("player", "outside_house").ok
    if seated:
        assert world.move("player", "truck_driver_seat").ok
    return state


def _reply(prose: str, *, about=(), relocates=(), changes=(), discovery=None):
    return {
        "prose": prose,
        "attempt": {"about": list(about), "relocates": list(relocates)},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def _run(state, command, reply):
    return run_draft_line(state, command, FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]))


def test_going_to_the_truck_from_indoors_seats_her():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply("Kristin goes to her truck.", about=("truck",), relocates=("Kristin",), changes=()),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_naming_the_drivers_seat_from_indoors_seats_her():
    state = _state()
    result = _run(
        state,
        "Go to the driver's seat.",
        _reply(
            "Kristin takes the driver's seat.",
            about=("driver's seat",),
            relocates=("Kristin",),
            changes=({"op": "place", "thing": "Kristin", "to": "driver's seat", "by": "Kristin"},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert result.records[0].outcome == "committed"


def test_a_walk_to_the_truck_with_no_listed_move_is_added():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply("Kristin goes to her truck.", about=("truck",), relocates=("Kristin",), changes=()),
    )
    assert result.records[0].changes


def test_looking_at_the_truck_adds_no_move():
    state = _state()
    result = _run(state, "Look at the truck.", _reply("Kristin looks at her truck.", about=("truck",)))
    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert result.records[0].outcome == "committed"


def test_getting_out_of_the_truck_does_not_reseat_her():
    state = _state(seated=True)
    result = _run(
        state,
        "Get out of the truck.",
        _reply(
            "Kristin gets out of the truck.",
            about=("truck",),
            relocates=("Kristin",),
            changes=({"op": "place", "thing": "Kristin", "to": "outside", "by": "Kristin"},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "outside_house"
    assert result.records[0].outcome == "committed"


def test_reading_the_card_indoors_walks_sits_and_offers_the_files():
    state = _state()
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Kristin reads the card.")}])
    result = run_draft_line(state, "Read the files on the memory card.", fake)
    assert world_for(PACKAGE, state.facts).parent("player") == "truck_driver_seat"
    assert world_for(PACKAGE, state.facts).parent("friend_phone") == "player"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()
    assert result.records[0].outcome == "committed"


def test_showing_the_card_does_not_move_her():
    state = _state()
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    result = _run(state, "Show the memory card.", _reply("Kristin studies the card."))
    assert world.parent("player") == "kitchen"
    assert result.records[0].outcome == "committed"


def test_the_reply_says_she_is_in_the_drivers_seat():
    state = _state()
    result = _run(
        state,
        "Go to the truck.",
        _reply("Kristin goes to her truck.", about=("truck",), relocates=("Kristin",)),
    )
    assert "Kristin gets into the driver's seat of her truck." in result.published


def test_from_the_drivers_seat_the_files_are_offered_without_holding_the_laptop():
    state = _state(seated=True)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.move("friend_phone", "player").ok
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply("Kristin reads the card.")}])
    run_draft_line(state, "Read the files on the memory card.", fake)
    assert world.parent("player_laptop") == "truck_center_console"
    assert "k_sl_1a_b_r1" in fake.requests[0].handles.values()


def test_she_can_walk_back_into_the_house_from_the_seat():
    state = _state(seated=True)
    result = _run(
        state,
        "Go inside.",
        _reply(
            "Kristin goes back inside.",
            about=("inside",),
            relocates=("Kristin",),
            changes=({"op": "place", "thing": "Kristin", "to": "inside", "by": "Kristin"},),
        ),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "friend_home"
    assert result.records[0].outcome == "committed"


def test_an_unreachable_vehicle_is_still_refused():
    state = _state()
    world = world_for(PACKAGE, state.facts)
    assert world.move("player_truck", "los_angeles_park").ok
    reply = _reply(
        "Kristin cannot get there.",
        about=("truck",),
        relocates=("Kristin",),
        changes=({"op": "place", "thing": "Kristin", "to": "truck", "by": "Kristin"},),
    )
    result = run_draft_line(
        state,
        "Go to the truck.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": reply}, {"kind": "draft", "piece": 1, "reply": reply}]),
    )
    assert world_for(PACKAGE, state.facts).parent("player") == "kitchen"
    assert result.records[0].outcome != "committed"
