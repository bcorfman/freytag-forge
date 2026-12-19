"""Compact durable history for draft-turn pacing and cues."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from storygame.runtime.draft_record import PieceRecord

_VOLATILE_KEYS = {"raw_replies", "parsed_reply", "draft_prose"}
MAX_LOG_RECORDS = 400


def record_to_log(record: PieceRecord) -> dict[str, Any]:
    """Return the durable JSON form of a draft record."""
    value = record.model_dump(mode="json")
    for key in _VOLATILE_KEYS:
        value.pop(key, None)
    return value


def records_from_log(log: Iterable[Mapping[str, Any]]) -> tuple[PieceRecord, ...]:
    """Read compact saved entries as full typed records."""
    return tuple(PieceRecord.model_validate(entry) for entry in log)


def append_records(log: Iterable[Mapping[str, Any]], records: Iterable[PieceRecord]) -> tuple[dict[str, Any], ...]:
    """Append records to a log without mutating the existing tuple or entries."""
    entries = (*tuple(dict(entry) for entry in log), *(record_to_log(record) for record in records))
    return entries[-MAX_LOG_RECORDS:]


def replace_last_record(log: Iterable[Mapping[str, Any]], record: PieceRecord) -> tuple[dict[str, Any], ...]:
    """Replace the final saved record, preserving all earlier entries."""
    entries = tuple(dict(entry) for entry in log)
    if not entries:
        raise ValueError("cannot replace a record in an empty draft log")
    return (*entries[:-1], record_to_log(record))
