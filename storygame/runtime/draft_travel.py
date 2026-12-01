"""Travel queries used while drafting a turn."""

from __future__ import annotations

from storygame.runtime.knowledge import entity_is_protected
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for


def _current_scene(state: RuntimeState):
    return next(scene for scene in state.package.scenes if scene.metadata.scene_id == state.current_scene_id)


def ground_root(state: RuntimeState) -> str:
    """Return the scene-grounded area used for travel discovery."""
    metadata = _current_scene(state).metadata
    location_id = metadata.location_id
    protagonist_id = state.package.world.protagonist_id
    placement = metadata.character_placements.get(protagonist_id)
    if placement is None:
        placement = metadata.item_placements.get(protagonist_id)
    placed_id = placement.parent if hasattr(placement, "parent") else placement
    if placed_id is None:
        return location_id
    common = world_for(state.package, state.facts).smallest_common_area(location_id, placed_id)
    return common or location_id


def route_states(state: RuntimeState) -> tuple[tuple[str, str, str], ...]:
    """Return package connections with their current access state."""
    return tuple(
        (
            connection.from_place_id,
            connection.to_place_id,
            "free"
            if connection.access_fact_id is None
            else (
                "open"
                if any(fact.value == "true" for fact in state.facts.matching(connection.access_fact_id, "story"))
                else "shut"
            ),
        )
        for connection in state.package.connections
    )


def reachable_places(state: RuntimeState, mover_id: str | None = None):
    """Return reachable and shut areas for the requested or protagonist mover."""
    protagonist_id = state.package.world.protagonist_id
    return world_for(state.package, state.facts).reachable_areas(
        ground_root(state), route_states(state), mover_id or protagonist_id
    )


def reachable_listing(state: RuntimeState) -> tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]:
    """Return each listed place with its listed people and things in request order."""
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    reachable, _ = reachable_places(state)
    result = []
    for area_id in world.areas_by_closeness(here_id, reachable)[:6]:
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
