"""Names used by engine-owned draft text."""

from storygame.runtime.engine_text import draft_name, fixed_actor_name, fixed_article_name
from storygame.runtime.world_model import world_for


def bearing_name(state, entity_id: str) -> str:
    world = world_for(state.package, state.facts)
    name = draft_name(state, entity_id, world)
    if world.is_a(entity_id, "character") or world.is_a(entity_id, "group"):
        return fixed_actor_name(state, entity_id, capitalize=False)
    return fixed_article_name(name)
