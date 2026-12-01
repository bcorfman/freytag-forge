"""Deterministic fallback text for rejected draft pieces."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from storygame.runtime.draft_bearing import bearing_name
from storygame.runtime.draft_detour import active_detour, active_goal, goal_off
from storygame.runtime.draft_names import known_ids
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.world_model import world_for


def bearing_thing(state, reveal_ids: Sequence[str], *, exclude: Collection[str] = ()) -> str | None:
    """Return the first known, visible entity that can ground a fallback line."""
    current_scene = state.current_scene_id
    by_id = state.package.knowledge_indexes.by_id
    candidate_ids: list[str] = []

    def add(ids: Sequence[str]) -> None:
        for entity_id in ids:
            if entity_id not in candidate_ids:
                candidate_ids.append(entity_id)

    for reveal_id in reveal_ids:
        item = by_id.get(reveal_id)
        if item is not None:
            add(item.reach_entity_ids)
    for transition in state.package.pacing.transitions:
        if transition.source_scene_id == current_scene:
            add(transition.required_dependencies)
    for item in state.package.knowledge.knowledge:
        if current_scene not in item.available_in_scenes:
            continue
        if any(
            fact.predicate == "knowledge_narrated" and fact.subject == item.id and str(fact.value).lower() == "true"
            for fact in state.facts.asserted
        ):
            continue
        add(item.reach_entity_ids)

    world = world_for(state.package, state.facts)
    detour = active_detour(state)
    if detour is not None:
        known = known_ids(state)
        visible = set(world.perceivable_ids(state.package.world.protagonist_id))
        excluded = set(exclude) | {state.package.world.protagonist_id}
        for entity_id in (detour["detour_thing"], detour["detour_to"], detour["detour_at_risk"]):
            if entity_id not in excluded and entity_id in visible and entity_id in known:
                return entity_id
        return None
    visible = {entry.entity_id for entry in world.scene_view(state.package.world.protagonist_id)}
    known = known_ids(state)
    excluded = set(exclude) | {state.package.world.protagonist_id}
    qualified = [entity_id for entity_id in candidate_ids if entity_id in visible & known and entity_id not in excluded]
    for want_people in (False, True):
        for entity_id in qualified:
            is_person = world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
            if is_person == want_people:
                return entity_id
    return None


def fallback_line(state, reveal_ids: Sequence[str], *, not_done: bool = False) -> str:
    """Render the engine-owned line for a rejected or unfinished piece."""
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    goal = scene.objective.rstrip(".")
    if goal_off(state):
        goal = None
    elif active_goal(state) is not None:
        goal = active_goal(state).rstrip(".")
    prefix = "That part was not done. Type it again." if not_done else "That did not work."
    thing_id = bearing_thing(state, reveal_ids)
    if thing_id is None:
        return f"{prefix}" if goal is None else f"{prefix} Goal: {goal}."
    thing = bearing_name(state, thing_id)
    goal_text = "" if goal is None else f" Goal: {goal}."
    return f"{prefix}{goal_text} {protagonist_name(state.package)} can see {thing}."
