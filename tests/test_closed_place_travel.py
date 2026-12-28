from pathlib import Path

from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_names import bind_name, known_ids
from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.draft_reply import Change
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import (
    closed_place_ids,
    ground_root,
    route_states,
    world_for,
)
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def _package(closes_when: str | None = "scene_1b_entry_known", closed_text: str | None = "The patrol marked it."):
    package = load_story_package(PACKAGE_ROOT)
    location = next(location for location in package.world.locations if location.id == "outside_house")
    location = location.model_copy(update={"closes_when": closes_when, "closed_text": closed_text})
    locations = tuple(
        location if item.id == location.id else item.model_copy(update={"closes_when": None, "closed_text": None})
        for item in package.world.locations
    )
    return package.model_copy(update={"world": package.world.model_copy(update={"locations": locations})})


def _state(package):
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="scene_1b_entry_known", subject="story", value="true"))
    return state


def test_a_place_is_closed_once_its_closing_fact_is_true():
    package = _package()
    state = _state(package)

    assert closed_place_ids(package, state.facts) == frozenset({"outside_house"})
    assert "outside_house" not in reachable_places(state)[0]


def test_a_place_without_a_closing_is_never_closed():
    package = _package(None)
    state = _state(package)

    assert closed_place_ids(package, state.facts) == frozenset()


def test_a_closed_place_is_known_so_its_name_binds():
    package = _package()
    state = _state(package)

    assert "outside_house" in known_ids(state)
    assert bind_name(state, "outside").entity_id == "outside_house"


def test_a_closed_place_that_nothing_else_makes_known_still_binds_by_name():
    package = load_story_package(PACKAGE_ROOT)
    location = next(location for location in package.world.locations if location.id == "patrol_staging")
    open_state = _state(package)
    assert "patrol_staging" not in known_ids(open_state)

    location = location.model_copy(update={"closes_when": "closed_place_test"})
    locations = tuple(location if item.id == location.id else item for item in package.world.locations)
    package = package.model_copy(update={"world": package.world.model_copy(update={"locations": locations})})
    state = _state(package)
    state.facts.assert_fact(Fact(predicate="closed_place_test", subject="story", value="true"))

    assert "patrol_staging" in known_ids(state)
    assert bind_name(state, "patrol staging area").entity_id == "patrol_staging"


def test_moving_to_a_closed_place_is_refused_with_its_closed_text():
    package = _package()
    state = _state(package)
    result = apply_changes(
        state,
        (Change("place", sw("$player.first"), sw("$player.first"), "outside", False, None),),
    )

    assert result.refusals[0]["code"] == "place_closed"
    payload = repair_payload(
        {"instructions": [], "command": "Go outside."},
        previous_reply="{}",
        refusals=result.refusals,
        state=state,
        first_reply={
            "changes": [{"op": "place", "thing": sw("$player.first"), "to": "outside", "by": sw("$player.first")}]
        },
    )
    assert sw("The patrol marked it. Show $player.first deciding against it.") in payload["instructions"]


def test_a_closed_place_without_text_uses_the_generic_unreachable_line():
    package = _package(closed_text=None)
    state = _state(package)
    result = apply_changes(
        state,
        (Change("place", sw("$player.first"), sw("$player.first"), "outside", False, None),),
    )
    payload = repair_payload(
        {"instructions": [], "command": "Go outside."},
        previous_reply="{}",
        refusals=result.refusals,
        state=state,
        first_reply={
            "changes": [{"op": "place", "thing": sw("$player.first"), "to": "outside", "by": sw("$player.first")}]
        },
    )

    assert sw("$player.first cannot get to outside from here now. Show the attempt.") in payload["instructions"]


def test_a_closed_place_refusal_carries_the_same_step_as_an_unreachable_one():
    package = _package()
    state = _state(package)
    result = world_for(package, state.facts).create("far cellar", "los_angeles_park", kind="area")
    assert result.ok

    closed = apply_changes(
        state,
        (Change("place", sw("$player.first"), sw("$player.first"), "outside", False, None),),
    )
    unreachable = apply_changes(
        state,
        (Change("place", sw("$player.first"), sw("$player.first"), "far cellar", False, None),),
    )

    assert closed.refusals[0]["code"] == "place_closed"
    assert unreachable.refusals[0]["code"] == "place_unreachable"
    assert closed.refusals[0]["step"] == unreachable.refusals[0]["step"]


def test_ground_root_and_route_states_are_importable_from_world_model():
    package = _package()
    state = _state(package)

    assert ground_root(package, state.facts, "1A") == "friend_home"
    assert route_states(package, state.facts)
