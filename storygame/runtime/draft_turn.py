"""Atomic, prose-only draft turn transactions."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from types import SimpleNamespace

from storygame.runtime.command_split import split_command
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_pacing import SceneBaseline, npc_move_actor, progress_kind, quiet_count, stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_reply import DraftReply, ReplyRefused, parse_draft_reply
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.engine_text import clarification_text, fixed_article_name, protagonist_name
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState, RuntimeStateError, TurnDelivery
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import display_name, world_for, world_schema_for


class DraftTransportError(Exception):
    """The model call failed due to transport, quota, or timeout."""


@dataclass(frozen=True)
class DraftRequest:
    kind: str
    piece: int
    payload: Mapping


@dataclass(frozen=True)
class DraftLineResult:
    published: str
    records: tuple[PieceRecord, ...]


def _facts(state: RuntimeState) -> set[Fact]:
    return set(state.facts.asserted)


def _refusal(step: int, code: str, fields: list[str]) -> dict[str, object]:
    return {"step": step, "code": code, "fields": fields}


def _base_record(
    state: RuntimeState, *, line_index: int, command: str, turn_before: int, earlier: Sequence[PieceRecord]
) -> dict:
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    schema = world_schema_for(state.package)
    character_ids = frozenset(entity.id for entity in schema.entities.values() if entity.kind == "character")
    bootstrap = RuntimeState.bootstrap(state.package)
    baseline_world = world_for(bootstrap.package, bootstrap.facts)
    start_values = {}
    for entity_id in schema.entities:
        start_values[(entity_id, "place")] = (
            baseline_world.parent(entity_id),
            baseline_world.relation(entity_id) == "under",
        )
        for axis, value in baseline_world.axis_values(entity_id).items():
            start_values[(entity_id, axis)] = value
        status = baseline_world.status(entity_id)
        if status is not None:
            start_values[(entity_id, "status")] = status
    baseline = SceneBaseline(
        frozenset(schema.entities), character_ids, state.package.world.protagonist_id, start_values=start_values
    )
    return {
        "line_index": line_index,
        "piece_index": 1,
        "command": command,
        "scene": state.current_scene_id,
        "freytag_phase": scene.freytag_phase,
        "objective_id": state.current_scene_id,
        "turn_before": turn_before,
        "turn_after": turn_before,
        "outcome": "noncommitted",
        "line_restored": True,
        "quiet_count": quiet_count(earlier, state.current_scene_id),
        "stall_count": stall_count(earlier, state.current_scene_id),
        "_baseline": baseline,
    }


def _model_call(usable: bool) -> dict[str, object]:
    return {"kind": "draft", "usable": usable, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}


def _finish_refusal(
    base: dict,
    *,
    stop: str,
    refusals=(),
    raw_replies=(),
    parsed=None,
    prose=None,
    usable=False,
    line_restored=False,
) -> PieceRecord:
    base = {key: value for key, value in base.items() if not key.startswith("_")}
    base.update(
        stop=stop,
        rejected=stop == "piece_failure",
        line_restored=line_restored,
        outcome="rejected" if stop == "piece_failure" else "noncommitted",
        refusals=list(refusals),
        raw_replies=list(raw_replies),
        parsed_reply=parsed,
        draft_prose=prose,
        model_calls=[_model_call(usable)],
    )
    return PieceRecord(**base)


def _json_reply(reply: DraftReply, raw: str) -> dict:
    value = json.loads(raw)
    assert isinstance(value, dict)
    return value


def run_draft_line(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
) -> DraftLineResult:
    state.require_turn_allowed()
    if state.story_complete:
        raise RuntimeStateError("the story is complete")
    pieces = split_command(line)
    if len(pieces) >= 2:
        raise NotImplementedError("compound draft lines are not implemented")
    piece = pieces[0]
    starting = deepcopy(state)
    before = starting.snapshot()
    turn_before = starting.turn_index
    base = _base_record(starting, line_index=line_index, command=piece, turn_before=turn_before, earlier=earlier)
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    starting.last_turn_delivery = TurnDelivery()
    starting.turn_index += 1
    engine._activate_pacing(realize_complications=True, defer_guarded_events=True)
    starting.last_turn_delivery = starting.last_turn_delivery.model_copy(
        update={"cue_fact_id": starting.staged_cue_fact_id, "handoff_staged": bool(starting.staged_handoff_fact_ids)}
    )
    engine.last_projection = engine.projector.project(starting, "player", "")
    request = DraftRequest("draft", 1, {"command": piece})
    try:
        raw = model(request)
    except DraftTransportError:
        return DraftLineResult(
            "", (_finish_refusal(base, stop="infrastructure", raw_replies=(), usable=False, line_restored=True),)
        )
    try:
        reply = parse_draft_reply(raw)
    except ReplyRefused as error:
        if error.code == "unknown_handle" and error.field == "discovery":
            record = _finish_refusal(
                base,
                stop="piece_failure",
                refusals=[_refusal(8, "discovery_not_built", ["discovery"])],
                raw_replies=[raw],
                usable=True,
            )
            return DraftLineResult("", (record,))
        record = _finish_refusal(
            base,
            stop="piece_failure",
            refusals=[_refusal(4, error.code, [error.field] if error.field else [])],
            raw_replies=[raw],
        )
        return DraftLineResult("", (record,))
    parsed = _json_reply(reply, raw)
    refusals = []
    if reply.clarify:
        options = []
        unavailable = []
        for index, name in enumerate(reply.clarify):
            binding = bind_name(starting, name)
            if binding.status != "bound":
                unavailable.append(f"clarify.{index}")
                continue
            world = world_for(starting.package, starting.facts)
            options.append(
                (binding.entity_id, display_name(starting.package, starting.facts, world, binding.entity_id))
            )
        if unavailable:
            return DraftLineResult(
                "",
                (
                    _finish_refusal(
                        base,
                        stop="piece_failure",
                        refusals=[_refusal(5, "name_not_available", unavailable)],
                        raw_replies=[raw],
                        parsed=parsed,
                        prose=reply.prose,
                        usable=True,
                    ),
                ),
            )
        if len({entity_id for entity_id, _name in options}) != len(options) or len(
            {name.casefold() for _entity_id, name in options}
        ) != len(options):
            return DraftLineResult(
                "",
                (
                    _finish_refusal(
                        base,
                        stop="piece_failure",
                        refusals=[_refusal(5, "clarify_invalid", ["clarify"])],
                        raw_replies=[raw],
                        parsed=parsed,
                        prose=reply.prose,
                        usable=True,
                    ),
                ),
            )
        question = clarification_text(SimpleNamespace(options=tuple(options)))
        record_values = {key: value for key, value in base.items() if not key.startswith("_")}
        record_values.update(
            stop="clarification",
            outcome="noncommitted",
            rejected=False,
            line_restored=False,
            text=question,
            raw_replies=[raw],
            parsed_reply=parsed,
            draft_prose=reply.prose,
            model_calls=[_model_call(True)],
            changes=[],
        )
        return DraftLineResult(question, (PieceRecord(**record_values),))
    if reply.additions:
        refusals.append(_refusal(7, "additions_not_built", ["additions"]))
    if reply.commitments:
        refusals.append(_refusal(7, "commitments_not_built", ["commitments"]))
    if refusals:
        return DraftLineResult(
            "",
            (
                _finish_refusal(
                    base,
                    stop="piece_failure",
                    refusals=refusals,
                    raw_replies=[raw],
                    parsed=parsed,
                    prose=reply.prose,
                    usable=True,
                ),
            ),
        )
    change_result = apply_changes(
        starting,
        reply.changes,
        attempt_about=reply.attempt.about,
        attempt_relocates=reply.attempt.relocates,
    )
    if change_result.clarification_options:
        question = clarification_text(SimpleNamespace(options=change_result.clarification_options))
        record_values = {key: value for key, value in base.items() if not key.startswith("_")}
        record_values.update(
            stop="clarification",
            outcome="noncommitted",
            rejected=False,
            line_restored=False,
            text=question,
            raw_replies=[raw],
            parsed_reply=parsed,
            draft_prose=reply.prose,
            model_calls=[_model_call(True)],
            changes=[],
        )
        return DraftLineResult(question, (PieceRecord(**record_values),))
    if change_result.refusals:
        return DraftLineResult(
            "",
            (
                _finish_refusal(
                    base,
                    stop="piece_failure",
                    refusals=change_result.refusals,
                    raw_replies=[raw],
                    parsed=parsed,
                    prose=reply.prose,
                    usable=True,
                ),
            ),
        )
    try:
        segments = [NarrationSegment(kind="narration", text=reply.prose)]
        if starting.last_turn_delivery.complication_verbatim and starting.last_turn_delivery.complication_text:
            segments.append(NarrationSegment(kind="narration", text=starting.last_turn_delivery.complication_text))
        proposal = ResolvedTurnProposal(segments=tuple(segments))
        engine.validator.validate_effects(starting, proposal)
        candidate = deepcopy(starting)
        candidate.apply_proposal(proposal, apply_world=False)
        engine.narration_validator.validate(starting, candidate, proposal, engine.projector, "")
    except ProposalValidationError as error:
        record = _finish_refusal(
            base,
            stop="piece_failure",
            refusals=[_refusal(10, getattr(error, "code", None) or "narration_safety", ["prose"])],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    staged_cue_fact_id = starting.staged_cue_fact_id
    staged_cue_stage = starting.staged_cue_stage
    canonical_event_id = None
    if starting.staged_handoff_fact_ids:
        proposal, canonical_event_id = engine._prepare_handoff(proposal)
    opening_segments = tuple(
        NarrationSegment(
            kind="narration",
            text=(
                f"{protagonist_name(starting.package)} opens "
                f"{fixed_article_name(world_for(starting.package, starting.facts).name(change['thing']))}."
            ),
        )
        for change in change_result.records
        if change.get("engine_added")
    )
    if opening_segments:
        proposal = proposal.model_copy(update={"segments": opening_segments + proposal.segments})
    starting.apply_proposal(proposal, canonical_event_ids=(canonical_event_id,) if canonical_event_id else ())
    finished = engine._complete_accepted_turn(
        proposal,
        before=before,
        canonical_event_id=canonical_event_id,
        staged_cue_fact_id=staged_cue_fact_id,
        staged_cue_stage=staged_cue_stage,
    )
    after_facts = _facts(starting)
    about_ids = []
    for name in reply.attempt.about:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id not in about_ids:
            about_ids.append(binding.entity_id)
    record_values = {key: value for key, value in base.items() if not key.startswith("_")}
    baseline = base["_baseline"]
    record_values.update(
        turn_after=turn_before + 1,
        outcome="committed",
        line_restored=False,
        text=finished.narration,
        raw_replies=[raw],
        parsed_reply=parsed,
        draft_prose=reply.prose,
        model_calls=[_model_call(True)],
        about_ids=about_ids,
        committed_facts=list(starting.turn_records[-1].fact_keys),
        facts_added=[
            fact.model_dump(mode="json") for fact in sorted(after_facts - _facts(state), key=lambda item: item.key)
        ],
        facts_removed=[
            fact.model_dump(mode="json") for fact in sorted(_facts(state) - after_facts, key=lambda item: item.key)
        ],
        pressure_event=starting.last_turn_delivery.complication_text is not None,
        pressure_source="authored_beat" if starting.last_turn_delivery.complication_text is not None else None,
        transition_cause="timer"
        if starting.turn_records[-1].deadline_event_ids
        else "forced"
        if starting.current_scene_id != state.current_scene_id
        else "none",
        story_complete=starting.story_complete,
        ending_latched=starting.story_complete,
        progress_kind=None,
        changes=list(change_result.records),
    )
    record = PieceRecord(**record_values)
    record_values["progress_kind"] = progress_kind(record, earlier, baseline)
    record_values["progress"] = record_values["progress_kind"] is not None
    record_values["npc_move_actor"] = npc_move_actor(record, baseline)
    record_values["npc_move"] = record_values["npc_move_actor"] is not None
    record = PieceRecord(**record_values)
    state.restore_snapshot(starting.snapshot())
    return DraftLineResult(finished.narration, (record,))
