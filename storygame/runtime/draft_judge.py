"""Reply-only judging for prepared draft pieces."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass

from storygame.runtime.contracts import ResolvedTurnProposal, TurnProposal
from storygame.runtime.delivery_text import resolve_delivery_text, true_fact_ids
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_cue_wiring import tentpole_for
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_pacing import npc_move_actor, progress_kind
from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply, parse_review_reply
from storygame.runtime.draft_review import review_payload
from storygame.runtime.draft_turn import (
    DraftLineResult,
    DraftRequest,
    PendingReview,
    PieceRecord,
    PreparedPiece,
    _clarification_stop,
    _clarify_failure,
    _facts,
    _finish_refusal,
    _fixed_candidates,
    _fixed_ids,
    _fixed_other_dropped,
    _fixed_stop,
    _json_reply,
    _model_call,
    _refusal,
)
from storygame.runtime.engine import NarrationSegment
from storygame.runtime.engine_text import fixed_article_name, protagonist_name
from storygame.runtime.reveal_eligibility import explain_reveal
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import display_name, world_for


@dataclass
class _DraftContext:
    prepared: PreparedPiece
    raw: str
    reply: object
    parsed: dict
    starting: object
    before: object
    base: dict
    state: object
    engine: object
    change_result: object
    proposal: object
    reveal_id: str | None
    delivery_text: str | None
    resolver_projection: object
    discovery: dict | None
    review_request: DraftRequest | None
    review: dict | None
    draft_calls: list[dict[str, object]]
    earlier: Sequence[PieceRecord]
    review_raw: str | None = None
    review_calls: list[dict[str, object]] | None = None


def judge_draft(
    prepared: PreparedPiece,
    raw: str,
    *,
    runtime_engine,
    earlier: Sequence[PieceRecord] = (),
    draft_calls: list[dict[str, object]] | None = None,
) -> DraftLineResult | PendingReview:
    """Judge one already-obtained draft reply and prepare any review."""
    context = _build_context(prepared, raw, runtime_engine, earlier, draft_calls)
    if isinstance(context, DraftLineResult):
        return context
    if context.reveal_id is None:
        return _commit(context)
    return _pending_review(context)


def finish_review(pending: PendingReview, review_raw: str, *, runtime_engine) -> DraftLineResult:
    """Evaluate a review reply against copies of the pending transaction."""
    context = _copy_pending_context(pending, runtime_engine)
    context.review_raw = review_raw
    outcome = _review_outcome(context, review_raw)
    if isinstance(outcome, DraftLineResult):
        return outcome
    context.discovery, context.review = outcome
    context.discovery["granted"] = True
    return _commit(context)


@dataclass
class _ChangeView:
    records: list[dict]


def _build_context(prepared, raw, runtime_engine, earlier, draft_calls):
    starting = deepcopy(prepared.state)
    base = deepcopy(prepared.base)
    engine = runtime_engine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = prepared.projection
    calls = draft_calls if draft_calls is not None else [_model_call(True)]
    try:
        reply = parse_draft_reply(raw, opportunity_handles=prepared.request.handles)
    except ReplyRefused as error:
        return _parse_failure(base, raw, error)
    parsed = _json_reply(reply, raw)
    stopped = _early_stop(prepared, starting, base, raw, parsed, reply)
    if stopped is not None:
        return stopped
    changes = _apply_reply_changes(prepared, starting, base, raw, parsed, reply)
    if isinstance(changes, DraftLineResult):
        return changes
    proposal = _build_proposal(prepared, starting, base, raw, parsed, reply, engine, changes)
    if isinstance(proposal, DraftLineResult):
        return proposal
    return _DraftContext(
        prepared,
        raw,
        reply,
        parsed,
        starting,
        prepared.before,
        base,
        prepared.source_state,
        engine,
        changes,
        *proposal,
        None,
        calls,
        earlier,
    )


def _parse_failure(base, raw, error):
    step = 8 if error.code == "unknown_handle" and error.field == "discovery" else 4
    fields = [error.field] if error.field else []
    record = _finish_refusal(
        base, stop="piece_failure", refusals=[_refusal(step, error.code, fields)], raw_replies=[raw], usable=step == 8
    )
    return DraftLineResult("", (record,))


def _early_stop(prepared, starting, base, raw, parsed, reply):
    if reply.clarify:
        options, unavailable = [], []
        for index, name in enumerate(reply.clarify):
            binding = bind_name(starting, name)
            if binding.status != "bound":
                unavailable.append(f"clarify.{index}")
            else:
                world = world_for(starting.package, starting.facts)
                options.append(
                    (binding.entity_id, display_name(starting.package, starting.facts, world, binding.entity_id))
                )
        if unavailable:
            return DraftLineResult(
                "", (_clarify_failure(base, raw, parsed, reply.prose, "name_not_available", unavailable),)
            )
        if len({item[0] for item in options}) != len(options) or len({item[1].casefold() for item in options}) != len(
            options
        ):
            return DraftLineResult(
                "", (_clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),)
            )
        record = _clarification_stop(base, options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
    fixed_ids = _fixed_ids(starting)
    candidates = _fixed_candidates(starting, reply, fixed_ids)
    if candidates:
        grouped = []
        for thing_id, actor_id in candidates:
            for existing, things in grouped:
                if existing == actor_id:
                    things.append(thing_id)
                    break
            else:
                grouped.append((actor_id, [thing_id]))
        record = _fixed_stop(
            base,
            starting,
            tuple((actor, tuple(things)) for actor, things in grouped),
            _fixed_other_dropped(starting, reply, {thing for thing, _actor in candidates}),
            raw,
            parsed,
            reply.prose,
        )
        return DraftLineResult(record.text, (record,))
    refusals = []
    if reply.additions:
        refusals.append(_refusal(7, "additions_not_built", ["additions"]))
    if reply.commitments:
        refusals.append(_refusal(7, "commitments_not_built", ["commitments"]))
    if refusals:
        record = _finish_refusal(
            base,
            stop="piece_failure",
            refusals=refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    return None


def _apply_reply_changes(prepared, starting, base, raw, parsed, reply):
    fixed_ids = _fixed_ids(starting)
    before_changes = deepcopy(starting)
    result = apply_changes(
        starting,
        reply.changes,
        attempt_about=reply.attempt.about,
        attempt_relocates=reply.attempt.relocates,
        fixed_ids=fixed_ids,
    )
    if result.clarification_options:
        record = _clarification_stop(base, result.clarification_options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
    if result.refusals:
        record = _finish_refusal(
            base,
            stop="piece_failure",
            refusals=result.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    if result.fixed_thing is not None:
        record = _fixed_stop(
            base,
            before_changes,
            ((result.fixed_actor, (result.fixed_thing,)),),
            _fixed_other_dropped(before_changes, reply, {result.fixed_thing}),
            raw,
            parsed,
            reply.prose,
        )
        return DraftLineResult(record.text, (record,))
    return result


def _build_proposal(prepared, starting, base, raw, parsed, reply, engine, changes):
    reveal_id = None
    delivery_text = None
    discovery = None
    projection = engine.last_projection
    if reply.discovery is not None:
        reveal_id = prepared.request.handles[reply.discovery]
        item = starting.package.knowledge_indexes.by_id[reveal_id]
        eligible = explain_reveal(starting, "player", item).eligible
        if eligible:
            delivery_text = resolve_delivery_text(item, true_fact_ids(starting.facts))
        if not eligible or not isinstance(delivery_text, str):
            discovery = {"requested": reply.discovery, "verdict": None, "granted": False}
            record = _finish_refusal(
                base,
                stop="piece_failure",
                refusals=[_refusal(8, "discovery_not_eligible", ["discovery"])],
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
                discovery=discovery,
            )
            return DraftLineResult("", (record,))
    try:
        proposal, projection = _validated_proposal(starting, reply, engine, reveal_id, delivery_text)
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
    review = (
        _review_request(prepared, reply, parsed, reveal_id, delivery_text, projection)
        if reveal_id is not None
        else None
    )
    return proposal, reveal_id, delivery_text, projection, discovery, review


def _validated_proposal(starting, reply, engine, reveal_id, delivery_text):
    segments = [NarrationSegment(kind="narration", text=reply.prose)]
    projection = engine.last_projection
    if reveal_id is not None:
        projection = projection.model_copy(update={"candidates": projection.reveal_universe})
        provider = TurnProposal(
            segments=(*segments, NarrationSegment(kind="narration", text=delivery_text, grounding_ids=(reveal_id,))),
            selected_knowledge_ids=(reveal_id,),
        )
        proposal, _ = engine.reveal_resolver.resolve(starting, projection, provider, engine.projector, "")
    else:
        proposal = ResolvedTurnProposal(segments=tuple(segments))
    if starting.last_turn_delivery.complication_verbatim and starting.last_turn_delivery.complication_text:
        segments.append(NarrationSegment(kind="narration", text=starting.last_turn_delivery.complication_text))
        proposal = proposal.model_copy(update={"segments": (*proposal.segments, segments[-1])})
    engine.validator.validate_effects(starting, proposal)
    candidate = deepcopy(starting)
    candidate.apply_proposal(proposal, apply_world=False)
    engine.narration_validator.validate(starting, candidate, proposal, engine.projector, "")
    return proposal, projection


def _review_request(prepared, reply, parsed, reveal_id, delivery_text, projection):
    facts = [
        {"handle": f"f{index}", "text": fact.statement} for index, fact in enumerate(projection.committed_knowledge, 1)
    ]
    return DraftRequest(
        "review",
        1,
        review_payload(
            command=prepared.piece,
            draft=reply.prose,
            delivery=delivery_text,
            changes=parsed["changes"],
            discovery=next(item.earn_when for item in projection.reveal_universe if item.id == reveal_id),
            facts=facts,
            scene=prepared.request.payload["scene"],
        ),
        {f"f{index}": fact.id for index, fact in enumerate(projection.committed_knowledge, 1)},
    )


def _pending_review(context):
    pending_record = _finish_refusal(
        deepcopy(context.base),
        stop="infrastructure",
        raw_replies=[context.raw],
        usable=True,
        line_restored=True,
        model_calls=[*context.draft_calls, _model_call(False, "review")],
        discovery={"requested": context.reply.discovery, "verdict": None, "granted": False},
        review={
            "requested": True,
            "required_because": ["discovery"],
            "answers_command": None,
            "changes_match": None,
            "conflicts": [],
        },
    )
    return PendingReview(
        context.prepared,
        context.raw,
        context.review_request,
        context.draft_calls,
        context.earlier,
        pending_record,
        context.reply,
        context.parsed,
        context.starting,
        context.before,
        context.base,
        context.change_result.records,
        context.proposal,
        context.reveal_id,
        context.delivery_text,
        context.resolver_projection,
        context.discovery or {"requested": context.reply.discovery, "verdict": None, "granted": False},
        context.review or {},
    )


def _copy_pending_context(pending: PendingReview, runtime_engine) -> _DraftContext:
    starting = deepcopy(pending.starting)
    engine = runtime_engine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = deepcopy(pending.resolver_projection)
    return _DraftContext(
        pending.prepared,
        pending.raw,
        deepcopy(pending.reply),
        deepcopy(pending.parsed),
        starting,
        deepcopy(pending.before),
        deepcopy(pending.base),
        pending.prepared.source_state,
        engine,
        _ChangeView(deepcopy(pending.change_records)),
        deepcopy(pending.proposal),
        pending.reveal_id,
        pending.delivery_text,
        deepcopy(pending.resolver_projection),
        deepcopy(pending.discovery),
        pending.request,
        deepcopy(pending.review),
        [*pending.draft_calls, _model_call(True, "review")],
        pending.earlier,
    )


def _review_outcome(context, raw):
    try:
        review = parse_review_reply(raw, fact_handles=context.review_request.handles)
    except ReplyRefused:
        record = _finish_refusal(
            deepcopy(context.base),
            stop="piece_failure",
            refusals=[_refusal(12, "review_unusable", ["discovery"])],
            raw_replies=[context.raw, raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            usable=True,
            model_calls=[*context.draft_calls[:-1], _model_call(False, "review")],
            discovery={"requested": context.reply.discovery, "verdict": None, "granted": False},
            review={
                "requested": True,
                "required_because": ["discovery"],
                "answers_command": None,
                "changes_match": None,
                "conflicts": [],
            },
        )
        return DraftLineResult("", (record,))
    discovery = {"requested": context.reply.discovery, "verdict": review.discovery_met, "granted": False}
    review_record = {
        "requested": True,
        "required_because": ["discovery"],
        "answers_command": review.answers_command,
        "changes_match": review.changes_match,
        "conflicts": [
            {"caused_by": item.caused_by, "fact": item.fact, "uncertain": item.uncertain} for item in review.conflicts
        ],
    }
    refusals = []
    if review.discovery_met != "yes":
        refusals.append(_refusal(12, "discovery_denied", ["discovery"]))
    if review.answers_command == "no":
        refusals.append(_refusal(12, "review_not_answered", ["prose"]))
    if review.changes_match == "no":
        refusals.append(_refusal(12, "review_changes_mismatch", ["changes"]))
    if any(not item.uncertain for item in review.conflicts):
        refusals.append(_refusal(12, "review_conflict", ["prose"]))
    if refusals:
        record = _finish_refusal(
            deepcopy(context.base),
            stop="piece_failure",
            refusals=refusals,
            raw_replies=[context.raw, raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            usable=True,
            model_calls=context.draft_calls,
            discovery=discovery,
            review=review_record,
        )
        return DraftLineResult("", (record,))
    return discovery, review_record


def _commit(context):
    starting = context.starting
    engine = context.engine
    if engine is None:
        from storygame.runtime.engine import RuntimeEngine

        engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
        engine.last_projection = context.resolver_projection
    proposal = deepcopy(context.proposal)
    staged_cue_fact_id, staged_cue_stage = starting.staged_cue_fact_id, starting.staged_cue_stage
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
        for change in context.change_result.records
        if change.get("engine_added") and change["op"] == "state"
    )
    if opening_segments:
        proposal = proposal.model_copy(update={"segments": opening_segments + proposal.segments})
    starting.apply_proposal(proposal, canonical_event_ids=(canonical_event_id,) if canonical_event_id else ())
    finished = engine._complete_accepted_turn(
        proposal,
        before=context.before,
        canonical_event_id=canonical_event_id,
        staged_cue_fact_id=staged_cue_fact_id,
        staged_cue_stage=staged_cue_stage,
    )
    return _record_commit(context, starting, finished)


def _record_commit(context, starting, finished):
    after_facts = _facts(starting)
    state = context.prepared.source_state
    baseline = context.base["_baseline"]
    about_ids = []
    for name in context.reply.attempt.about:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id not in about_ids:
            about_ids.append(binding.entity_id)
    values = {key: value for key, value in context.base.items() if not key.startswith("_")}
    values.update(
        turn_after=context.base["turn_before"] + 1,
        outcome="committed",
        line_restored=False,
        text=finished.narration,
        raw_replies=[context.raw] + ([context.review_raw] if context.review_raw is not None else []),
        parsed_reply=context.parsed,
        draft_prose=context.reply.prose,
        model_calls=context.draft_calls,
        about_ids=about_ids,
        committed_facts=list(starting.turn_records[-1].fact_keys),
        facts_added=[
            fact.model_dump(mode="json") for fact in sorted(after_facts - _facts(state), key=lambda item: item.key)
        ],
        facts_removed=[
            fact.model_dump(mode="json") for fact in sorted(_facts(state) - after_facts, key=lambda item: item.key)
        ],
        tentpole_fired=tentpole_for(
            starting.package,
            [fact.model_dump(mode="json") for fact in sorted(after_facts - _facts(state), key=lambda item: item.key)],
        ),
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
        changes=list(context.change_result.records),
        discovery=context.discovery,
        review=context.review,
        deliveries=[context.reveal_id] if context.reveal_id is not None else [],
    )
    record = PieceRecord(**values)
    values["progress_kind"] = progress_kind(record, context.earlier, baseline)
    values["progress"] = values["progress_kind"] is not None
    values["npc_move_actor"] = npc_move_actor(record, baseline)
    values["npc_move"] = values["npc_move_actor"] is not None
    record = PieceRecord(**values)
    state.restore_snapshot(starting.snapshot())
    return DraftLineResult(finished.narration, (record,))
