"""Apply and validate world changes proposed by a draft reply."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from storygame.runtime.contracts import FactOperation
from storygame.runtime.draft_checks import protected_harm_refusals
from storygame.runtime.draft_names import NameBinding, bind_name
from storygame.runtime.draft_reply import Change
from storygame.runtime.draft_travel import reachable_places, route_states
from storygame.runtime.engine_text import draft_name
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import closed_place_ids, world_for


@dataclass(frozen=True)
class AppliedChanges:
    records: tuple[dict, ...]
    refusals: tuple[dict, ...] = ()
    clarification_options: tuple[tuple[str, str], ...] = ()
    fixed_thing: str | None = None
    dropped_moves: tuple[dict, ...] = ()
    dropped_changes: tuple[dict, ...] = ()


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
    dropped: dict | None = None
    dropped_change: dict | None = None


def _refusal(step: int, code: str, fields: list[str]) -> dict:
    return {"step": step, "code": code, "fields": fields}


def _bound(
    state: RuntimeState,
    name: str,
    field: str,
    index: int,
    refs: Mapping[str, str],
    answered_entity_id: str | None = None,
):
    binding = bind_name(state, name, refs=refs)
    if binding.status == "new_ref":
        binding = NameBinding("bound", entity_id=refs[name])
    if binding.status == "ambiguous" and answered_entity_id in binding.candidates:
        binding = NameBinding("bound", entity_id=answered_entity_id)
    if binding.status == "unavailable":
        return None, _refusal(7, "name_not_available", [f"changes.{index}.{field}"])
    return binding, None


def _ambiguous_options(state: RuntimeState, candidates: tuple[str, ...], field: str, index: int):
    world = world_for(state.package, state.facts)
    names = tuple(draft_name(state, entity_id, world) for entity_id in candidates)
    if len({name.casefold() for name in names}) != len(names):
        return None, _refusal(7, "name_not_available", [f"changes.{index}.{field}"])
    return tuple(sorted(zip(candidates, names, strict=True), key=lambda item: (item[1].casefold(), item[0]))), None


def _ordinary_non_holder(world, entity_id: str) -> bool:
    if not world.is_a(entity_id, "thing"):
        return False
    for kind in ("area", "character", "group", "container", "supporter"):
        if world.is_a(entity_id, kind):
            return False
    if world.declared_seat_of(entity_id) is not None:
        return False
    return not world.seat_positions(entity_id)


def _apply_one(
    state: RuntimeState,
    change: Change,
    index: int,
    fixed_ids: set[str],
    leave_ids: set[str],
    refs: Mapping[str, str],
    answered_entity_id: str | None = None,
) -> _ApplyOneResult:
    world = world_for(state.package, state.facts)
    thing_binding, refusal = _bound(state, change.thing, "thing", index, refs, answered_entity_id)
    if refusal:
        if change.op == "state":
            return _ApplyOneResult(
                dropped_change={
                    "op": "state",
                    "thing": change.thing,
                    "value": change.value,
                    "reason": "unknown_thing",
                }
            )
        return _ApplyOneResult(refusal=refusal)
    if thing_binding.status == "ambiguous":
        options, option_refusal = _ambiguous_options(state, thing_binding.candidates, "thing", index)
        return _ApplyOneResult(question=_ChangeQuestion(options, option_refusal, "thing"))
    thing = thing_binding.entity_id
    if change.op == "state" and world.axis_for_value(thing, change.value or "") is None:
        return _ApplyOneResult(
            dropped_change={
                "op": "state",
                "thing": change.thing,
                "value": change.value,
                "reason": "undeclared_value",
            }
        )
    to = None
    if change.op == "place":
        to_binding, refusal = _bound(state, change.to or "", "to", index, refs, answered_entity_id)
        if refusal and change.to is not None:
            destination = change.to.strip()
            if destination.casefold().startswith("the "):
                destination = destination[4:].strip()
            if destination.casefold() == "floor":
                floor_area = world.floor_area(thing)
                if floor_area is not None:
                    to_binding = NameBinding("bound", entity_id=floor_area)
                    refusal = None
        if refusal:
            if (world.is_a(thing, "character") or world.is_a(thing, "group")) and not world.matching_ids_loose(
                change.to
            ):
                reason = world.unplaceable_move_reason(thing, None)
                if reason is not None:
                    return _ApplyOneResult(
                        dropped={"person": draft_name(state, thing, world), "target": change.to, "reason": reason}
                    )
            return _ApplyOneResult(refusal=refusal)
        if to_binding.status == "ambiguous":
            options, option_refusal = _ambiguous_options(state, to_binding.candidates, "to", index)
            return _ApplyOneResult(question=_ChangeQuestion(options, option_refusal, "to"))
        to = to_binding.entity_id
    by_binding, refusal = _bound(state, change.by, "by", index, refs, answered_entity_id)
    if refusal:
        return _ApplyOneResult(refusal=refusal)
    if by_binding.status == "ambiguous":
        return _ApplyOneResult(refusal=_refusal(7, "name_not_available", [f"changes.{index}.by"]))
    by = by_binding.entity_id
    if not (world.is_a(by, "character") or world.is_a(by, "group")):
        return _ApplyOneResult(refusal=_refusal(7, "actor_invalid", [f"changes.{index}"]))
    if change.op == "place" and (world.is_a(thing, "character") or world.is_a(thing, "group")):
        reason = world.unplaceable_move_reason(thing, to)
        if reason is not None:
            return _ApplyOneResult(
                dropped={"person": draft_name(state, thing, world), "target": change.to, "reason": reason}
            )
    if change.op == "place" and world.is_a(to, "group"):
        return _ApplyOneResult(refusal=_refusal(7, "holder_invalid", [f"changes.{index}"]))
    boarded = False
    if change.op == "place" and world.is_a(thing, "character"):
        protagonist = state.package.world.protagonist_id
        vehicle_id = to if world.is_a(to, "vehicle") else world.seat_anchor(to)
        eligible = thing == protagonist or thing in world.companions(protagonist)
        if vehicle_id is not None and eligible and world.area(thing) != world.area(vehicle_id):
            reachable, shut = reachable_places(state, thing)
            destination_area = world.area(vehicle_id)
            if destination_area in closed_place_ids(state.package, state.facts):
                return _ApplyOneResult(refusal=_refusal(7, "place_closed", [f"changes.{index}"]))
            if destination_area not in reachable:
                code = "way_shut" if destination_area in shut else "place_unreachable"
                return _ApplyOneResult(refusal=_refusal(7, code, [f"changes.{index}"]))
            boarded_result = world.move_to_vehicle(
                thing,
                vehicle_id,
                reachable,
                seat_id=to if world.is_a(to, "seat") else None,
            )
            if not boarded_result.ok:
                return _ApplyOneResult(refusal=_refusal(7, boarded_result.reason, [f"changes.{index}"]))
            to = world.parent(thing)
            boarded = True
    original_to = to
    if (
        change.op == "place"
        and not world.is_a(thing, "character")
        and not world.is_a(thing, "group")
        and not world.carried_characters(thing)
    ):
        to = world.holding_destination(thing, to, under=bool(change.under))
    travel = (
        change.op == "place"
        and world.is_a(to, "area")
        and world.area(thing) != to
        and (world.is_a(thing, "character") or world.is_a(thing, "group") or bool(world.carried_characters(thing)))
    )
    if travel and not boarded:
        protagonist = state.package.world.protagonist_id
        carried = world.carried_characters(thing)
        restricted = (
            thing == protagonist
            or thing in world.companions(protagonist)
            or world.is_a(thing, "group")
            or bool(carried)
        )
        if restricted:
            reachable, shut = reachable_places(state, thing)
            if to in closed_place_ids(state.package, state.facts):
                return _ApplyOneResult(refusal=_refusal(7, "place_closed", [f"changes.{index}"]))
            if to not in reachable:
                code = "way_shut" if to in shut else "place_unreachable"
                return _ApplyOneResult(refusal=_refusal(7, code, [f"changes.{index}"]))

    if change.op == "place" and not change.under:
        positions = world.seat_positions(to)
        if not world.has_room(to, thing):
            return _ApplyOneResult(refusal=_refusal(7, "seat_taken", [f"changes.{index}"]))
        if change.side is not None:
            occupant = next(
                (
                    candidate
                    for candidate in world.entity_ids()
                    if world.parent(candidate) == to and world.seat_side(candidate) == change.side
                ),
                None,
            )
            if change.side not in positions or (occupant is not None and occupant != thing):
                return _ApplyOneResult(refusal=_refusal(7, "seat_taken", [f"changes.{index}"]))

    lock_key_id = None
    if change.op == "state":
        lock_match = world.axis_for_value(thing, change.value or "")
        if lock_match is not None:
            lock_axis, lock_value = lock_match
            lock_axis_change = world.is_lockable(thing) and any(
                definition["name"] == lock_axis and set(definition["poles"]) == {"locked", "unlocked"}
                for definition in world.axis_definitions(thing)
            )
            if lock_axis_change and world.axis_values(thing).get(lock_axis) != lock_value:
                lock_key_id = world.key_held_for(thing, by)
                if lock_key_id is None:
                    return _ApplyOneResult(refusal=_refusal(7, "lock_needs_key", [f"changes.{index}"]))

    targets = (thing,) if travel or boarded else ((thing, to) if to is not None else (thing,))
    if change.op == "place":
        openings = (
            world.containers_to_open(by, thing)
            if travel or boarded
            else world.containers_to_open_for_move(by, thing, to, under=bool(change.under))
        )
    else:
        openings = world.containers_to_open(by, thing)
    if openings is None:
        return _ApplyOneResult(refusal=_refusal(7, "out_of_reach", [f"changes.{index}"]))
    added: list[dict] = []
    if openings:
        if by != state.package.world.protagonist_id or change.op == "damage":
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

    if change.op == "place":
        previous, previous_relation = world.parent(thing), world.relation(thing)
        companions = world.companions(thing) if world.is_a(thing, "character") else ()
        companion_placements = {
            companion: (world.parent(companion), world.relation(companion)) for companion in companions
        }
        old_area = world.area(thing)
        result = world.move(thing, to, under=bool(change.under), by=by, leave=leave_ids, side=change.side)
        if not result.ok:
            if world.fixed_in_view(thing, state.package.world.protagonist_id, fixed_ids):
                return _ApplyOneResult(fixed_thing=thing)
            if result.reason == "that parent cannot hold things" and _ordinary_non_holder(world, to):
                return _ApplyOneResult(
                    dropped_change={
                        "op": "place",
                        "thing": change.thing,
                        "to": change.to,
                        "by": change.by,
                        "reason": "destination_cannot_hold",
                    }
                )
            return _ApplyOneResult(refusal=_refusal(7, "move_refused", [f"changes.{index}"]))
        mover_record = {
            "op": "place",
            "thing": thing,
            "by": by,
            "to": world.parent(thing),
            "under": bool(change.under),
            "previous": previous,
            "previous_under": previous_relation == "under",
        }
        if to != original_to:
            mover_record["redirected_from"] = original_to
        companion_records = [
            {
                "op": "place",
                "thing": companion,
                "by": state.package.world.protagonist_id,
                "to": world.parent(companion),
                "under": False,
                "previous": companion_placements[companion][0],
                "previous_under": companion_placements[companion][1] == "under",
                "engine_added": True,
            }
            for companion in companions
            if world.parent(companion) != companion_placements[companion][0]
        ]
        if travel and (thing == state.package.world.protagonist_id or protagonist in world.carried_characters(thing)):
            for connection, (_, _, route_state) in zip(state.package.connections, route_states(state), strict=True):
                if (
                    route_state != "shut"
                    and world.contains(connection.to_place_id, to)
                    and old_area is not None
                    and world.contains(connection.from_place_id, old_area)
                    and not world.contains(connection.to_place_id, old_area)
                ):
                    for operation in connection.consequences:
                        state._apply_operation(
                            state.facts,
                            FactOperation(
                                operation=operation.op,
                                fact=Fact(
                                    predicate=operation.fact_id,
                                    subject="story",
                                    value=str(operation.value).lower(),
                                ),
                            ),
                        )
        return _ApplyOneResult(added + [mover_record] + companion_records)
    if change.op == "state":
        match = world.axis_for_value(thing, change.value or "")
        if match is None:
            return _ApplyOneResult(refusal=_refusal(7, "undeclared_state", [f"changes.{index}"]))
        axis = match[0]
        previous = world.axis_values(thing).get(axis) if axis else None
        is_lock_axis = world.is_lockable(thing) and any(
            definition["name"] == axis and set(definition["poles"]) == {"locked", "unlocked"}
            for definition in world.axis_definitions(thing)
        )
        if is_lock_axis and previous != match[1]:
            assert lock_key_id is not None
            result = (
                world.unlock(lock_key_id, thing, by=by)
                if match[1] == "unlocked"
                else world.lock(lock_key_id, thing, by=by)
            )
        else:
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
        added + [{"op": "damage", "thing": thing, "by": by, "value": change.value, "previous": previous}],
    )


def apply_changes(
    state: RuntimeState,
    changes: tuple[Change, ...],
    *,
    attempt_about: tuple[str, ...] = (),
    attempt_relocates: tuple[str, ...] = (),
    fixed_ids: set[str] | None = None,
    refs: Mapping[str, str] | None = None,
    answered_entity_id: str | None = None,
) -> AppliedChanges:
    if fixed_ids is None:
        fixed_ids = set()
    if refs is None:
        refs = {}
    before = state.facts.clone()
    records: list[dict] = []
    dropped: list[dict] = []
    dropped_changes: list[dict] = []
    for index, change in enumerate(changes):
        world = world_for(state.package, state.facts)
        leave_ids = {
            binding.entity_id
            for candidate in changes
            if (binding := _bound(state, candidate.thing, "thing", 0, refs, answered_entity_id)[0]) is not None
            and binding.status == "bound"
        }
        current_binding, _ = _bound(state, change.thing, "thing", index, refs, answered_entity_id)
        destination_binding, _ = _bound(state, change.to or "", "to", index, refs, answered_entity_id)
        if (
            change.op == "place"
            and current_binding is not None
            and current_binding.status == "bound"
            and current_binding.entity_id == state.package.world.protagonist_id
            and destination_binding is not None
            and destination_binding.status == "bound"
        ):
            for candidate in changes:
                if candidate.op != "place":
                    continue
                candidate_binding, _ = _bound(state, candidate.thing, "thing", index, refs, answered_entity_id)
                candidate_destination, _ = _bound(state, candidate.to or "", "to", index, refs, answered_entity_id)
                if (
                    candidate_binding is not None
                    and candidate_binding.status == "bound"
                    and candidate_binding.entity_id in world.companions(state.package.world.protagonist_id)
                    and candidate_destination is not None
                    and candidate_destination.status == "bound"
                    and candidate_destination.entity_id == destination_binding.entity_id
                ):
                    leave_ids.discard(candidate_binding.entity_id)
        result = _apply_one(state, change, index, fixed_ids, leave_ids, refs, answered_entity_id)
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
            return AppliedChanges(tuple(records), fixed_thing=result.fixed_thing)
        if result.dropped is not None:
            dropped.append(result.dropped)
            continue
        if result.dropped_change is not None:
            dropped_changes.append(result.dropped_change)
            continue
        records.extend(result.records or ())

    harm = protected_harm_refusals(state.model_copy(update={"facts": before}), state, changes, refs=refs)
    return AppliedChanges(
        tuple(records), tuple(harm), dropped_moves=tuple(dropped), dropped_changes=tuple(dropped_changes)
    )
