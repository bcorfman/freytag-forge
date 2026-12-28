from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_travel import ground_root, reachable_places
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def state_for():
    return RuntimeState.bootstrap(load_story_package(PACKAGE_ROOT))


def _travel_reply(changes):
    return {
        "prose": sw("$player.first walks there."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": changes,
        "commitments": [],
        "discovery": None,
    }


def _travel_result(state, change):
    return run_draft_line(
        state,
        "Walk there.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": _travel_reply([change])}]),
        repair_used=True,
    )


def _far_cellar(state):
    result = world_for(state.package, state.facts).create("far cellar", "los_angeles_park", kind="area")
    assert result.ok
    return result.id


def test_travel_ground_of_the_opening_scene():
    state = state_for()

    assert ground_root(state) == "friend_home"
    assert "outside_house" in reachable_places(state)[0]


def test_travel_areas_below_the_players_area_bind():
    state = state_for()
    apply_scene_placements(state.package, state.facts, "3A")
    state.current_scene_id = "3A"

    assert bind_name(state, "holding block").status == "bound"
    assert bind_name(state, "medical level").status == "bound"


def test_travel_shut_way_is_reported_apart():
    package = load_story_package(PACKAGE_ROOT)
    connection = next(item for item in package.connections if item.id == "house_to_outside")
    gated = connection.model_copy(update={"access_fact_id": "way_open"})
    package = package.model_copy(update={"connections": (gated, package.connections[1])})
    state = RuntimeState.bootstrap(package)

    reachable, shut = reachable_places(state)
    assert "outside_house" not in reachable
    assert "outside_house" in shut

    state.facts.assert_fact(Fact(predicate="way_open", subject="story", value="true"))
    assert "outside_house" in reachable_places(state)[0]


def test_travel_player_goes_along_a_route():
    state = state_for()
    result = _travel_result(
        state, {"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")}
    )

    assert result.records[0].refusals == []
    assert world_for(state.package, state.facts).parent("player") == "outside_house"


def test_travel_companion_follows_as_an_engine_move():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("theorist", "kitchen")
    assert world.set_companion("theorist", "player").ok
    result = _travel_result(
        state, {"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")}
    )

    assert [change.thing for change in result.records[0].changes] == ["player", "theorist"]
    assert result.records[0].changes[1].engine_added is True
    assert world_for(state.package, state.facts).parent("theorist") == "outside_house"


def test_travel_unreachable_place_is_refused():
    state = state_for()
    _far_cellar(state)
    result = _travel_result(
        state, {"op": "place", "thing": sw("$player.first"), "to": "far cellar", "by": sw("$player.first")}
    )

    assert [refusal.code for refusal in result.records[0].refusals] == ["place_unreachable"]


def test_travel_shut_way_is_refused_with_its_own_code():
    package = load_story_package(PACKAGE_ROOT)
    connection = next(item for item in package.connections if item.id == "house_to_outside")
    gated = connection.model_copy(update={"access_fact_id": "way_open"})
    package = package.model_copy(update={"connections": (gated, *package.connections[1:])})
    state = RuntimeState.bootstrap(package)
    _far_cellar(state)
    result = _travel_result(
        state, {"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")}
    )

    assert [refusal.code for refusal in result.records[0].refusals] == ["way_shut"]


def test_travel_loaded_vehicle_follows_the_rule():
    state = state_for()
    world = world_for(state.package, state.facts)
    assert world.place("player", "outside_house")
    assert world.place("player_truck", "outside_house")
    assert world.place("player", "player_truck")
    _far_cellar(state)
    result = _travel_result(
        state, {"op": "place", "thing": sw("$player.first's truck"), "to": "far cellar", "by": sw("$player.first")}
    )

    assert [refusal.code for refusal in result.records[0].refusals] == ["place_unreachable"]


def test_travel_other_character_may_walk_off():
    state = state_for()
    state.package = state.package.model_copy(
        update={"world": state.package.world.model_copy(update={"protected_entities": ()})}
    )
    world = world_for(state.package, state.facts)
    assert world.place("friend", "kitchen")
    far_cellar = _far_cellar(state)
    result = _travel_result(
        state, {"op": "place", "thing": sw("$friend.first"), "to": "far cellar", "by": sw("$friend.first")}
    )

    assert result.records[0].refusals == []
    assert world_for(state.package, state.facts).parent("friend") == far_cellar


def test_travel_walking_back_is_not_progress():
    state = state_for()
    first = _travel_result(
        state, {"op": "place", "thing": sw("$player.first"), "to": "outside the house", "by": sw("$player.first")}
    )
    assert first.records[0].progress_kind == "change"
    second = _travel_result(
        state,
        {"op": "place", "thing": sw("$player.first"), "to": sw("$friend.last.lower home"), "by": sw("$player.first")},
    )

    assert second.records[0].progress is False
