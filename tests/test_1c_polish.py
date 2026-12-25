"""1C polish: the ramp is empty until the van, the hooded woman stays put, and the hints leave room to think."""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document

STORY = Path("data/stories/continuity-initiative")
SCENE = load_document(STORY / "source/scenes/1C.yaml")
PACKAGE = load_story_package(STORY)
RAMP_THINGS = ("captives", "corridor_guards", "captive_numbers", "transfer_van")


def _state_1c() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1C"
    state._assert_scene_entry_fact("1C")
    apply_scene_placements(PACKAGE, state.facts, "1C")
    return state


def _on_the_docks(world, entity_id: str) -> bool:
    return any(place in world.chain(entity_id) for place in ("loading_docks", "dock_ramp"))


def test_nothing_of_the_transfer_is_on_the_docks_before_the_van() -> None:
    world = world_for(PACKAGE, _state_1c().facts)

    assert [thing for thing in RAMP_THINGS if _on_the_docks(world, thing)] == []


def test_the_van_brings_the_captives_guards_numbers_and_van_to_the_docks() -> None:
    state = _state_1c()
    state.facts.assert_fact(Fact(predicate="captives_confirmed_alive", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    world = world_for(PACKAGE, state.facts)

    assert [thing for thing in RAMP_THINGS if not _on_the_docks(world, thing)] == []
    assert "dock_ramp" in world.chain("captives")
    moves = SCENE["facts"]["captives_confirmed_alive"]["on_assert"]
    woman = next(move for move in moves if move["move"] == "hooded_woman")
    assert "waiting her turn to go down" in woman["text"]


def test_the_hooded_woman_goes_down_only_when_the_door_shuts() -> None:
    state = _state_1c()
    state.facts.assert_fact(Fact(predicate="captives_confirmed_alive", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    assert "holding_block" not in world_for(PACKAGE, state.facts).chain("hooded_woman")

    state.facts.assert_fact(Fact(predicate="transfer_window_missed", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)

    assert "holding_block" in world_for(PACKAGE, state.facts).chain("hooded_woman")


def test_hint_two_lets_the_player_think_instead_of_answering_for_her() -> None:
    text = SCENE["lines"]["crossing_open_1c"]

    assert "No? Then" not in text
    assert "Think. Otherwise that door is looking better every minute." in text


def test_the_crawl_cost_follows_from_a_guard_looking_at_the_pallets() -> None:
    source = (STORY / "source/scenes/1C.yaml").read_text()

    assert "They're watching the service entrance now" not in source
    assert "now they're looking at the pallets, which are right next to our door" in source


def test_the_wait_path_withdraws_a_turn_sooner() -> None:
    beat = next(item for item in SCENE["beats"] if item["id"] == "transfer_withdrawal_1c")

    assert beat["at_turn"] == 7
