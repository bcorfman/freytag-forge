"""Travel queries used while drafting a turn."""

from __future__ import annotations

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
