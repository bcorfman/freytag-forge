from pathlib import Path

from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state_at(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene_id
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
    state.phase = scene.metadata.freytag_phase
    state.facts.assert_fact(Fact(predicate=f"scene_{scene_id.lower()}_entry_known", subject="story", value="true"))
    apply_scene_placements(PACKAGE, state.facts, scene_id)
    return state


def _change_scene(state: RuntimeState, scene_id: str) -> None:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
    state.current_scene_id = scene_id
    state.phase = scene.metadata.freytag_phase
    state.facts.assert_fact(Fact(predicate=f"scene_{scene_id.lower()}_entry_known", subject="story", value="true"))
    apply_scene_placements(PACKAGE, state.facts, scene_id)


def test_a_scene_change_resets_a_thing_the_new_scene_does_not_name():
    state = _state_at("1A")
    world = world_for(PACKAGE, state.facts)
    assert world.place("friend_phone", "kitchen").ok

    _change_scene(state, "1B")

    assert world.parent("friend_phone") is None


def test_a_thing_the_new_scene_names_stays_where_it_is():
    state = _state_at("1A")
    world = world_for(PACKAGE, state.facts)
    assert world.place("park_bench", "friend_home").ok

    _change_scene(state, "1B")

    assert world.parent("park_bench") == "los_angeles_park"


def test_a_thing_someone_holds_stays_through_a_scene_change():
    state = _state_at("1A")
    world = world_for(PACKAGE, state.facts)
    assert world.place("lake_photograph", "player").ok

    _change_scene(state, "1B")

    assert world.parent("lake_photograph") == "player"


def test_a_thing_named_in_a_commitment_stays():
    state = _state_at("1A")
    world = world_for(PACKAGE, state.facts)
    assert world.add_commitment("promise", "player", "keep the phone", about=("friend_phone",)).ok

    _change_scene(state, "1B")

    assert world.parent("friend_phone") is not None


def test_a_thing_in_a_place_the_player_can_still_walk_to_stays():
    state = _state_at("3B")
    world = world_for(PACKAGE, state.facts)
    assert world.place("executive_desk", "executive_office").ok

    _change_scene(state, "3C")

    assert world.parent("executive_desk") == "executive_office"


def test_things_in_a_closed_place_are_retired():
    state = _state_at("1A")
    world = world_for(PACKAGE, state.facts)
    assert world.place("friend_phone", "outside_house").ok

    _change_scene(state, "1B")

    assert world.parent("friend_phone") is None


def test_the_scene_one_a_entry_state_has_no_retired_thing():
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)

    assert world.parent("friend_phone") == "kitchen"
