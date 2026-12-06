"""Derived, story-agnostic pacing counters for draft records."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from storygame.runtime.draft_record import PieceRecord


@dataclass(frozen=True)
class SceneBaseline:
    preplay_ids: frozenset[str]
    preplay_character_ids: frozenset[str]
    protagonist_id: str
    start_values: Mapping[tuple[str, str], object] = field(default_factory=dict)


def is_charged(record: PieceRecord) -> bool:
    return not record.line_restored and (
        record.stop is None
        or (record.stop == "warning" and record.warning is not None and record.warning.choice == "continue")
    )


def progress_kind(record: PieceRecord, earlier: Sequence[PieceRecord], baseline: SceneBaseline) -> str | None:
    if not is_charged(record):
        return None
    history = [item for item in earlier if item.scene == record.scene and is_charged(item)]
    discovery = record.discovery
    if discovery is not None and discovery.granted:
        return "reveal"
    seen_about = {entity for item in history for entity in item.about_ids}
    if any(entity in baseline.preplay_ids and entity not in seen_about for entity in record.about_ids):
        return "exploration"
    reached: dict[tuple[str, str], set[object]] = {key: {value} for key, value in baseline.start_values.items()}
    for item in history:
        for change in item.changes:
            field, previous, value = _change_values(change)
            if previous is not None:
                reached.setdefault((change.thing, field), set()).add(previous)
            reached.setdefault((change.thing, field), set()).add(value)
    for change in record.changes:
        field, previous, value = _change_values(change)
        key = (change.thing, field)
        values = reached.setdefault(key, set())
        if previous is not None:
            values.add(previous)
        eligible = (
            change.thing in baseline.preplay_ids
            and change.by in baseline.preplay_ids
            and not change.engine_added
            and (change.op != "place" or change.to in baseline.preplay_ids)
            and value not in values
        )
        values.add(value)
        if eligible:
            return "change"
    old_commitments = {
        (item.kind, item.by, item.to, frozenset(item.about)) for item in history for item in item.commitments
    }
    for commitment in record.commitments:
        signature = (commitment.kind, commitment.by, commitment.to, frozenset(commitment.about))
        about_old = any(entity in baseline.preplay_ids or entity == record.objective_id for entity in commitment.about)
        character_involved = (
            commitment.by in baseline.preplay_character_ids or commitment.to in baseline.preplay_character_ids
        )
        if (
            commitment.by in baseline.preplay_ids
            and character_involved
            and about_old
            and signature not in old_commitments
        ):
            return "commitment"
    if any(event.event == "paid_off" for event in record.thread_events):
        return "thread"
    if record.objective_changed:
        return "objective"
    return None


def npc_move_actor(record: PieceRecord, baseline: SceneBaseline) -> str | None:
    if not is_charged(record):
        return None
    actors = [change.by for change in record.changes] + [commitment.by for commitment in record.commitments]
    return next(
        (actor for actor in actors if actor in baseline.preplay_character_ids and actor != baseline.protagonist_id),
        None,
    )


def stall_count(records: Sequence[PieceRecord], scene: str) -> int:
    lines: dict[int, list[PieceRecord]] = {}
    for record in records:
        if record.scene == scene:
            lines.setdefault(record.line_index, []).append(record)
    count = 0
    for line in (lines[index] for index in sorted(lines)):
        if any(record.line_restored for record in line):
            continue
        charged = [record for record in line if is_charged(record)]
        if any(record.progress for record in charged):
            count = 0
            continue
        if any(
            (is_charged(record) and not _authored_recovery(record)) or record.stop == "piece_failure" for record in line
        ):
            count += 1
    return count


def pressure_seen(records: Sequence[PieceRecord], scene: str) -> bool:
    return any(record.scene == scene and is_charged(record) and record.pressure_event for record in records)


def quiet_count(records: Sequence[PieceRecord], scene: str) -> int:
    started = False
    quiet = 0
    for record in records:
        if record.scene != scene or not is_charged(record):
            continue
        if not started:
            if record.pressure_event:
                started = True
            continue
        if record.pressure_event or record.npc_move or (record.discovery is not None and record.discovery.granted):
            quiet = 0
        else:
            quiet += 1
    return quiet


def _change_values(change: object) -> tuple[str, object, object]:
    op = change.op
    if op == "place":
        previous = (change.previous, change.previous_under) if change.previous is not None else None
        return "place", previous, (change.to, change.under)
    field = change.axis if op == "state" else "damage"
    return field, change.previous, change.value


def _authored_recovery(record: PieceRecord) -> bool:
    return record.recovery is not None and record.recovery.cost_committed and record.recovery.cost_shown
