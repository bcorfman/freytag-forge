"""Pure pacing-cue selection and rendering for draft turns."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from storygame.runtime.draft_pacing import is_charged
from storygame.runtime.draft_record import PieceRecord


@dataclass(frozen=True)
class PhaseBounds:
    quiet: int
    stall: int
    first: int | None


PHASE_BOUNDS = {
    "exposition": PhaseBounds(4, 6, 4),
    "rising_action": PhaseBounds(3, 5, 3),
    "crisis": PhaseBounds(2, 4, 2),
    "climax": PhaseBounds(2, 4, 2),
    "resolution": PhaseBounds(4, 5, None),
}

_PRESSURE = "Make one person or the clock act now."
_PRESSURE_PERSON = "This time use {name}."
_PRESSURE_CLOCK = "This time use the clock."
_PRESSURE_WANTS = "What {name} wants: {wants}"
_PRESSURE_TEXT = "What presses now: {pressure}"
_GOAL = "Show the player one concrete thing here that bears on the goal."
_GOAL_THING = "That thing is {name}."
_CLOSING = (
    "If this action concerns {name}, settle it now: pay it off through {points_to}, "
    "or show plainly it holds nothing more."
)

CUE_LINES = (
    ("pressure", _PRESSURE),
    ("pressure_person", _PRESSURE_PERSON),
    ("pressure_clock", _PRESSURE_CLOCK),
    ("pressure_wants", _PRESSURE_WANTS),
    ("pressure_text", _PRESSURE_TEXT),
    ("goal", _GOAL),
    ("goal_thing", _GOAL_THING),
    ("closing", _CLOSING),
)


def _scene_records(records: Sequence[PieceRecord], scene: str) -> list[PieceRecord]:
    return [record for record in records if record.scene == scene and not record.line_restored]


def cue_sent(record: PieceRecord, kind: str) -> bool:
    """Whether a cue on a record counts as sent for pacing and continuity."""
    if record.line_restored:
        return False
    if record.stop is not None and not (
        record.stop == "piece_failure"
        or (record.stop == "warning" and record.warning is not None and record.warning.choice == "continue")
    ):
        return False
    return any(cue.kind == kind for cue in record.cues)


def _sent_cues(records: Sequence[PieceRecord], kind: str) -> list[tuple[int, PieceRecord, object]]:
    return [
        (index, record, cue)
        for index, record in enumerate(records)
        for cue in record.cues
        if cue.kind == kind and cue_sent(record, kind)
    ]


def _pressure_due(records: Sequence[PieceRecord], bound: PhaseBounds, turn_in_scene: int, beat_next: bool) -> bool:
    if beat_next:
        return False
    charged = [record for record in records if is_charged(record)]
    if any(record.tentpole_fired for record in charged[-2:]):
        return False
    pressure_sent = _sent_cues(records, "pressure")
    reset_indices = [
        index
        for index, record in enumerate(records)
        if (is_charged(record) and record.pressure_event)
        or record.npc_move
        or (record.discovery is not None and record.discovery.granted)
        or cue_sent(record, "pressure")
    ]
    start = reset_indices[-1] + 1 if reset_indices else 0
    timer = sum(is_charged(record) for record in records[start:])
    if any(record.pressure_event and is_charged(record) for record in records):
        return timer >= bound.quiet - 1
    if bound.first is None or turn_in_scene < bound.first:
        return False
    return not pressure_sent or timer >= bound.quiet - 1


def _pressure_subject(subjects: Sequence[str | None], sent: Sequence[tuple[int, PieceRecord, object]]) -> str | None:
    candidates = list(subjects) + [None]
    history = [cue.entity_id for _index, _record, cue in sent]
    if len(candidates) > 1 and history:
        last = history[-1]
        remaining = [candidate for candidate in candidates if candidate != last]
        if remaining:
            candidates = remaining
    never_sent = [candidate for candidate in candidates if candidate not in history]
    if never_sent:
        return never_sent[0]
    last_sent = {
        candidate: max(index for index, value in enumerate(history) if value == candidate) for candidate in candidates
    }
    return min(candidates, key=lambda candidate: last_sent[candidate])


def _goal_due(records: Sequence[PieceRecord], bound: PhaseBounds, stall_count: int) -> tuple[bool, tuple[str, ...]]:
    gap = bound.stall - 2
    next_due = gap
    sent_ids: list[str] = []
    for record in records:
        for cue in record.cues:
            if cue.kind != "goal" or not cue_sent(record, "goal"):
                continue
            if cue.entity_id is not None:
                sent_ids.append(cue.entity_id)
            next_due = record.stall_count + gap
        if record.progress:
            next_due = gap
    return stall_count >= next_due, tuple(sent_ids)


def choose_cue(
    records: Sequence[PieceRecord],
    *,
    scene: str,
    phase: str,
    turn_in_scene: int,
    stall_count: int,
    beat_now: bool = False,
    beat_next: bool = False,
    nudge_now: bool = False,
    subjects: Sequence[str | None] = (),
    goal_pick: Callable[[tuple[str, ...]], str | None] = lambda _exclude: None,
    closing: dict | None = None,
) -> dict | None:
    bound = PHASE_BOUNDS[phase]
    scoped = _scene_records(records, scene)
    if beat_now or nudge_now:
        return None
    pressure_due = _pressure_due(scoped, bound, turn_in_scene, beat_next)
    goal_due, used = _goal_due(scoped, bound, stall_count)
    pressure = {"kind": "pressure", "entity_id": _pressure_subject(subjects, _sent_cues(scoped, "pressure"))}
    goal_id = goal_pick(used) if goal_due else None
    goal = {"kind": "goal", "entity_id": goal_id} if goal_id is not None else None
    sent = [
        (index, cue.kind)
        for index, record in enumerate(scoped)
        for cue in record.cues
        if cue.kind in {"closing", "goal", "pressure"} and cue_sent(record, cue.kind)
    ]
    last_kind = max(sent, default=(-1, ""))[1]
    if closing is not None and (last_kind != "closing" or not (goal or pressure_due)):
        return {"kind": "closing", **closing}
    if goal is not None:
        return goal
    if pressure_due:
        return pressure
    return goal


def cue_lines(
    cue: dict,
    *,
    name: str | None = None,
    pressure: str | None = None,
    points_to: str | None = None,
    wants: str | None = None,
) -> list[str]:
    kind = cue["kind"]
    if kind == "pressure":
        lines = [_PRESSURE]
        lines.append((_PRESSURE_PERSON if cue.get("entity_id") is not None else _PRESSURE_CLOCK).format(name=name))
        if cue.get("entity_id") is not None and wants is not None:
            lines.append(_PRESSURE_WANTS.format(name=name, wants=wants))
        if cue.get("entity_id") is None and pressure is not None:
            lines.append(_PRESSURE_TEXT.format(pressure=pressure))
        return lines
    if kind == "goal":
        return [_GOAL, _GOAL_THING.format(name=name)]
    if kind == "closing":
        return [_CLOSING.format(name=name, points_to=points_to)]
    raise ValueError(f"unknown cue kind: {kind}")
