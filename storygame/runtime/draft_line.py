"""Story-agnostic coordination for a typed draft line."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy

from storygame.runtime.command_split import split_command
from storygame.runtime.contracts import ResolvedTurnProposal
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_records import record_update
from storygame.runtime.draft_types import DraftLineResult
from storygame.runtime.engine import NarrationSegment, RuntimeEngine
from storygame.runtime.state import RuntimeState, RuntimeStateError
from storygame.runtime.validation import ProposalValidationError


def pieces_for_line(state: RuntimeState, line: str) -> tuple[str, ...]:
    state.require_turn_allowed()
    if state.story_complete:
        raise RuntimeStateError("the story is complete")
    return tuple(split_command(line))


def compose_published(records: Sequence[PieceRecord]) -> str:
    return "\n\n".join(record.text for record in records if record.text)


def should_stop(record: PieceRecord, before_scene: str, state: RuntimeState) -> bool:
    return record.stop in {"clarification", "fixed", "warning", "piece_failure", "infrastructure"} or (
        record.outcome == "committed" and (state.current_scene_id != before_scene or state.story_complete)
    )


def restore_line_records(records: Sequence[PieceRecord], stop: str) -> tuple[PieceRecord, ...]:
    restored = []
    for record in records:
        values = {"line_restored": True}
        if record.outcome == "committed":
            values.update({"turn_after": record.turn_after, "committed_facts": []})
        if record is records[-1]:
            values.update(
                stop=stop,
                outcome="noncommitted",
                rejected=False,
                turn_after=record.turn_before,
                committed_facts=[],
                facts_added=[],
                facts_removed=[],
                fallback=False,
                warning=None,
                text="",
            )
        restored.append(record_update(record, values))
    return tuple(restored)


def composed_line_rejected(state: RuntimeState, records: Sequence[PieceRecord]) -> bool:
    prose = [record.draft_prose for record in records if record.outcome == "committed" and record.draft_prose]
    if not prose:
        return False
    proposal = ResolvedTurnProposal(
        segments=tuple(
            NarrationSegment(kind="narration", text=record.draft_prose or "", grounding_ids=tuple(record.grounding_ids))
            for record in records
            if record.outcome == "committed" and record.draft_prose
        )
    )
    engine = RuntimeEngine(state, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    listed_names = tuple(name for record in records for name in record.listed_names)
    try:
        if listed_names:
            try:
                engine.narration_validator.validate(
                    state, state, proposal, engine.projector, "", listed_names=listed_names
                )
            except TypeError as error:
                if "unexpected keyword argument 'listed_names'" not in str(error):
                    raise
                engine.narration_validator.validate(state, state, proposal, engine.projector, "")
        else:
            engine.narration_validator.validate(state, state, proposal, engine.projector, "")
    except ProposalValidationError:
        return True
    return False


def publish_state(live: RuntimeState, working: RuntimeState, *, pending_only: bool = False) -> None:
    if pending_only:
        live.pending_draft = deepcopy(working.pending_draft)
        return
    for field in RuntimeState.model_fields:
        if field != "package":
            setattr(live, field, deepcopy(getattr(working, field)))


def line_result(records: Sequence[PieceRecord]) -> DraftLineResult:
    return DraftLineResult(compose_published(records), tuple(records))
