from pathlib import Path

from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_travel import ground_root, reachable_places
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements
from storygame.story_package.loader import load_story_package

PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def state_for():
    return RuntimeState.bootstrap(load_story_package(PACKAGE_ROOT))


def test_travel_ground_of_the_opening_scene():
    state = state_for()

    assert ground_root(state) == "castillo_home"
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
