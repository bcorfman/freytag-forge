"""Story-agnostic web adapter for draft turns."""

from __future__ import annotations

from collections.abc import Callable

from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftLineResult, DraftTransportError
from storygame.runtime.paragraphing import split_long_narration
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import REJECTED_TURN_MESSAGE
from storygame.story_package.models import scene_entry_texts


def opening_payload(state: RuntimeState) -> dict[str, object]:
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    true_facts = {fact.predicate for fact in state.facts.asserted if fact.value is True or fact.value == "true"}
    segments = [{"kind": "narration", "text": text} for text in scene_entry_texts(scene, true_facts)]
    return {
        "scene_id": scene.scene_id,
        "phase": scene.freytag_phase,
        "text": "\n\n".join(item["text"] for item in segments),
        "segments": segments,
    }


def _complete_payload(state: RuntimeState) -> dict[str, object]:
    ending = state.package.pacing.ending
    payload: dict[str, object] = {"segments": [], "lines": [], "story_complete": True}
    if ending is not None:
        payload.update(
            {
                "segments": [{"kind": "narration", "text": ending.marker}],
                "lines": [ending.marker],
                "ending_marker": ending.marker,
            }
        )
    return payload


def _published(result: DraftLineResult) -> str:
    return "\n\n".join(record.text for record in result.records if record.stop != "warning" and record.text)


def _trace(result: DraftLineResult) -> list[dict[str, object]]:
    return [record.model_dump(mode="json") for record in result.records]


def turn_payload(state: RuntimeState, line: str, model: Callable, *, trace: bool = False) -> dict[str, object]:
    if state.story_complete:
        return _complete_payload(state)
    result = run_draft_line(state, line, model)
    if result.records and result.records[-1].stop == "infrastructure":
        raise DraftTransportError("model call failed")
    if state.pending_draft is not None:
        pending = state.pending_draft
        text = split_long_narration(_published(result))
        return {
            "segments": [{"kind": "narration", "text": text}] if text else [],
            "lines": [text] if text else [],
            "game_break": {"warning_id": pending["warning_id"], "reason": result.records[-1].text},
            "story_complete": state.story_complete,
        }
    if not result.published and result.records[-1].stop == "composed_rejected":
        raise ValueError(REJECTED_TURN_MESSAGE)
    text = split_long_narration(_published(result) or result.published)
    payload = {
        "segments": [{"kind": "narration", "text": text}],
        "lines": [text] if text else [],
        "story_complete": state.story_complete,
    }
    if trace:
        payload["draft_trace"] = _trace(result)
    if result.question:
        question = state.pending_reference_question
        payload["clarification"] = {
            "original_command": question.original_command,
            "noun": question.noun or "that",
            "options": [{"id": option_id, "name": name} for option_id, name in result.question],
            "round": 0,
        }
    return payload


def resolve_payload(state: RuntimeState, decision: str) -> dict[str, object]:
    result = resolve_draft_warning(state, decision)
    text = split_long_narration(result.published)
    return {
        "segments": [{"kind": "narration", "text": text}],
        "lines": [text],
        "story_complete": state.story_complete,
    }
