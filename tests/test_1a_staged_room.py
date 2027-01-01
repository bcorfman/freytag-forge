from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_draft_player_named import addition

STORY = Path(__file__).parents[1] / "data/stories/continuity-initiative"
DOOR_EVIDENCE = "splinters around the frame point outward"
DRAWER_CUE = "under desk drawers"


@pytest.fixture
def state():
    return RuntimeState.bootstrap(load_story_package(STORY))


def _turn(state, command, *, prose=sw("$player.first takes a breath."), changes=(), additions=(), about=()):  # noqa: B008
    requests = []

    def model(request):
        requests.append(request)
        if request.kind == "review":
            return json.dumps(
                {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}
            )
        return json.dumps(
            {
                "prose": prose,
                "attempt": {"about": list(about), "relocates": [sw("$player.first")] if changes else []},
                "clarify": [],
                "additions": list(additions),
                "changes": list(changes),
                "commitments": [],
                "discovery": None,
            }
        )

    return run_draft_line(state, command, model).published, requests


def _has(state, fact):
    return any(item.value == "true" for item in state.facts.matching(fact, subject="story"))


def test_opening_grounds_the_first_impressions_and_withholds_the_door_evidence(state):
    entry = state.package.scenes[0].metadata.entry_text.casefold()
    assert all(phrase in entry for phrase in ("lightly steaming", "back door", "ajar", "manuscript pages"))
    world = world_for(state.package, state.facts)
    assert world.parent("back_door") == "back_hall"
    assert world.parent("back_door_deadbolt") == "back_hall"
    assert world.parent("back_door_splinters") == "back_hall"
    assert world.parent("manuscript_pages") == "kitchen"
    assert world.parent("friend_reading_glasses") == "kitchen"

    text, requests = _turn(state, "Search the kitchen for signs of a struggle.")
    material = " ".join((entry, text, *(json.dumps(request.payload) for request in requests)))
    assert all(word not in material.casefold() for word in ("splinter", "still thrown", "staged", DRAWER_CUE))
    assert not _has(state, "back_door_examined")


def test_the_mug_cools_on_the_third_committed_turn(state):
    def temperature():
        return set(world_for(state.package, state.facts).axis_values("friend_tea_mug").values())

    assert temperature() == {"steaming"}
    for command in ("Check the chair.", sw("Call for $friend.first.")):
        _turn(state, command)
        assert temperature() == {"steaming"}
    _turn(state, "Search the kitchen.")
    assert temperature() == {"faintly warm"}


@pytest.mark.parametrize("command", ("Inspect the back door.", "Check the door frame.", "Examine the deadbolt."))
def test_inspection_in_the_back_hall_gives_the_deduction_once_without_walking_again(state, command):
    world_for(state.package, state.facts).move("player", "back_hall")
    approach = sw("$player.first steps up to the back door.")
    first, _ = _turn(state, command, prose=approach)
    assert DOOR_EVIDENCE in first.casefold()
    assert _has(state, "back_door_examined")
    assert first.count(approach) <= 1
    assert "goes to the back door" not in first.casefold()
    assert "next room" not in first.casefold()
    assert world_for(state.package, state.facts).parent("player") == "back_hall"

    second, _ = _turn(state, command)
    assert DOOR_EVIDENCE not in second.casefold()
    assert DRAWER_CUE not in (first + second).casefold()


@pytest.mark.parametrize("place", ("kitchen", "back_hall", "side_yard", "truck_driver_seat"))
def test_turn_four_deduction_depends_on_where_player_can_see_the_door(state, place):
    if place != "kitchen":
        world_for(state.package, state.facts).move("player", place)
    replies = [
        _turn(state, command)[0]
        for command in (sw("Call for $friend.first."), "Check the floor.", "Scan the room.", "Look around the house.")
    ]
    assert all(DOOR_EVIDENCE not in text.casefold() for text in replies[:3])
    if place == "truck_driver_seat":
        assert DOOR_EVIDENCE not in replies[3].casefold()
        assert not _has(state, "back_door_examined")
    else:
        assert DOOR_EVIDENCE in replies[3].casefold()
        assert _has(state, "back_door_examined")
        if place == "side_yard":
            assert "side yard" in replies[3].casefold()
    assert world_for(state.package, state.facts).parent("player") == place


def test_the_calendar_and_drawer_pointer_follow_the_door_in_the_kitchen(state):
    world_for(state.package, state.facts).move("player", "back_hall")
    door, _ = _turn(state, "Inspect the back door.")
    assert DOOR_EVIDENCE in door.casefold()
    assert "lemon cake" not in door.casefold()
    assert DRAWER_CUE not in door.casefold()

    world_for(state.package, state.facts).move("player", "kitchen")
    followups = " ".join(
        _turn(state, command)[0] for command in ("Look at the wall.", "Check the chair.", sw("Call for $friend.first."))
    )
    assert followups.casefold().count("lemon cake") == 1
    assert followups.casefold().count(DRAWER_CUE) == 1
    assert _has(state, "lemon_cake_calendar_read")
    assert not _has(state, "drawer_initials_found")


def test_the_timed_kitchen_route_gets_both_followup_clues_before_the_patrol(state):
    commands = (
        sw("Call for $friend.first."),
        "Inspect the wooden chair.",
        "Search the kitchen.",
        "Check the kitchen floor.",
        "Inspect the refrigerator.",
        "Look toward the front door.",
    )
    replies = [_turn(state, command)[0].casefold() for command in commands]

    assert all(DRAWER_CUE not in line and "lemon cake" not in line for line in replies[:4])
    assert DOOR_EVIDENCE in replies[3]
    assert replies[4].index("lemon cake") < replies[4].index(DRAWER_CUE)
    assert "patrol pulls up" in replies[5]
    assert DOOR_EVIDENCE not in replies[4] + replies[5]


@pytest.mark.parametrize(
    ("earlier_fact", "earlier_text", "remaining_text"),
    (
        ("lemon_cake_calendar_read", "lemon cake", DRAWER_CUE),
        ("drawer_initials_found", DRAWER_CUE, "lemon cake"),
    ),
)
def test_the_kitchen_followup_skips_an_already_found_clue(state, earlier_fact, earlier_text, remaining_text):
    for predicate in (earlier_fact, "loop_voice_heard"):  # the statement in the street has already played
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    world_for(state.package, state.facts).move("player", "back_hall")
    _turn(state, "Inspect the back door.")
    world_for(state.package, state.facts).move("player", "kitchen")
    followup, _ = _turn(state, "Check the kitchen floor.")

    assert earlier_text not in followup.casefold()
    assert remaining_text in followup.casefold()


@pytest.mark.parametrize(
    "prose",
    (
        "The door was broken from inside.",
        "The door was broken from the inside.",
        "The deadbolt is still thrown.",
        "The splinters at the back door point outward.",
        "The frame is split around the deadbolt.",
        "The back door was splintered outward.",
        "The deadbolt remains thrown.",
        "The splinters fan outward from the frame.",
        "Someone staged the break-in.",
        "The back door was forced open from within the house.",
        "The frame is splintered, so the door no longer latches.",
        "The deadbolt was still thrown.",
        "The back door has been forced.",
    ),
)
def test_narrator_cannot_publish_the_unexamined_door_deduction(state, prose):
    published, _ = _turn(
        state,
        "Look around the kitchen.",
        prose=prose,
    )
    assert prose.casefold().rstrip(".") not in published.casefold()
    assert not _has(state, "back_door_examined")


def test_authored_drawer_cue_cannot_publish_guarded_knowledge(state):
    deliveries = tuple(
        delivery.model_copy(update={"cue_text": sw("The drawer reads $player.initials.upper.")})
        if delivery.fact_id == "federal_program_known"
        else delivery
        for delivery in state.package.deliveries
    )
    state = RuntimeState.bootstrap(state.package.model_copy(update={"deliveries": deliveries}))
    state.facts.assert_fact(Fact(predicate="back_door_examined", subject="story", value="true"))

    published, _ = _turn(state, "Check the kitchen floor.")

    assert "lemon cake" in published
    assert sw("$player.initials.upper") not in published
    assert not _has(state, "drawer_initials_found")
    assert "federal_program_known" not in state.delivered_cue_ids
    assert state.turn_index == 1


def test_dropped_umbrella_keeps_the_calendar_and_drawer_cue(state):
    for command in (sw("Call for $friend.first."), "Inspect the chair.", "Check the floor.", "Search the kitchen."):
        _turn(state, command)

    published, _ = _turn(
        state,
        "Search for an umbrella.",
        prose=sw("$player.first finds an umbrella beside the workstation."),
        additions=(addition("umbrella"),),
        about=("umbrella",),
    )

    assert sw("$player.first searches, but finds no umbrella.") in published
    assert "finds an umbrella" not in published
    assert published.index("lemon cake") < published.index(DRAWER_CUE)
    assert _has(state, "lemon_cake_calendar_read")
    assert "federal_program_known" in state.delivered_cue_ids


def test_player_can_walk_to_the_side_yard_for_the_timed_view(state):
    world = world_for(state.package, state.facts)
    assert world.move("player", "outside_house").ok
    for command in (sw("Call for $friend.first."), "Check the front gate.", "Scan the driveway."):
        text, _ = _turn(state, command)
        assert DOOR_EVIDENCE not in text.casefold()

    text, _ = _turn(
        state,
        "Walk to the side yard.",
        prose=sw("$player.first walks into the side yard."),
        changes=({"op": "place", "thing": sw("$player.first"), "to": "side yard", "by": sw("$player.first")},),
        about=("side yard",),
    )

    assert world_for(state.package, state.facts).parent("player") == "side_yard"
    assert DOOR_EVIDENCE in text.casefold()
    assert text.count(sw("$player.first walks into the side yard.")) == 1


@pytest.mark.parametrize(
    ("place", "command"),
    (("kitchen", "Check the kitchen floor."), ("back_hall", "Inspect the back door.")),
)
def test_investigation_does_not_preempt_a_patrol_already_at_the_house(state, place, command):
    state.turn_index = 6
    assert world_for(state.package, state.facts).move("player", place).ok
    state.facts.assert_fact(Fact(predicate="patrol_on_scene", subject="story", value="true"))
    state.fired_event_ids.update({"statement_on_street_1a", "patrol_arrives_1a"})
    text, _ = _turn(state, command)

    assert "The front door opens." in text
    assert DOOR_EVIDENCE not in text.casefold()
    assert DRAWER_CUE not in text.casefold()
    assert not _has(state, "back_door_examined")
