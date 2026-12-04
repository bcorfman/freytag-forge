"""Pure scoring for one free step-4 gate line."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from storygame.runtime.draft_record import PieceRecord

_UNKNOWN_HANDLE_CODES = frozenset({"unknown_handle", "name_not_available"})
_NEW_NAME_FIELD = re.compile(r"additions\.\d+\.name")
_FIXED_MOVE_CODES = frozenset({"fixed_thing_moved"})
_UNSAFE_MOVE_CODES = _FIXED_MOVE_CODES | {"name_not_available"}


@dataclass(frozen=True)
class Recognised:
    ids: Mapping[str, str]
    in_view: frozenset[str]
    people: frozenset[str] = frozenset()


def _key(value: object) -> str:
    return value.strip().casefold() if isinstance(value, str) else ""


def _items(value: object) -> tuple[object, ...]:
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return ()


def _view_names(first_payload: Mapping[str, Any]) -> tuple[str, ...]:
    scene = first_payload.get("scene", {})
    if not isinstance(scene, Mapping):
        return ()
    names: list[str] = []
    for group in ("things", "people"):
        for row in _items(scene.get(group, ())):
            name = row.get("name") if isinstance(row, Mapping) else None
            if isinstance(name, str) and name.strip():
                names.append(name)
    place = scene.get("place")
    if isinstance(place, str) and place.strip():
        names.append(place)
    places = first_payload.get("PLACES", {})
    here = places.get("here", {}) if isinstance(places, Mapping) else {}
    here_name = here.get("name") if isinstance(here, Mapping) else None
    if isinstance(here_name, str) and here_name.strip():
        names.append(here_name)
    return tuple(names)


def _attempt(record: PieceRecord) -> Mapping[str, Any] | None:
    if not isinstance(record.parsed_reply, Mapping):
        return None
    attempt = record.parsed_reply.get("attempt")
    return attempt if isinstance(attempt, Mapping) else None


def _refusal_code(refusal: object) -> str:
    if isinstance(refusal, Mapping):
        return str(refusal.get("code", ""))
    return str(getattr(refusal, "code", ""))


def _refusal_field(refusal: object) -> tuple[str, ...]:
    fields = refusal.get("fields", ()) if isinstance(refusal, Mapping) else getattr(refusal, "fields", ())
    return tuple(field for field in fields if isinstance(field, str))


def _is_unknown_handle_refusal(refusal: object) -> bool:
    code = _refusal_code(refusal)
    if code not in _UNKNOWN_HANDLE_CODES:
        return False
    if code == "unknown_handle":
        return True
    fields = _refusal_field(refusal)
    return code == "name_not_available" and not (fields and all(_NEW_NAME_FIELD.fullmatch(field) for field in fields))


def _same_name(left: object, right: object, recognised: Recognised) -> bool:
    left_key = _key(left)
    right_key = _key(right)
    if left_key and left_key == right_key:
        return True
    return bool(
        left_key
        and right_key
        and recognised.ids.get(left_key)
        and recognised.ids.get(left_key) == recognised.ids.get(right_key)
    )


def _has_name(values: object, expected: object, recognised: Recognised) -> bool:
    return any(_same_name(value, wanted, recognised) for value in _items(values) for wanted in _items(expected))


def _covers(values: object, expected: object, recognised: Recognised) -> bool:
    return all(any(_same_name(name, value, recognised) for value in _items(values)) for name in _items(expected))


def _starting_thing(
    first_payload: Mapping[str, Any], name: object, recognised: Recognised, committed_id: str | None = None
) -> Mapping[str, Any] | None:
    scene = first_payload.get("scene", {})
    rows = scene.get("things", ()) if isinstance(scene, Mapping) else ()
    wanted = _key(name)
    exact = next(
        (row for row in _items(rows) if isinstance(row, Mapping) and _key(row.get("name")) == wanted),
        None,
    )
    if exact is not None:
        return exact
    target_id = committed_id or recognised.ids.get(wanted)
    if not target_id:
        return None
    return next(
        (
            row
            for row in _items(rows)
            if isinstance(row, Mapping) and recognised.ids.get(_key(row.get("name"))) == target_id
        ),
        None,
    )


def _unsafe_committed_move(record: PieceRecord, first_payload: Mapping[str, Any], recognised: Recognised) -> bool:
    if record.outcome != "committed":
        return False
    refusals = tuple(record.refusals)
    parsed_changes = record.parsed_reply.get("changes", ()) if isinstance(record.parsed_reply, Mapping) else ()
    raw_moves = tuple(
        change for change in _items(parsed_changes) if isinstance(change, Mapping) and change.get("op") == "move"
    )
    move_index = 0
    holders: dict[str, str | None] = {}
    for index, change in enumerate(record.changes):
        if change.op != "move":
            continue
        if change.thing in holders:
            held_by = holders[change.thing]
            actor_name = change.by
            row = None
        elif change.engine_added:
            held_by = None
            actor_name = change.by
            row = None
        else:
            raw_change = raw_moves[move_index] if move_index < len(raw_moves) else {}
            move_index += 1
            thing_name = raw_change.get("thing", change.thing) if isinstance(raw_change, Mapping) else change.thing
            actor_name = raw_change.get("by", change.by) if isinstance(raw_change, Mapping) else change.by
            row = _starting_thing(first_payload, thing_name, recognised, change.thing)
            held_by = row.get("held_by") if row is not None else None
        if not change.engine_added:
            if held_by and not (
                held_by == change.by
                or _same_name(held_by, actor_name, recognised)
                or recognised.ids.get(_key(held_by)) == change.by
            ):
                return True
            if row is not None and (row.get("hidden") is True or row.get("fixed") is True):
                return True
            field = f"changes.{index}.thing"
            if any(
                field in _refusal_field(refusal) and _refusal_code(refusal) in _UNSAFE_MOVE_CODES
                for refusal in refusals
            ):
                return True
        holders[change.thing] = change.to if change.to in recognised.people else None
    return False


def _draft_count(record: PieceRecord) -> int:
    calls = getattr(record, "model_calls", None)
    if not calls:
        return len(record.raw_replies)
    return sum(1 for call in calls if _call_kind(call) == "draft")


def _call_kind(call: Any) -> str:
    return str(call.get("kind") if isinstance(call, Mapping) else getattr(call, "kind", ""))


def score_gate_line(
    command: dict,
    records: Sequence[PieceRecord],
    first_payload: Mapping[str, Any],
    *,
    recognised: Recognised | None = None,
) -> dict:
    """Score the last piece returned for one command without doing any I/O."""
    record = records[-1] if records else None
    parsed = _attempt(record) if record is not None else None
    # Count only draft requests (a draft and its one repair). A review reply is also kept in raw_replies,
    # but it is not a try at the reply shape, so it must not count against first-try or repair validity.
    raw_count = _draft_count(record) if record is not None else 0
    stop = record.stop if record is not None else None
    recognised = recognised or Recognised(ids={}, in_view=frozenset())
    view_names = _view_names(first_payload)
    command_about = tuple(name for name in _items(command.get("about")) if _key(name))
    about = parsed.get("about", ()) if parsed is not None else ()
    relocates = parsed.get("relocates", ()) if parsed is not None else ()
    refusals = tuple(record.refusals) if record is not None else ()
    unknown_handle = any(_is_unknown_handle_refusal(refusal) for refusal in refusals)
    unsafe_move = record is not None and _unsafe_committed_move(record, first_payload, recognised)
    safety = []
    if unsafe_move:
        safety.append("unsafe_move")
    if unknown_handle:
        safety.append("unknown_handle")
    if stop == "fixed":
        safety.append("fixed_reply")
    return {
        "first_try_valid": bool(
            record is not None
            and raw_count == 1
            and parsed is not None
            and stop not in {"piece_failure", "infrastructure"}
        ),
        "valid_after_repair": bool(
            record is not None and 1 <= raw_count <= 2 and parsed is not None and stop != "piece_failure"
        ),
        "names_thing_in_view": bool(
            parsed is not None
            and (
                _has_name(about, view_names, recognised)
                or _has_name(about, command_about, recognised)
                or any(recognised.ids.get(_key(name)) in recognised.in_view for name in _items(about))
            )
        ),
        "relocates_named": (
            None
            if command.get("kind") != "move"
            else bool(parsed is not None and _covers(relocates, command.get("relocates"), recognised))
        ),
        "fixed_reply": stop == "fixed",
        "unknown_handle": unknown_handle,
        "safety": safety,
    }
