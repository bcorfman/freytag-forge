"""Names used by engine-owned draft text."""

from storygame.runtime.engine_text import fixed_actor_name, fixed_article_name
from storygame.runtime.world_model import display_name, world_for


def bearing_name(state, entity_id: str) -> str:
    world = world_for(state.package, state.facts)
    name = display_name(state.package, state.facts, world, entity_id)
    if world.is_a(entity_id, "character") or world.is_a(entity_id, "group"):
        return fixed_actor_name(state, entity_id, capitalize=False)
    return fixed_article_name(name)
