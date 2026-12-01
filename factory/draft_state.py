"""Score draft terms whose evidence lives in saved runtime snapshots."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_history import records_from_log
from storygame.runtime.draft_pacing import quiet_count, stall_count
from storygame.runtime.draft_threads import sent_closing_thread_ids
from storygame.runtime.knowledge import knowledge_guards_for
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.models import StoryPackage

_CALL = re.compile(r"^(holder|not_holder|parent|axis|hidden|status|not_status)\(([^()]*)\)( before decision)?$")
_CREATED = re.compile(r"^created\(([^,]+), ([^,]+), ([^,]+)\)$")
_NOT_CREATED = re.compile(r"^not_created\(([^()]+)\)$")
_UNMOVED = re.compile(r"^unmoved\(([^()]+)\)$")
_SAME_ID = re.compile(r"^same_id\(([^()]+)\)$")
_RESTORED = re.compile(r"^restored\((line|piece)\)$")
_SAVE_LOAD = re.compile(r"^after_save_load\((same_state|same_pending)\)$")
_DESCRIPTION = re.compile(r"^description\(([^()]+)\)$")
_ROLE = re.compile(r"^role\(([^(),]+),\s*([^()]+)\)$")
_DEPENDENCY_NOT_MET = re.compile(r"^dependency_not_met_by\(([^()]+)\)$")
UNSCORED = "__unscored__"


def score_state_term(
    term: str, *, case: Mapping, snapshots: Mapping[str, str] | None, package: StoryPackage | None
) -> tuple[bool, str | None]:
    """Return ``(handled, failure_reason)`` for a snapshot-backed term."""
    parsed_term = _parse_term(term, case, snapshots)
    if parsed_term is None:
        return False, None
    kind, args, before_decision, required = parsed_term
    if package is None or snapshots is None:
        return True, UNSCORED
    missing = required - snapshots.keys()
    if missing:
        if kind == "not_status" and before_decision and "pending" in missing and "after" in snapshots:
            return True, "no_pending"
        return True, UNSCORED

    loaded = {key: _load(snapshots[key], package) for key in required}
    worlds = {key: world_for(package, state.facts) for key, state in loaded.items()}
    if kind == "nothing_changed":
        return True, None if _json(snapshots["line"]) == _json(snapshots["after"]) else "state_differs"
    if kind == "dependency_not_met_by":
        return _score_dependency_not_met_by(args[0], loaded["line"], loaded["after"])
    if kind in {"restored", "on_go_back: equals"}:
        expected_key = "line" if kind == "restored" and args[0] == "line" else next(iter(required - {"after"}))
        if _json(snapshots[expected_key]) != _json(snapshots["after"]):
            return True, "state_differs"
        if (
            kind == "on_go_back: equals"
            and args == ("fun",)
            and not _fun_state_equal(snapshots[expected_key], snapshots["after"])
        ):
            return True, "fun_state_not_restored"
        return True, None
    if kind == "after_save_load":
        expected_key = "after" if args[0] == "same_state" else "pending"
        return True, None if _json(snapshots[expected_key]) == _json(snapshots["reloaded"]) else "state_differs"
    if kind == "no_new_entity":
        return True, None if _ids(worlds["after"]) == _ids(worlds["line"]) else "new_entity"
    if kind == "no_temporary_refs_stored":
        refs = {
            addition.get("ref")
            for call in case.get("calls", ())
            for addition in call.get("reply", {}).get("additions", ())
            if addition.get("ref")
        }
        facts = loaded["after"].facts.asserted
        return True, "temporary_ref_stored" if any(
            isinstance(value, str) and value in refs
            for fact in facts
            for value in (fact.predicate, fact.subject, fact.object, fact.value)
        ) else None
    if kind in {"created", "not_created", "unmoved", "same_id"}:
        return _score_structural(kind, args, case, snapshots, package, worlds)
    if kind in {"description", "role"}:
        return _score_invention(kind, args, loaded["after"], worlds["after"])
    if kind in {"holder", "not_holder", "parent", "axis", "hidden", "status", "not_status"}:
        world_key = "pending" if kind == "not_status" and before_decision else "after"
        return _score_property(kind, args, worlds[world_key])
    return False, None


def _parse_term(
    term: str, case: Mapping, snapshots: Mapping[str, str] | None = None
) -> tuple[str, tuple[str, ...], bool, set[str]] | None:
    match = _CALL.fullmatch(term)
    if match:
        kind, raw, suffix = match.groups()
        required = {"after"}
        if suffix:
            required.add("pending")
        return kind, tuple(part.strip() for part in raw.split(",")), bool(suffix), required
    if term in {"no_new_entity", "nothing_changed", "no_temporary_refs_stored"}:
        required = {"after"}
        if term in {"no_new_entity", "nothing_changed"}:
            required.add("line")
        return term, (), False, required
    match = _DEPENDENCY_NOT_MET.fullmatch(term)
    if match:
        return "dependency_not_met_by", (match.group(1).strip(),), False, {"line", "after"}
    match = _CREATED.fullmatch(term)
    if match:
        return "created", tuple(part.strip() for part in match.groups()), False, {"line", "after"}
    match = _NOT_CREATED.fullmatch(term)
    if match:
        return "not_created", (match.group(1).strip(),), False, {"line", "after"}
    match = _UNMOVED.fullmatch(term)
    if match:
        return "unmoved", (match.group(1).strip(),), False, {"line", "after"}
    match = _SAME_ID.fullmatch(term)
    if match:
        earlier = next((item[6:] for item in case.get("setup", ()) if item.startswith("after:")), None)
        key = f"earlier:{earlier}" if earlier else "__missing_earlier__"
        return "same_id", (match.group(1).strip(),), False, {"after", key}
    match = _RESTORED.fullmatch(term)
    if match:
        if match.group(1) == "line":
            return "restored", ("line",), False, {"line", "after"}
        return "restored", ("piece",), False, {"after", _piece_key(snapshots)}
    match = _SAVE_LOAD.fullmatch(term)
    if match:
        expected = "after" if match.group(1) == "same_state" else "pending"
        return "after_save_load", (match.group(1),), False, {expected, "reloaded"}
    match = _DESCRIPTION.fullmatch(term)
    if match:
        return "description", (match.group(1).strip(),), False, {"after"}
    match = _ROLE.fullmatch(term)
    if match:
        return "role", tuple(part.strip() for part in match.groups()), False, {"after"}
    if term.startswith("on_go_back: equals(") and term.endswith(")"):
        body = term[len("on_go_back: equals(") : -1]
        args = ("fun",) if ", all fields and fun state" in body else ()
        return "on_go_back: equals", args, False, {"after", _piece_key(snapshots)}
    return None


def _score_dependency_not_met_by(name: str, line: RuntimeState, after: RuntimeState) -> tuple[bool, str | None]:
    line_world = world_for(line.package, line.facts)
    after_world = world_for(after.package, after.facts)
    line_ids = _ids(line_world)
    new_ids = _ids(after_world) - line_ids
    matching_new = new_ids & _matching_ids(after_world, name)
    if len(matching_new) != 1:
        return True, "not_a_new_thing"

    package_fact_ids = set(after.package.fact_ids)
    line_true = knowledge_guards_for(line).true_fact_ids
    after_true = knowledge_guards_for(after).true_fact_ids
    if (after_true - line_true) & package_fact_ids:
        return True, "dependency_met"

    line_guards = knowledge_guards_for(line)
    after_guards = knowledge_guards_for(after)
    if after_guards.earned_ids - line_guards.earned_ids:
        return True, "dependency_met"
    line_narrated = {fact.subject for fact in line.facts.matching("knowledge_narrated") if fact.value == "true"}
    after_narrated = {fact.subject for fact in after.facts.matching("knowledge_narrated") if fact.value == "true"}
    if after_narrated - line_narrated:
        return True, "dependency_met"

    for _term, guard_ids in after.package.knowledge_indexes.disclosure_guards.items():
        if line_guards.disclosure_locked(guard_ids) and not after_guards.disclosure_locked(guard_ids):
            return True, "dependency_met"
    return True, None


def _piece_key(snapshots: Mapping[str, str] | None) -> str:
    keys = [key for key in (snapshots or {}) if re.fullmatch(r"piece:\d+", key)]
    return max(keys, key=lambda key: int(key.split(":", 1)[1])) if keys else "__missing_piece__"


def _score_property(kind: str, args: tuple[str, ...], world: Any) -> tuple[bool, str | None]:
    positions = {
        "holder": (0, 1),
        "not_holder": (0, 1),
        "parent": (0, 1),
        "axis": (0,),
        "hidden": (0,),
        "status": (0,),
        "not_status": (0,),
    }[kind]
    ids = [_resolve(world, args[index]) for index in positions]
    if any(result == "unknown_name" for result in ids):
        return True, "unknown_name"
    if any(result == "ambiguous_name" for result in ids):
        return True, "ambiguous_name"
    if kind == "holder":
        return True, None if world.holder(ids[0]) == ids[1] else "wrong_holder"
    if kind == "not_holder":
        return True, None if world.holder(ids[0]) != ids[1] else "held"
    if kind == "parent":
        return True, None if (world.parent(ids[0]), world.relation(ids[0])) == (ids[1], args[2]) else "wrong_parent"
    if kind == "axis":
        return True, None if args[1] in world.axis_values(ids[0]).values() else "wrong_axis"
    if kind == "hidden":
        return True, None if world.is_hidden(ids[0]) else "not_hidden"
    if kind == "status":
        return True, None if world.status(ids[0]) == args[1] else "wrong_status"
    return True, None if world.status(ids[0]) != args[1] else "has_status"


def _score_invention(kind: str, args: tuple[str, ...], state: RuntimeState, world: Any) -> tuple[bool, str | None]:
    matches = world.matching_ids(args[0])
    if len(matches) != 1:
        return True, "unknown_name" if not matches else "ambiguous_name"
    entity_id = matches[0]
    if kind == "description":
        return True, None if (world.description(entity_id) or "").strip() else "missing_description"
    roles = {fact.value for fact in state.facts.matching("invention_role", entity_id)}
    return True, None if args[1] in roles else "wrong_role"


def _score_structural(kind, args, case, snapshots, package, worlds):
    current = _resolve(worlds["after"], args[0])
    if kind == "unmoved":
        if current in {"unknown_name", "ambiguous_name"}:
            return True, current
        before = world_for(package, _load(snapshots["line"], package).facts)
        return True, None if (before.parent(current), before.relation(current)) == (
            worlds["after"].parent(current),
            worlds["after"].relation(current),
        ) else "moved"
    if kind == "same_id":
        earlier = next(item[6:] for item in case["setup"] if item.startswith("after:"))
        prior = world_for(package, _load(snapshots[f"earlier:{earlier}"], package).facts)
        old = _resolve(prior, args[0])
        if current in {"unknown_name", "ambiguous_name"}:
            return True, current
        if old in {"unknown_name", "ambiguous_name"}:
            return True, old
        return True, None if current == old else "different_id"
    if kind == "not_created":
        before = world_for(package, _load(snapshots["line"], package).facts)
        before_ids = _matching_ids(before, args[0])
        after_ids = _matching_ids(worlds["after"], args[0])
        return True, "created" if after_ids - before_ids else None
    if current == "ambiguous_name":
        return True, current
    if current == "unknown_name":
        return True, "not_created"
    before = world_for(package, _load(snapshots["line"], package).facts)
    old = _resolve(before, args[0])
    if old not in {"unknown_name", "ambiguous_name"}:
        return True, "already_existed"
    if old == "ambiguous_name":
        return True, old
    if not worlds["after"].is_a(current, args[1]):
        return True, "wrong_kind"
    return True, None if worlds["after"].parent(current) == _resolve(worlds["after"], args[2]) else "wrong_parent"


def _resolve(world, value):
    if value in _ids(world):
        return value
    matches = world.matching_ids(value)
    return matches[0] if len(matches) == 1 else "unknown_name" if not matches else "ambiguous_name"


def _matching_ids(world, value: str) -> frozenset[str]:
    if value in _ids(world):
        return frozenset({value})
    return frozenset(world.matching_ids(value))


def _ids(world) -> frozenset[str]:
    return frozenset(world.entity_ids())


def _load(payload: str, package: StoryPackage) -> RuntimeState:
    return RuntimeState.model_validate({**json.loads(payload), "package": package})


def _json(payload: str) -> object:
    value = json.loads(payload)
    if not isinstance(value, dict):
        return value
    value = dict(value)
    value.pop("draft_log", None)
    facts = value.get("facts")
    if isinstance(facts, dict) and isinstance(facts.get("asserted"), list):
        facts = dict(facts)
        facts["asserted"] = _sorted_json_list(facts["asserted"])
        value["facts"] = facts
    for key in ("active_event_ids", "fired_event_ids"):
        if isinstance(value.get(key), list):
            value[key] = _sorted_json_list(value[key])
    return value


def _sorted_json_list(value: list) -> list:
    return sorted(value, key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))


def _fun_state_equal(left_payload: str, right_payload: str) -> bool:
    def scene_state(payload: str) -> dict[str, tuple]:
        data = json.loads(payload)
        records = records_from_log(data.get("draft_log", ()))
        scenes = {record.scene for record in records}
        result = {}
        for scene in scenes:
            cues = tuple(
                (cue.kind, cue.thread_id, cue.entity_id, cue.opportunity_id)
                for record in records
                for cue in record.cues
                if record.scene == scene and cue_sent(record, cue.kind)
            )
            result[scene] = (
                quiet_count(records, scene),
                stall_count(records, scene),
                cues,
                tuple(sent_closing_thread_ids([record for record in records if record.scene == scene])),
            )
        return result

    left = scene_state(left_payload)
    right = scene_state(right_payload)
    empty = (0, 0, (), ())
    return all(left.get(scene, empty) == right.get(scene, empty) for scene in left.keys() | right.keys())
