from pathlib import Path

from storygame.runtime.draft_travel import reachable_listing
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package

PACKAGE_ROOT = Path("data/stories/continuity-initiative")


def _finale_state_at_executive_office() -> RuntimeState:
    state = RuntimeState.bootstrap(load_story_package(PACKAGE_ROOT))
    state.current_scene_id = "3C"
    state.phase = next(
        scene.metadata.freytag_phase for scene in state.package.scenes if scene.metadata.scene_id == "3C"
    )
    apply_scene_placements(state.package, state.facts, "3C")
    assert world_for(state.package, state.facts).place("player", "executive_office").ok
    return state


def test_places_with_the_scenes_own_people_and_things_are_listed_first() -> None:
    state = _finale_state_at_executive_office()

    listing = reachable_listing(state)
    listed_place_ids = tuple(area_id for area_id, _, _ in listing)

    assert listed_place_ids[:3] == ("broadcast_chamber", "broadcast_relay", "maintenance_network")


def test_the_executive_office_listing_shows_the_captives_and_pumps() -> None:
    state = _finale_state_at_executive_office()

    listing = dict((area_id, (people, things)) for area_id, people, things in reachable_listing(state))

    assert "maintenance_network" in listing
    people, things = listing["maintenance_network"]
    assert "captives" in people
    assert "drainage_pump_controls" in things
