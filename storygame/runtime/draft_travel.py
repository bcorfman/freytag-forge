"""Travel queries used while drafting a turn."""

from __future__ import annotations

from storygame.runtime.knowledge import entity_is_protected
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import (
    ground_root as scene_ground_root,
)
from storygame.runtime.world_model import (
    reachable_places_for_scene,
    world_for,
)
from storygame.runtime.world_model import (
    route_states as package_route_states,
)


def _current_scene(state: RuntimeState):
    return next(scene for scene in state.package.scenes if scene.metadata.scene_id == state.current_scene_id)


def ground_root(state: RuntimeState) -> str:
    """Return the scene-grounded area used for travel discovery."""
    return scene_ground_root(state.package, state.facts, state.current_scene_id)


def route_states(state: RuntimeState) -> tuple[tuple[str, str, str], ...]:
    """Return package connections with their current access state."""
    return package_route_states(state.package, state.facts)


def reachable_places(state: RuntimeState, mover_id: str | None = None):
    """Return reachable and shut areas for the requested or protagonist mover."""
    return reachable_places_for_scene(state.package, state.facts, state.current_scene_id, mover_id)


def reachable_listing(state: RuntimeState) -> tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]:
    """Return each listed place with its listed people and things in request order."""
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    reachable, _ = reachable_places(state)
    areas_by_closeness = world.areas_by_closeness(here_id, reachable)
    scene = _current_scene(state).metadata
    scene_owned_ids = (*scene.character_placements, *scene.item_placements)
    scene_owned_areas = {world.area(entity_id) for entity_id in scene_owned_ids if world.area(entity_id) is not None}
    listed_areas = tuple(area_id for area_id in areas_by_closeness if area_id in scene_owned_areas) + tuple(
        area_id for area_id in areas_by_closeness if area_id not in scene_owned_areas
    )
    result = []
    for area_id in listed_areas[:6]:
        people = tuple(
            entity_id
            for entity_id in world.entity_ids()
            if entity_id != protagonist_id
            and world.area(entity_id) == area_id
            and (world.is_a(entity_id, "character") or world.is_a(entity_id, "group"))
            and world.is_visible(entity_id)
            and not entity_is_protected(state, entity_id)
        )
        things = tuple(
            entity_id
            for entity_id in world.visible_area_contents(area_id)
            if not (world.is_a(entity_id, "character") or world.is_a(entity_id, "group"))
            and not entity_is_protected(state, entity_id)
        )[:3]
        result.append((area_id, people, things))
    return tuple(result)


def reachable_listing_entity_ids(state: RuntimeState) -> frozenset[str]:
    """Return the people and first three things shown for reachable places."""
    return frozenset(entity_id for _, people, things in reachable_listing(state) for entity_id in (*people, *things))
