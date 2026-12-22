"""Authored pressure moments appended after accepted draft turns."""

from __future__ import annotations

from collections.abc import Sequence

from storygame.runtime.draft_record import PieceRecord


def _pressure_cue(record: PieceRecord):
    return next((cue for cue in record.cues if cue.kind == "pressure"), None)


def _named_cue_count(records: Sequence[PieceRecord], entity_id: str) -> int:
    return sum(
        record.pressure_moment_sent
        and any(cue.kind == "pressure" and cue.entity_id == entity_id for cue in record.cues)
        for record in records
    )


def _clock_line_count(records: Sequence[PieceRecord]) -> int:
    return sum(record.pressure_moment_sent and record.pressure_moment_source == "clock" for record in records)


def _moment_choice(state, record: PieceRecord, earlier: Sequence[PieceRecord]) -> tuple[str, str] | None:
    if record.transition_cause != "none" or record.story_complete:
        return None
    cue = _pressure_cue(record)
    if cue is None or record.discovery is not None and record.discovery.granted:
        return None
    if (
        record.pressure_event
        or record.tentpole_fired
        or any(fact.get("predicate") == "handoff_nudge_turn" for fact in record.facts_added)
    ):
        return None
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == record.scene)
    moments = scene.pressure_moments
    entity_id = cue.entity_id
    entity_lines = moments.get(entity_id, ()) if entity_id is not None else ()
    entity_index = _named_cue_count(earlier, entity_id) if entity_id is not None else 0
    if entity_index < len(entity_lines):
        return entity_lines[entity_index], entity_id
    clock_lines = moments.get("clock", ())
    clock_index = _clock_line_count(earlier)
    return (clock_lines[clock_index], "clock") if clock_index < len(clock_lines) else None


def pressure_moment_for(state, record: PieceRecord, earlier: Sequence[PieceRecord]) -> str | None:
    """Choose the next authored line, subject first and clock second."""

    choice = _moment_choice(state, record, earlier)
    return None if choice is None else choice[0]


def with_pressure_moment(state, record: PieceRecord, earlier: Sequence[PieceRecord]) -> PieceRecord:
    """Append a selected pressure line and mark the cue as sent."""

    choice = _moment_choice(state, record, earlier)
    if choice is None:
        return record
    line, source = choice
    text = f"{record.text.rstrip()}\n\n{line}" if record.text else line
    return PieceRecord.model_validate(
        {
            **record.model_dump(mode="python"),
            "text": text,
            "pressure_moment_sent": True,
            "pressure_moment_source": source,
        }
    )
