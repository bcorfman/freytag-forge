"""Apply and validate world changes proposed by a draft reply."""

from __future__ import annotations

from dataclasses import dataclass

from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_reply import Change
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids
from storygame.runtime.world_model import display_name, world_for


@dataclass(frozen=True)
class AppliedChanges:
    records: tuple[dict, ...]
    refusals: tuple[dict, ...] = ()
    clarification_options: tuple[tuple[str, str], ...] = ()
    fixed_thing: str | None = None
    fixed_actor: str | None = None


@dataclass(frozen=True)
class _ChangeQuestion:
    options: tuple[tuple[str, str], ...]
    refusal: dict | None
    field: str


@dataclass(frozen=True)
class _ApplyOneResult:
    records: list[dict] | None = None
    refusal: dict | None = None
    question: _ChangeQuestion | None = None
    fixed_thing: str | None = None
    fixed_actor: str | None = None


def _refusal(step: int, code: str, fields: list[str]) -> dict:
    return {"step": step, "code": code, "fields": fields}


def _bound(state: RuntimeState, name: str, field: str, index: int):
    binding = bind_name(state, name)
    if binding.status == "unavailable":
        return None, _refusal(7, "name_not_available", [f"changes.{index}.{field}"])
    return binding, None


def _ambiguous_options(state: RuntimeState, candidates: tuple[str, ...], field: str, index: int):
    world = world_for(state.package, state.facts)
    names = tuple(display_name(state.package, state.facts, world, entity_id) for entity_id in candidates)
    if len({name.casefold() for name in names}) != len(names):
        return None, _refusal(7, "name_not_available", [f"changes.{index}.{field}"])
    return tuple(sorted(zip(candidates, names, strict=True), key=lambda item: (item[1].casefold(), item[0]))), None


def _apply_one(state: RuntimeState, change: Change, index: int, fixed_ids: set[str]) -> _ApplyOneResult:
    world = world_for(state.package, state.facts)
    thing_binding, refusal = _bound(state, change.thing, "thing", index)
    if refusal:
        return _ApplyOneResult(refusal=refusal)
    if thing_binding.status == "ambiguous":
        options, option_refusal = _ambiguous_options(state, thing_binding.candidates, "thing", index)
        return _ApplyOneResult(question=_ChangeQuestion(options, option_refusal, "thing"))
    thing = thing_binding.entity_id
    to = None
    if change.op == "move":
        to_binding, refusal = _bound(state, change.to or "", "to", index)
        if refusal:
            return _ApplyOneResult(refusal=refusal)
        if to_binding.status == "ambiguous":
            options, option_refusal = _ambiguous_options(state, to_binding.candidates, "to", index)
            return _ApplyOneResult(question=_ChangeQuestion(options, option_refusal, "to"))
        to = to_binding.entity_id
    by_binding, refusal = _bound(state, change.by, "by", index)
    if refusal:
        return _ApplyOneResult(refusal=refusal)
    if by_binding.status == "ambiguous":
        return _ApplyOneResult(refusal=_refusal(7, "name_not_available", [f"changes.{index}.by"]))
    by = by_binding.entity_id
    if not (world.is_a(by, "character") or world.is_a(by, "group")):
        return _ApplyOneResult(refusal=_refusal(7, "actor_invalid", [f"changes.{index}"]))
    if change.op == "move" and world.is_a(to, "group"):
        return _ApplyOneResult(refusal=_refusal(7, "holder_invalid", [f"changes.{index}"]))
    if change.op == "move" and world.is_a(thing, "character") and world.is_a(to, "area") and world.parent(thing) != to:
        return _ApplyOneResult(refusal=_refusal(7, "travel_not_built", [f"changes.{index}"]))

    targets = (thing, to) if to is not None else (thing,)
    if change.op == "move":
        openings = world.containers_to_open_for_move(by, thing, to, under=bool(change.under))
    else:
        openings = world.containers_to_open(by, thing)
    if openings is None:
        return _ApplyOneResult(refusal=_refusal(7, "out_of_reach", [f"changes.{index}"]))
    added: list[dict] = []
    if openings:
        if by != state.package.world.protagonist_id or change.op == "status":
            return _ApplyOneResult(refusal=_refusal(7, "container_closed", [f"changes.{index}"]))
        for container in openings:
            if not world.can_reach(by, container).ok:
                return _ApplyOneResult(refusal=_refusal(7, "out_of_reach", [f"changes.{index}"]))
            previous = world.axis_values(container).get("open")
            result = world.set_axis(container, "open")
            if not result.ok:
                return _ApplyOneResult(refusal=_refusal(7, "change_refused", [f"changes.{index}"]))
            added.append(
                {
                    "op": "state",
                    "thing": container,
                    "by": by,
                    "value": "open",
                    "axis": "open",
                    "previous": previous,
                    "engine_added": True,
                }
            )
    if any(not world.can_reach(by, target).ok for target in targets):
        return _ApplyOneResult(refusal=_refusal(7, "out_of_reach", [f"changes.{index}"]))

    if change.op == "move":
        previous, previous_relation = world.parent(thing), world.relation(thing)
        result = world.move(thing, to, under=bool(change.under), by=by)
        if not result.ok:
            if world.fixed_in_view(thing, state.package.world.protagonist_id, fixed_ids):
                return _ApplyOneResult(fixed_thing=thing, fixed_actor=by)
            return _ApplyOneResult(refusal=_refusal(7, "move_refused", [f"changes.{index}"]))
        return _ApplyOneResult(
            added
            + [
                {
                    "op": "move",
                    "thing": thing,
                    "by": by,
                    "to": to,
                    "under": bool(change.under),
                    "previous": previous,
                    "previous_under": previous_relation == "under",
                }
            ],
        )
    if change.op == "state":
        match = world.axis_for_value(thing, change.value or "")
        axis = match[0] if match else None
        previous = world.axis_values(thing).get(axis) if axis else None
        result = world.set_axis(thing, change.value or "")
        if not result.ok:
            return _ApplyOneResult(refusal=_refusal(7, "change_refused", [f"changes.{index}"]))
        values = world.axis_values(thing)
        return _ApplyOneResult(
            added
            + [
                {
                    "op": "state",
                    "thing": thing,
                    "by": by,
                    "value": values.get(axis),
                    "axis": axis,
                    "previous": previous,
                }
            ],
        )
    previous = world.status(thing)
    result = world.set_status(thing, change.value or "")
    if not result.ok:
        return _ApplyOneResult(refusal=_refusal(7, "change_refused", [f"changes.{index}"]))
    return _ApplyOneResult(
        added + [{"op": "status", "thing": thing, "by": by, "value": change.value, "previous": previous}],
    )


def apply_changes(
    state: RuntimeState,
    changes: tuple[Change, ...],
    *,
    attempt_about: tuple[str, ...] = (),
    attempt_relocates: tuple[str, ...] = (),
    fixed_ids: set[str] | None = None,
) -> AppliedChanges:
    if fixed_ids is None:
        fixed_ids = set()
    before = state.facts.clone()
    records: list[dict] = []
    for index, change in enumerate(changes):
        result = _apply_one(state, change, index, fixed_ids)
        if result.question is not None:
            question = result.question
            if question.refusal is not None:
                return AppliedChanges((), (question.refusal,))
            name = change.thing if question.field == "thing" else change.to
            if question.field == "thing" or name in attempt_about or name in attempt_relocates:
                return AppliedChanges((), (), question.options)
            return AppliedChanges((), (_refusal(7, "name_not_available", [f"changes.{index}.{question.field}"]),))
        if result.refusal:
            return AppliedChanges((), (result.refusal,))
        if result.fixed_thing is not None:
            return AppliedChanges(tuple(records), fixed_thing=result.fixed_thing, fixed_actor=result.fixed_actor)
        records.extend(result.records or ())

    validator = ProgressionValidator(state.package)
    required = {
        dependency
        for transition in validator._reachable_transitions(state.current_scene_id)
        for dependency in transition.required_dependencies
    }
    unavailable = unavailable_entity_ids(state.package, state.facts)
    review = False
    for record in records:
        thing = record["thing"]
        fallback = any(thing in validator._fallbacks(dependency) for dependency in required)
        if thing in required or (fallback and (record["op"] == "status" or thing in unavailable)):
            review = True
    refusals = []
    if review:
        refusals.append(_refusal(12, "review_not_built", ["changes"]))
    old_unsatisfied = set(validator.unsatisfied_dependencies(state.current_scene_id, before))
    new_unsatisfied = set(validator.unsatisfied_dependencies(state.current_scene_id, state.facts))
    if new_unsatisfied - old_unsatisfied:
        refusals.append(_refusal(13, "warning_not_built", ["changes"]))
    return AppliedChanges(tuple(records), tuple(refusals))
