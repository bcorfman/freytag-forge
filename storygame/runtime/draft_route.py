"""Route state and return-to-route handling."""

from __future__ import annotations

from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids


def is_off_route(state) -> bool:
    return any(fact.predicate == "off_route" and str(fact.value).lower() == "true" for fact in state.facts.asserted)


def route_remains(state) -> bool:
    ending = state.package.storylet_routes.sole_ending_scene_id
    validator = ProgressionValidator(state.package)
    available = unavailable_entity_ids(state.package, state.facts)
    paths = [(state.current_scene_id, {state.current_scene_id})]
    while paths:
        scene_id, seen = paths.pop()
        if scene_id == ending:
            return True
        for transition in state.package.pacing.transitions:
            if transition.source_scene_id != scene_id or transition.target_scene_id in seen:
                continue
            if all(
                dependency not in available
                or any(fallback not in available for fallback in validator._fallbacks(dependency))
                for dependency in transition.required_dependencies
            ):
                paths.append((transition.target_scene_id, {*seen, transition.target_scene_id}))
    return False


def return_to_route(state, before, text: str = "") -> dict:
    """Retract an off-route fact when the planned route becomes available again."""
    returned = False
    if is_off_route(state) and route_remains(state) and is_off_route(before):
        off_route = next(f for f in state.facts.asserted if f.predicate == "off_route")
        state.facts.retract_fact(off_route)
        returned = True

    if not returned:
        return {"record": {}, "text": text}

    sentence = "The story as planned can go on again."
    updates = {"objective_changed": True, "off_route": is_off_route(state)}
    return {"record": updates, "text": f"{text.rstrip()}\n\n{sentence}" if text else sentence}
