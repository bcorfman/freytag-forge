"""Apply and validate world changes proposed by a draft reply."""

from __future__ import annotations

from dataclasses import dataclass

from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_reply import Change
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids
from storygame.runtime.world_model import world_for


@dataclass(frozen=True)
class AppliedChanges:
    records: tuple[dict, ...]
    refusals: tuple[dict, ...] = ()


def _refusal(step: int, code: str, fields: list[str]) -> dict:
    return {"step": step, "code": code, "fields": fields}


def _bound(state: RuntimeState, name: str, field: str, index: int):
    binding = bind_name(state, name)
    if binding.status != "bound":
        return None, _refusal(7, "name_not_available", [f"changes.{index}.{field}"])
    return binding.entity_id, None


def _axis_for(world, entity_id: str, value: str) -> tuple[str | None, str | None]:
    lowered = value.casefold()
    for definition in world.axis_definitions(entity_id):
        if any(pole.casefold() == lowered for pole in definition["poles"]):
            return definition["name"], next(pole for pole in definition["poles"] if pole.casefold() == lowered)
        for alias, pole in definition["aliases"].items():
            if alias.casefold() == lowered:
                return definition["name"], pole
    return None, None


def _closed_destination(world, by: str, thing: str, to: str, under: bool) -> bool:
    return (
        not under
        and world.is_openable(to)
        and world.axis_values(to).get("open") == "closed"
        and by != to
        and not world.contains(to, by)
        and world.parent(thing) != to
    )


def _apply_one(state: RuntimeState, change: Change, index: int) -> tuple[dict | None, dict | None]:
    world = world_for(state.package, state.facts)
    thing, refusal = _bound(state, change.thing, "thing", index)
    if refusal:
        return None, refusal
    to = None
    if change.op == "move":
        to, refusal = _bound(state, change.to or "", "to", index)
        if refusal:
            return None, refusal
    by, refusal = _bound(state, change.by, "by", index)
    if refusal:
        return None, refusal
    if not (world.is_a(by, "character") or world.is_a(by, "group")):
        return None, _refusal(7, "actor_invalid", [f"changes.{index}"])
    if change.op == "move" and world.is_a(to, "group"):
        return None, _refusal(7, "holder_invalid", [f"changes.{index}"])
    if change.op == "move" and world.is_a(thing, "character") and world.is_a(to, "area") and world.parent(thing) != to:
        return None, _refusal(7, "travel_not_built", [f"changes.{index}"])

    targets = (thing, to) if to is not None else (thing,)
    openings = [world.containers_to_open(by, target) for target in targets]
    if any(opening is None for opening in openings):
        return None, _refusal(7, "out_of_reach", [f"changes.{index}"])
    closed = change.op == "move" and _closed_destination(world, by, thing, to, bool(change.under))
    if closed or any(opening for opening in openings):
        code = "opening_not_built" if by == state.package.world.protagonist_id else "container_closed"
        return None, _refusal(7, code, [f"changes.{index}"])
    if any(not world.can_reach(by, target).ok for target in targets):
        return None, _refusal(7, "out_of_reach", [f"changes.{index}"])

    if change.op == "move":
        previous, previous_relation = world.parent(thing), world.relation(thing)
        result = world.move(thing, to, under=bool(change.under), by=by)
        if not result.ok:
            return None, _refusal(7, "move_refused", [f"changes.{index}"])
        return {
            "op": "move",
            "thing": thing,
            "by": by,
            "to": to,
            "under": bool(change.under),
            "previous": previous,
            "previous_under": previous_relation == "under",
        }, None
    if change.op == "state":
        axis, _ = _axis_for(world, thing, change.value or "")
        previous = world.axis_values(thing).get(axis) if axis else None
        result = world.set_axis(thing, change.value or "")
        if not result.ok:
            return None, _refusal(7, "change_refused", [f"changes.{index}"])
        values = world.axis_values(thing)
        return {
            "op": "state",
            "thing": thing,
            "by": by,
            "value": values.get(axis),
            "axis": axis,
            "previous": previous,
        }, None
    previous = world.status(thing)
    result = world.set_status(thing, change.value or "")
    if not result.ok:
        return None, _refusal(7, "change_refused", [f"changes.{index}"])
    return {"op": "status", "thing": thing, "by": by, "value": change.value, "previous": previous}, None


def apply_changes(state: RuntimeState, changes: tuple[Change, ...]) -> AppliedChanges:
    before = state.facts.clone()
    records: list[dict] = []
    for index, change in enumerate(changes):
        record, refusal = _apply_one(state, change, index)
        if refusal:
            return AppliedChanges((), (refusal,))
        records.append(record)

    validator = ProgressionValidator(state.package)
    required = {
        dependency
        for transition in validator._reachable_transitions(state.current_scene_id)
        for dependency in transition.required_dependencies
    }
    unavailable = unavailable_entity_ids(state.package, state.facts)
    review = False
    for record, change in zip(records, changes, strict=True):
        thing = record["thing"]
        fallback = any(thing in validator._fallbacks(dependency) for dependency in required)
        if thing in required or (fallback and (change.op == "status" or thing in unavailable)):
            review = True
    refusals = []
    if review:
        refusals.append(_refusal(12, "review_not_built", ["changes"]))
    old_unsatisfied = set(validator.unsatisfied_dependencies(state.current_scene_id, before))
    new_unsatisfied = set(validator.unsatisfied_dependencies(state.current_scene_id, state.facts))
    if new_unsatisfied - old_unsatisfied:
        refusals.append(_refusal(13, "warning_not_built", ["changes"]))
    return AppliedChanges(tuple(records), tuple(refusals))
