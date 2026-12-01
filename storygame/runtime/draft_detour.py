"""Detour offers and the small world-model gate for starting one."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from storygame.runtime.draft_bearing import bearing_name
from storygame.runtime.draft_cues import PHASE_BOUNDS
from storygame.runtime.draft_names import NameBinding, bind_name
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.facts import Fact
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids
from storygame.runtime.world_model import world_for


def reply_format(protagonist: str) -> dict:
    return {
        "required": ["thing", "to", "at_risk"],
        "thing": f"The name or ref of who or what must get somewhere. Use {protagonist} for a place to reach.",
        "to": "The name or ref of the place, person or thing it must reach.",
        "at_risk": "The name or ref of one thing that is lost if time runs out. Not a person.",
    }


def is_off_route(state) -> bool:
    return any(fact.predicate == "off_route" and str(fact.value).lower() == "true" for fact in state.facts.asserted)


def _detour_facts(state) -> dict[str, str]:
    return {
        fact.predicate: str(fact.value)
        for fact in state.facts.asserted
        if fact.subject == "d1" and fact.predicate.startswith("detour_")
    }


def active_detour(state) -> dict[str, str] | None:
    facts = _detour_facts(state)
    return facts if facts.get("detour_status") == "active" else None


def goal_off(state) -> bool:
    return is_off_route(state) and active_detour(state) is None


def has_detour_facts(state) -> bool:
    return bool(_detour_facts(state))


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


def pressure_sentence(state) -> str | None:
    detour = active_detour(state)
    if detour is None:
        return None
    turns_left = int(detour["detour_deadline"]) - state.turn_index + 1
    return (
        f"If time runs out, {bearing_name(state, detour['detour_at_risk'])} will be gone for good. "
        f"Turns left: {turns_left}."
    )


def should_offer(state, earlier: Sequence, *, last_piece: bool) -> bool:
    if not last_piece or not is_off_route(state) or has_detour_facts(state) or state.pending_draft is not None:
        return False
    return (
        sum(
            record.detour is not None and record.detour.event in {"offered", "refused", "started"} for record in earlier
        )
        < 3
    )


def goal_sentence(state, thing_id: str, to_id: str) -> str:
    protagonist = bearing_name(state, state.package.world.protagonist_id)
    thing = bearing_name(state, thing_id)
    to = bearing_name(state, to_id)
    protagonist_id = state.package.world.protagonist_id
    if thing_id == protagonist_id:
        return f"{protagonist} must reach {to}."
    if to_id == protagonist_id:
        return f"{protagonist} must get hold of {thing}."
    return f"{protagonist} must get {thing} to {to}."


def active_goal(state) -> str | None:
    detour = active_detour(state)
    if detour is None:
        return None
    return goal_sentence(state, detour["detour_thing"], detour["detour_to"])


def _bound(state, value: str, refs: Mapping[str, str]) -> NameBinding:
    result = bind_name(state, value, refs=refs)
    if result.status == "new_ref":
        entity_id = refs.get(result.ref)
        return NameBinding("bound", entity_id=entity_id) if entity_id else result
    return result


def _needed(state) -> set[str]:
    validator = ProgressionValidator(state.package)
    needed: set[str] = set()
    for transition in validator._reachable_transitions(state.current_scene_id):
        needed.update(transition.required_dependencies)
        for dependency in transition.required_dependencies:
            needed.update(validator._fallbacks(dependency))
    for item in state.package.knowledge.knowledge:
        if not any(
            fact.predicate == "knowledge_narrated" and fact.subject == item.id and str(fact.value).lower() == "true"
            for fact in state.facts.asserted
        ):
            needed.update(item.reach_entity_ids)
    return needed


def check(state, proposal: object, refs: Mapping[str, str]) -> str | None:
    if not getattr(proposal, "detour_bad_format", False) and getattr(proposal, "detour", None) is None:
        return None
    if getattr(proposal, "detour_bad_format", False):
        return "detour_bad_format"
    world = world_for(state.package, state.facts)
    values = proposal.detour
    bindings = [_bound(state, values[key], refs) for key in ("thing", "to", "at_risk")]
    if any(binding.status != "bound" for binding in bindings):
        return "detour_name_not_available"
    thing_id, to_id, risk_id = (binding.entity_id for binding in bindings)
    protagonist = state.package.world.protagonist_id
    if world.is_a(thing_id, "area") or world.is_fixed(thing_id):
        return "detour_cannot_move"
    here = world.area(protagonist)
    reachable = set(reachable_places(state)[0])
    valid_place = (
        (world.is_a(to_id, "area") and (to_id == here or to_id in reachable))
        or to_id == protagonist
        or to_id in world.perceivable_ids(protagonist)
    )
    if world.is_a(to_id, "character") or world.is_a(to_id, "group"):
        valid_place = valid_place and world.area(to_id) == here
    if not valid_place:
        return "detour_bad_place"
    trial = world_for(state.package, state.facts.clone())
    if not trial.move(thing_id, to_id).ok:
        return "detour_bad_place"
    if world.contains(to_id, thing_id):
        return "detour_already_met"
    needed = _needed(state)
    if risk_id in needed or (thing_id != protagonist and thing_id in needed):
        return "detour_needed"
    if detour_bad_risk(state, risk_id):
        return "detour_bad_risk"
    return None


def detour_bad_risk(state, risk_id: str) -> bool:
    world = world_for(state.package, state.facts)
    needed = _needed(state)
    protected = set(state.package.world.protected_entities)
    unavailable = unavailable_entity_ids(state.package, state.facts)
    if (
        risk_id in needed
        or world.is_a(risk_id, "character")
        or world.is_a(risk_id, "group")
        or world.is_a(risk_id, "area")
        or risk_id in protected
        or world.status(risk_id) == "destroyed"
        or risk_id in unavailable
    ):
        return True
    for entity_id in world.entity_ids():
        if (
            entity_id != risk_id
            and world.contains(risk_id, entity_id)
            and (
                world.is_a(entity_id, "character")
                or world.is_a(entity_id, "group")
                or world.is_a(entity_id, "area")
                or entity_id in protected
                or entity_id in needed
            )
        ):
            return True
    return False


def end_checks(state, before, text: str = "") -> dict:
    """Resolve an active detour and retract an off-route fact when the route returns."""
    detour = active_detour(state)
    starting_detour = detour
    event = None
    destroyed = False
    if detour is not None:
        world = world_for(state.package, state.facts)
        if world.contains(detour["detour_to"], detour["detour_thing"]):
            event = "won"
        elif state.current_scene_id != detour["detour_scene"]:
            event = "left"
        elif state.turn_index >= int(detour["detour_deadline"]):
            event = "out_of_time"
            if not detour_bad_risk(state, detour["detour_at_risk"]):
                result = world.set_status(detour["detour_at_risk"], "destroyed")
                destroyed = result.ok and world.status(detour["detour_at_risk"]) == "destroyed"
        if event is not None:
            status = next(f for f in state.facts.asserted if f.subject == "d1" and f.predicate == "detour_status")
            state.facts.retract_fact(status)
            state.facts.assert_fact(Fact(predicate="detour_status", subject="d1", value=event))

    returned = False
    if is_off_route(state) and route_remains(state) and is_off_route(before):
        off_route = next(f for f in state.facts.asserted if f.predicate == "off_route")
        state.facts.retract_fact(off_route)
        returned = True
        if event is None:
            event = "returned"
        if starting_detour is not None and event == "returned":
            status = next(f for f in state.facts.asserted if f.subject == "d1" and f.predicate == "detour_status")
            state.facts.retract_fact(status)
            state.facts.assert_fact(Fact(predicate="detour_status", subject="d1", value="returned"))

    if event is None and not returned:
        return {"record": {}, "text": text}
    record_event = event or "returned"
    sentences = []
    if event == "won":
        sentences.append(f"{protagonist_name(state.package)} made it in time.")
    elif event == "out_of_time":
        sentences.append(
            "Time runs out. "
            f"{protagonist_name(state.package)} has lost "
            f"{bearing_name(state, detour['detour_at_risk'])} for good."
            if destroyed
            else "Time runs out."
        )
    if returned:
        sentences.append("The story as planned can go on again.")
    if event in {"won", "left", "out_of_time"} and is_off_route(state):
        sentences.append(
            "The story as planned still cannot finish. "
            f"{protagonist_name(state.package)} can keep going, with no set goal."
        )
    updates = {
        "detour": {"id": "d1" if starting_detour is not None else None, "event": record_event, "code": None},
        "objective_changed": event in {"won", "returned"},
        "off_route": is_off_route(state),
    }
    sentence = " ".join(sentences)
    return {"record": updates, "text": f"{text.rstrip()}\n\n{sentence}" if text and sentence else text or sentence}


def start(state, proposal: object, refs: Mapping[str, str], record_turn: int) -> None:
    ids = {key: _bound(state, proposal.detour[key], refs).entity_id for key in ("thing", "to", "at_risk")}
    phase = next(
        item.metadata.freytag_phase for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id
    )
    deadline = record_turn + PHASE_BOUNDS[phase].stall
    for predicate, value in (
        ("detour_status", "active"),
        ("detour_thing", ids["thing"]),
        ("detour_to", ids["to"]),
        ("detour_at_risk", ids["at_risk"]),
        ("detour_deadline", str(deadline)),
        ("detour_scene", state.current_scene_id),
    ):
        state.facts.assert_fact(Fact(predicate=predicate, subject="d1", value=value))


def apply_offer(state, record_values: Mapping, reply: object, refs: Mapping[str, str]) -> dict:
    if not is_off_route(state) or record_values.get("detour") is None:
        return {}
    if getattr(reply, "detour", None) is None and not getattr(reply, "detour_bad_format", False):
        return {}
    code = check(state, reply, refs)
    if code is not None:
        return {"detour": {"id": None, "event": "refused", "code": code}}
    ids = {key: _bound(state, reply.detour[key], refs).entity_id for key in ("thing", "to", "at_risk")}
    goal = goal_sentence(state, ids["thing"], ids["to"]).rstrip(".")
    risk = bearing_name(state, ids["at_risk"])
    start(state, reply, refs, record_values["turn_before"] + 1)
    return {
        "detour": {"id": "d1", "event": "started", "code": None},
        "branch_id": "d1",
        "objective_changed": True,
        "text": record_values["text"] + f"\n\n{goal} before time runs out. If not, {risk} will be gone for good.",
    }
