"""Free-story regression checks for scene-entry thing retirement."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.entry_snapshots import _canonical_entries
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import closed_place_ids, reachable_places_for_scene, world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENE_IDS = tuple(scene.metadata.scene_id for scene in PACKAGE.scenes)
POST_1A_SCENE_IDS = SCENE_IDS[1:]


@pytest.fixture(scope="module")
def scene_entries() -> dict[str, RuntimeState]:
    return {state.current_scene_id: state for state, _path in _canonical_entries(PACKAGE)}


def _has_place(world, entity_id: str) -> bool:
    return world.area(entity_id) is not None or world.place_text(entity_id) is not None


def _held_context(world) -> set[str]:
    actors = {
        entity_id
        for entity_id in world.entity_ids()
        if world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
    }
    context = set(actors)
    for actor_id in actors:
        context.update(world.chain(actor_id))
    return context


def test_every_placed_thing_at_each_scene_entry_has_a_reason_to_be_there(scene_entries) -> None:
    offenders = []
    for scene_id in POST_1A_SCENE_IDS:
        state = scene_entries[scene_id]
        world = world_for(PACKAGE, state.facts)
        scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
        mentioned = set(scene.metadata.mentioned_item_ids)
        reachable, _shut = reachable_places_for_scene(PACKAGE, state.facts, scene_id)
        held_context = _held_context(world)
        committed = world.committed_entity_ids()
        for entity_id in world.entity_ids():
            if (
                not world.is_a(entity_id, "thing")
                or any(world.is_a(entity_id, kind) for kind in ("area", "character", "group"))
                or not _has_place(world, entity_id)
            ):
                continue
            held = bool(set(world.chain(entity_id)) & held_context)
            reason = (
                "held"
                if held
                else "named"
                if entity_id in mentioned
                else "reachable"
                if world.area(entity_id) in reachable
                else "committed"
                if entity_id in committed
                else "ordinary background"
                if world.background_ordinary(entity_id)
                else None
            )
            if reason is None:
                offenders.append((scene_id, entity_id, world.parent(entity_id), world.area(entity_id)))

    assert not offenders, f"placed things without a reason to remain: {offenders}"


def test_the_lake_photograph_and_the_magnet_are_gone_after_scene_one_a(scene_entries) -> None:
    for scene_id in POST_1A_SCENE_IDS:
        world = world_for(PACKAGE, scene_entries[scene_id].facts)
        for entity_id in ("lake_photograph", "refrigerator_magnet"):
            held = bool(set(world.chain(entity_id)) & _held_context(world))
            assert not _has_place(world, entity_id) or held, (
                f"{entity_id} still has a place at {scene_id}; it is not held there"
            )


def test_the_kitchen_and_the_house_are_closed_from_scene_one_b_on(scene_entries) -> None:
    assert not closed_place_ids(PACKAGE, scene_entries["1A"].facts) & {
        "friend_home",
        "kitchen",
        "outside_house",
    }
    assert {
        "friend_home",
        "kitchen",
        "outside_house",
    } <= closed_place_ids(PACKAGE, scene_entries["1B"].facts)


def test_a_thing_named_by_the_scene_stays_where_the_scene_puts_it(scene_entries) -> None:
    for scene_id in POST_1A_SCENE_IDS:
        state = scene_entries[scene_id]
        world = world_for(PACKAGE, state.facts)
        scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)
        for item_id, placement in scene.metadata.item_placements.items():
            if placement.parent is not None:
                assert world.parent(item_id) == placement.parent, (scene_id, item_id, placement.parent)
