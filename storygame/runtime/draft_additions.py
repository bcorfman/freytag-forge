"""Validate and stage invented world details from a draft reply."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass, field, replace

from worldkeeper import BatchItem

from storygame.runtime.draft_names import NameBinding, bind_name, new_name_available
from storygame.runtime.draft_reply import Addition, Change
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for, world_schema_for


@dataclass(frozen=True)
class AppliedAdditions:
    records: tuple[dict, ...] = ()
    refusals: tuple[dict, ...] = ()
    before_world: object | None = None
    merged_into: dict[str, str] = field(default_factory=dict)
    made: tuple[str, ...] = ()


def _refusal(code: str, field: str) -> AppliedAdditions:
    return AppliedAdditions(refusals=({"step": 7, "code": code, "fields": [field]},))


def _name_key(name: str) -> str:
    return " ".join(name.casefold().split())


def _words(value: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", value.casefold()))


def _same_word(left: str, right: str) -> bool:
    return (
        left == right
        or (len(left) > 2 and left.endswith("s") and left[:-1] == right)
        or (len(right) > 2 and right.endswith("s") and right[:-1] == left)
    )


def _without_possessive(name: str, state=None) -> str | None:
    parts = name.strip().split()
    if not parts:
        return ""
    if parts[0].casefold() in {"my", "her", "his", "their", "our", "your"}:
        stripped = parts[1:]
    else:
        possessive_index = next(
            (
                index
                for index, part in enumerate(parts)
                if re.search(r"['’]s$", part, re.IGNORECASE)
                and all(word.casefold() in {"a", "an", "the"} for word in parts[:index])
            ),
            None,
        )
        stripped = parts[possessive_index + 1 :] if possessive_index is not None else parts
    if stripped and stripped[0].casefold() in {"a", "an", "the"}:
        stripped = stripped[1:]
    if not stripped:
        return ""
    stripped_name = " ".join(stripped)
    if state is None:
        return stripped_name
    if bind_name(state, stripped_name).status in {"bound", "ambiguous"}:
        return None
    for end in range(1, len(stripped)):
        if bind_name(state, " ".join(stripped[:end])).status == "bound":
            return None
    return stripped_name


def _name_words_in_command(name: str, command_words: tuple[str, ...]) -> bool:
    original_words = _words(name)
    stripped = _without_possessive(name)
    words = _words(stripped) if stripped else original_words
    return all(any(_same_word(word, command_word) for command_word in command_words) for word in words)


def denied_addition_refs(prose, additions, changes, commitments, *, command: str = "") -> frozenset[str]:
    """Return additions that the prose denies without another reply field naming them."""
    denied = set()
    prose_casefolded = prose.casefold()
    for addition in additions:
        if addition.made_from or _name_words_in_command(addition.name, _words(command)):
            continue
        pattern = r"\bno (a |an |the )?" + re.escape(addition.name) + r"\b"
        if re.search(pattern, prose_casefolded, re.IGNORECASE) is None:
            continue
        name = addition.name.casefold()
        ref = addition.ref.casefold()
        named_elsewhere = any(other is not addition and other.parent.casefold() in {name, ref} for other in additions)
        named_elsewhere = named_elsewhere or any(
            name in repr(item).casefold() or ref in repr(item).casefold() for item in (*changes, *commitments)
        )
        if not named_elsewhere:
            denied.add(addition.ref)
    return frozenset(denied)


def _source_entity(state: RuntimeState, source_name: str, command_words, target_name: str) -> str | None:
    source = bind_name(state, source_name)
    if source.status != "bound" or not _name_words_in_command(source_name, command_words):
        return None
    world = world_for(state.package, state.facts)
    entity_id = source.entity_id
    if entity_id is None or _name_key(source_name) == _name_key(target_name):
        return None
    if not world.can_reach(state.package.world.protagonist_id, entity_id).ok:
        return None
    if world.is_a(entity_id, "character") or world.is_a(entity_id, "group") or world.is_a(entity_id, "area"):
        return None
    return entity_id


def _made_sources(state: RuntimeState, target_name: str, names, command_words) -> tuple[str, ...]:
    sources = []
    source_ids = set()
    for source_name in names:
        entity_id = _source_entity(state, source_name, command_words, target_name)
        if entity_id is not None and entity_id not in source_ids:
            sources.append(source_name)
            source_ids.add(entity_id)
    return tuple(sources)


def _made_ref(state: RuntimeState, additions: tuple[Addition, ...]) -> str:
    used = {addition.ref for addition in additions} | set(world_for(state.package, state.facts).entity_ids())
    serial = 1
    while f"new{serial}" in used:
        serial += 1
    return f"new{serial}"


def _prepare_makes(
    state: RuntimeState, additions: tuple[Addition, ...], makes, about, command: str
) -> tuple[tuple[Addition, ...], frozenset[str], AppliedAdditions | None, tuple[str, ...]]:
    command_words = _words(command)
    made_names = tuple(name for name in makes[:2] if _name_words_in_command(name, command_words))
    made_keys = frozenset(_name_key(name) for name in made_names)
    by_name = {_name_key(addition.name): addition for addition in additions}
    ignored_refs = set()
    prepared = list(additions)
    applied_made_names = []
    for name in made_names:
        binding = bind_name(state, name)
        world = world_for(state.package, state.facts)
        if (
            binding.status == "bound"
            and binding.entity_id is not None
            and world.is_a(binding.entity_id, "thing")
            and world.can_reach(state.package.world.protagonist_id, binding.entity_id).ok
        ):
            existing = by_name.get(_name_key(name))
            if existing is not None:
                ignored_refs.add(existing.ref)
            continue
        addition = by_name.get(_name_key(name))
        made_from = addition.made_from if addition is not None else ()
        source_names = (*made_from, *about)
        sources = _made_sources(state, name, source_names, command_words)
        if addition is not None and addition.made_from:
            invalid = any(_source_entity(state, source, command_words, name) is None for source in addition.made_from)
            if invalid:
                index = additions.index(addition)
                return (), made_keys, _refusal("player_named_creation", f"additions.{index}.name"), ()
        if not sources:
            if addition is not None:
                index = additions.index(addition)
                return (), made_keys, _refusal("player_named_creation", f"additions.{index}.name"), ()
            continue
        if addition is not None:
            replacement = replace(addition, made_from=sources) if not addition.made_from else addition
            prepared = [replacement if item.ref == addition.ref else item for item in prepared]
            applied_made_names.append(name)
            continue
        protagonist = state.package.world.protagonist_id
        prepared.append(
            Addition(
                ref=_made_ref(state, tuple(prepared)),
                name=name,
                kind="thing",
                parent=world.name(protagonist),
                under=False,
                fixed=False,
                description="",
                role="scenery",
                points_to=None,
                person=None,
                connects_to=(),
                made_from=sources,
            )
        )
        applied_made_names.append(name)
    return tuple(item for item in prepared if item.ref not in ignored_refs), made_keys, None, tuple(applied_made_names)


def _validate_command_named_additions(
    state: RuntimeState, additions: tuple[Addition, ...], command: str, makes=()
) -> AppliedAdditions | None:
    if not command:
        return None
    command_words = _words(command)
    for index, addition in enumerate(additions):
        field = f"additions.{index}.name"
        player_named = _name_words_in_command(addition.name, command_words)
        if player_named and _name_key(addition.name) not in makes:
            return _refusal("player_named_creation", field)
        if not addition.made_from:
            if player_named:
                return _refusal("player_named_creation", field)
            continue
        parent = bind_name(state, addition.parent)
        for source_name in addition.made_from:
            source = bind_name(state, source_name)
            if source.status != "bound" or not _name_words_in_command(source_name, command_words):
                return _refusal("player_named_creation", field)
            world = world_for(state.package, state.facts)
            protagonist = state.package.world.protagonist_id
            if (
                source.entity_id is None
                or (parent.status == "bound" and source.entity_id == parent.entity_id)
                or source.entity_id == bind_name(state, addition.name).entity_id
                or not world.can_reach(protagonist, source.entity_id).ok
                or world.is_a(source.entity_id, "character")
                or world.is_a(source.entity_id, "group")
                or world.is_a(source.entity_id, "area")
            ):
                return _refusal("player_named_creation", field)
    return None


def invented_people_count(state: RuntimeState) -> int:
    world = world_for(state.package, state.facts)
    return sum(
        1
        for fact in state.facts.asserted
        if fact.predicate == "invention_scene"
        and fact.value == state.current_scene_id
        and (world.is_a(fact.subject, "character") or world.is_a(fact.subject, "group"))
    )


def invented_places_count(state: RuntimeState) -> int:
    world = world_for(state.package, state.facts)
    return sum(
        1
        for fact in state.facts.asserted
        if fact.predicate == "invention_scene"
        and fact.value == state.current_scene_id
        and world.is_a(fact.subject, "area")
    )


def _next_invention_serial(state: RuntimeState) -> int:
    serials = [
        int(fact.value)
        for fact in state.facts.matching("invention_serial")
        if fact.value is not None and fact.value.isdigit()
    ]
    return max(serials, default=0) + 1


def _merge_target(state: RuntimeState, addition: Addition) -> str | None:
    binding = bind_name(state, addition.name)
    match binding:
        case NameBinding(status="bound", entity_id=str(entity_id)):
            pass
        case _:
            return None
    world = world_for(state.package, state.facts)
    reachable, _ = reachable_places(state)
    in_reachable_place = world.area(entity_id) in reachable and world.is_visible(entity_id)
    if not in_reachable_place:
        return None
    if addition.kind == "area":
        return entity_id if world.is_a(entity_id, "area") else None
    if addition.kind in {"person", "character", "group"}:
        return entity_id if world.is_a(entity_id, "character") or world.is_a(entity_id, "group") else None
    return entity_id if world.is_a(entity_id, "thing") else None


def _validate_basic(state: RuntimeState, additions: tuple[Addition, ...]) -> AppliedAdditions | None:
    seen_names: set[str] = set()
    merged_records = []
    people = invented_people_count(state)
    places = invented_places_count(state)
    for index, addition in enumerate(additions):
        field = f"additions.{index}"
        name_available = new_name_available(state, addition.name)
        merged_into = None if name_available else _merge_target(state, addition)
        if addition.kind in {"character", "group"}:
            people += merged_into is None
            if people > 2:
                return _refusal("too_many_people", f"{field}.kind")
        if addition.kind == "area":
            places += merged_into is None
            if places > 1:
                return _refusal("too_many_places", f"{field}.kind")
            if merged_into is None and state.phase == "climax":
                return _refusal("no_places_now", f"{field}.kind")
        if (merged_into is None and not name_available) or _name_key(addition.name) in seen_names:
            return _refusal("name_not_available", f"{field}.name")
        seen_names.add(_name_key(addition.name))
        if merged_into is not None:
            merged_records.append(
                {
                    "ref": addition.ref,
                    "id": merged_into,
                    "kind": addition.kind,
                    "role": "scenery",
                    "points_to": None,
                    "downgraded": False,
                    "origin_turn": state.turn_index,
                }
            )
        if not addition.description.strip() and not addition.made_from:
            return _refusal("bad_description", f"{field}.description")
    return AppliedAdditions(tuple(merged_records)) if merged_records else None


def _connection_target(state, source, target_name, ref_ids, additions, reachable_before):
    world = world_for(state.package, state.facts)
    refs = {item.ref: item for item in additions}
    if target_name in refs:
        if not world.is_a(ref_ids[target_name], "area") or target_name == source.ref:
            return None, "bad_connection"
        return ref_ids[target_name], None
    if re.fullmatch(r"new\d+", target_name):
        return None, "bad_reference"
    binding = bind_name(state, target_name)
    if binding.status != "bound":
        return None, "name_not_available"
    if not world.is_a(binding.entity_id, "area"):
        return None, "bad_connection"
    authored = set(world_schema_for(state.package).entities)
    if binding.entity_id in authored and binding.entity_id not in reachable_before:
        return None, "bad_connection"
    return binding.entity_id, None


def _apply_connections(state, additions, ref_ids, reachable_before):
    world = world_for(state.package, state.facts)
    for index, addition in enumerate(additions):
        if addition.kind != "area":
            continue
        seen = set()
        for target_name in addition.connects_to:
            if target_name in seen:
                continue
            seen.add(target_name)
            target_id, error = _connection_target(state, addition, target_name, ref_ids, additions, reachable_before)
            if error is not None:
                return _refusal(error, f"additions.{index}.connects_to")
            if not world.add_connection(ref_ids[addition.ref], target_id).ok:
                return _refusal("bad_connection", f"additions.{index}.connects_to")
    created = {ref_ids[addition.ref] for addition in additions if addition.kind == "area"}
    reachable, _ = reachable_places(state)
    if not created.issubset(reachable):
        index = next(index for index, addition in enumerate(additions) if addition.kind == "area")
        return _refusal("place_unconnected", f"additions.{index}.connects_to")
    return None


def _parent_refs(additions: tuple[Addition, ...]) -> tuple[dict[str, Addition], dict[str, str]]:
    by_ref = {addition.ref: addition for addition in additions}
    return by_ref, {addition.ref: addition.parent for addition in additions if addition.parent in by_ref}


def _validate_parent_bindings(
    state: RuntimeState, additions: tuple[Addition, ...], merged_refs: Collection[str] = ()
) -> AppliedAdditions | None:
    by_ref, _ = _parent_refs(additions)
    for index, addition in enumerate(additions):
        field = f"additions.{index}.parent"
        if addition.parent in merged_refs:
            continue
        if re.fullmatch(r"new\d+", addition.parent):
            if addition.parent not in by_ref:
                return _refusal("bad_reference", field)
            continue
        binding = bind_name(state, addition.parent)
        if binding.status != "bound":
            return _refusal("name_not_available", field)
        world = world_for(state.package, state.facts)
        parent_place = world.area(binding.entity_id)
        if addition.kind != "area" and parent_place is not None and parent_place not in reachable_places(state)[0]:
            return _refusal("parent_unreachable", field)
    return None


def _validate_opens(
    state: RuntimeState, additions: tuple[Addition, ...]
) -> tuple[dict[str, str], AppliedAdditions | None]:
    world = world_for(state.package, state.facts)
    reachable, _ = reachable_places(state)
    refs = {addition.ref for addition in additions}
    names = {addition.name for addition in additions}
    targets = {}
    for index, addition in enumerate(additions):
        if addition.opens is None:
            continue
        field = f"additions.{index}.opens"
        if addition.opens in refs or addition.opens in names:
            return {}, _refusal("bad_opens", field)
        binding = bind_name(state, addition.opens)
        if binding.status != "bound":
            return {}, _refusal("bad_opens", field)
        target_id = binding.entity_id
        if not world.is_lockable(target_id) or world.area(target_id) not in reachable:
            return {}, _refusal("bad_opens", field)
        targets[addition.ref] = target_id
    return targets, None


def _batch_items(
    state: RuntimeState, additions: tuple[Addition, ...], merged_ids: dict[str, str]
) -> tuple[BatchItem, ...]:
    refs = {addition.ref for addition in additions}
    items = []
    for addition in additions:
        parent = (
            {"parent_id": merged_ids[addition.parent]}
            if addition.parent in merged_ids
            else {"parent_ref": addition.parent}
            if addition.parent in refs
            else {"parent_id": bind_name(state, addition.parent).entity_id}
        )
        items.append(
            BatchItem(
                addition.ref,
                addition.name,
                kind=addition.kind,
                under=addition.under,
                fixed=addition.fixed,
                **parent,
            )
        )
    return tuple(items)


def _fixed_move_refusal(
    state: RuntimeState, additions: tuple[Addition, ...], changes: tuple[Change, ...], ref_ids: dict[str, str]
) -> dict | None:
    fixed_refs = {addition.ref for addition in additions if addition.fixed}
    fixed_ids = {ref: ref_ids[ref] for ref in fixed_refs}
    for index, change in enumerate(changes):
        if change.op != "place":
            continue
        target = change.thing if change.thing in fixed_refs else None
        if target is None:
            binding = bind_name(state, change.thing)
            target = next((ref for ref, entity_id in fixed_ids.items() if binding.entity_id == entity_id), None)
        if target is not None:
            return {"step": 7, "code": "fixed_thing_moved", "fields": [f"changes.{index}"]}
    return None


def _target(state: RuntimeState, addition: Addition, ref_ids: dict[str, str], handles) -> str | None:
    if addition.role == "scenery":
        return None
    if addition.points_to == "goal":
        return "goal"
    if addition.points_to in handles:
        return handles[addition.points_to]
    if addition.points_to in ref_ids and addition.points_to != addition.ref:
        return ref_ids[addition.points_to]
    if addition.points_to is not None:
        binding = bind_name(state, addition.points_to)
        if binding.status == "bound" and binding.entity_id != ref_ids[addition.ref]:
            world = world_for(state.package, state.facts)
            if world.is_a(binding.entity_id, "thing") or world.is_a(binding.entity_id, "character"):
                return binding.entity_id
    return None


def _is_shut(
    state: RuntimeState,
    addition: Addition,
    ref_ids: dict[str, str],
    before_world,
) -> bool:
    world = world_for(state.package, state.facts)
    current_parent = world.parent(ref_ids[addition.ref])
    relation = world.relation(ref_ids[addition.ref])
    while current_parent in ref_ids.values():
        relation = world.relation(current_parent)
        current_parent = world.parent(current_parent)
    return current_parent is not None and world.stays_shut_away(current_parent, before_world, under=relation == "under")


def apply_additions(
    state: RuntimeState,
    additions: tuple[Addition, ...],
    changes: tuple[Change, ...] = (),
    *,
    handles=(),
    command: str = "",
    makes=(),
    about=(),
) -> AppliedAdditions:
    prepared, makes_keys, makes_refusal, made_names = _prepare_makes(state, additions, makes, about, command)
    if makes_refusal is not None:
        return makes_refusal
    if not prepared:
        return AppliedAdditions()
    basic = _validate_basic(state, prepared)
    if basic is not None and basic.refusals:
        return basic
    merged_records = basic.records if basic is not None else ()
    merged_ids = {record["ref"]: record["id"] for record in merged_records}
    effective_additions = tuple(addition for addition in prepared if addition.ref not in merged_ids)
    merged_refs = set(merged_ids)
    named = _validate_command_named_additions(state, effective_additions, command, makes_keys)
    if named is not None:
        return named
    parents = _validate_parent_bindings(state, effective_additions, merged_refs)
    if parents is not None:
        return parents
    opens, opens_refusal = _validate_opens(state, effective_additions)
    if opens_refusal is not None:
        return opens_refusal
    snapshot = state.snapshot()
    reachable_before, _ = reachable_places(state)
    before_world = world_for(state.package, state.facts.clone())
    result = world_for(state.package, state.facts).create_batch(_batch_items(state, effective_additions, merged_ids))
    if not result.ok:
        state.restore_snapshot(snapshot)
        code = "batch_cycle" if "cycle" in result.reason else "bad_parent"
        index = next(index for index, addition in enumerate(effective_additions) if addition.ref == result.ref)
        return _refusal(code, f"additions.{index}.parent")
    ref_ids = {**merged_ids, **result.ids}
    world = world_for(state.package, state.facts)
    for addition in effective_additions:
        entity_id = ref_ids[addition.ref]
        if addition.description:
            world.set_description(entity_id, addition.description)
    for addition in additions:
        target_id = opens.get(addition.ref)
        if target_id is None:
            continue
        if not world.set_opens(ref_ids[addition.ref], target_id).ok:
            state.restore_snapshot(snapshot)
            index = next(index for index, item in enumerate(effective_additions) if item.ref == addition.ref)
            return _refusal("bad_opens", f"additions.{index}.opens")
    fixed_refusal = _fixed_move_refusal(state, effective_additions, changes, ref_ids)
    if fixed_refusal is not None:
        state.restore_snapshot(snapshot)
        return AppliedAdditions(refusals=(fixed_refusal,))
    connection_refusal = _apply_connections(state, effective_additions, ref_ids, reachable_before)
    if connection_refusal is not None:
        state.restore_snapshot(snapshot)
        return connection_refusal
    records = list(merged_records)
    invention_serial = _next_invention_serial(state)
    for addition in effective_additions:
        entity_id = ref_ids[addition.ref]
        kept_target = _target(state, addition, ref_ids, handles)
        kept = addition.role == "scenery" or kept_target is not None
        role = addition.role if kept else "scenery"
        points_to = kept_target if kept else None
        state.facts.assert_fact(Fact(predicate="invention_role", subject=entity_id, value=role))
        state.facts.assert_fact(Fact(predicate="invention_scene", subject=entity_id, value=state.current_scene_id))
        state.facts.assert_fact(Fact(predicate="invention_serial", subject=entity_id, value=str(invention_serial)))
        invention_serial += 1
        if addition.person is not None:
            state.facts.assert_fact(Fact(predicate="invention_part", subject=entity_id, value=addition.person.part))
            state.facts.assert_fact(
                Fact(predicate="invention_motivation", subject=entity_id, value=addition.person.motivation)
            )
        if points_to is not None:
            state.facts.assert_fact(Fact(predicate="invention_points_to", subject=entity_id, value=points_to))
        record = {
            "ref": addition.ref,
            "id": entity_id,
            "kind": addition.kind,
            "role": role,
            "points_to": points_to,
            "downgraded": role != addition.role,
            "origin_turn": state.turn_index,
        }
        if addition.ref in opens:
            record["opens"] = opens[addition.ref]
        records.append(record)
    return AppliedAdditions(
        tuple(records),
        before_world=before_world,
        merged_into={record["ref"]: record["id"] for record in merged_records},
        made=made_names,
    )


def validate_placements(
    state: RuntimeState, additions: tuple[Addition, ...], applied: AppliedAdditions
) -> AppliedAdditions:
    if not additions or applied.before_world is None:
        return applied
    ref_ids = {record["ref"]: record["id"] for record in applied.records}
    for index, addition in enumerate(additions):
        if _is_shut(state, addition, ref_ids, applied.before_world):
            return _refusal("place_shut", f"additions.{index}.parent")
    return applied
