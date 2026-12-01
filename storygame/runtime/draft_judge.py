"""Reply-only judging for prepared draft pieces."""

from __future__ import annotations

import json
from collections.abc import Sequence
from copy import deepcopy

from storygame.runtime.contracts import ResolvedTurnProposal, TurnProposal
from storygame.runtime.delivery_text import resolve_delivery_text, true_fact_ids
from storygame.runtime.draft_additions import apply_additions, validate_placements
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_checks import review_reasons, warning_needed
from storygame.runtime.draft_cue_wiring import tentpole_for
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_pacing import npc_move_actor, progress_kind
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_records import (
    clarification_stop,
    clarify_failure,
    facts,
    finish_refusal,
    fixed_candidates,
    fixed_ids,
    fixed_other_dropped,
    fixed_stop,
    model_call,
    refusal,
)
from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply, parse_review_reply
from storygame.runtime.draft_review import review_payload
from storygame.runtime.draft_types import (
    DraftContext,
    DraftLineResult,
    DraftRequest,
    PendingReview,
    PreparedPiece,
)
from storygame.runtime.engine import NarrationSegment, RuntimeEngine
from storygame.runtime.engine_text import fixed_article_name, protagonist_name
from storygame.runtime.reveal_eligibility import explain_reveal
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import display_name, world_for


def judge_draft(
    prepared: PreparedPiece,
    raw: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    draft_calls: list[dict[str, object]] | None = None,
) -> DraftLineResult | PendingReview:
    """Judge one already-obtained draft reply and prepare any review."""
    context = _build_context(prepared, raw, earlier, draft_calls)
    if isinstance(context, DraftLineResult):
        return context
    if context.reveal_id is None and context.review_request is None:
        return _commit(context)
    return _pending_review(context)


def finish_review(pending: PendingReview, review_raw: str) -> DraftLineResult:
    """Evaluate a review reply against copies of the pending transaction."""
    context = _copy_pending_context(pending)
    context.review_raw = review_raw
    outcome = _review_outcome(context, review_raw)
    if isinstance(outcome, DraftLineResult):
        return outcome
    context.discovery, context.review = outcome
    if context.discovery is not None:
        context.discovery["granted"] = True
    return _commit(context)


def _build_context(prepared, raw, earlier, draft_calls):
    starting = deepcopy(prepared.state)
    base = deepcopy(prepared.base)
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = prepared.projection
    calls = draft_calls if draft_calls is not None else [model_call(True)]
    try:
        reply = parse_draft_reply(raw, opportunity_handles=prepared.request.handles)
    except ReplyRefused as error:
        return _parse_failure(base, raw, error)
    parsed = _json_reply(reply, raw)
    stopped = _early_stop(prepared, starting, base, raw, parsed, reply)
    if stopped is not None:
        return stopped
    additions = apply_additions(
        starting,
        reply.additions,
        reply.changes,
        handles=prepared.request.handles,
    )
    if additions.refusals:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=additions.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    changes = _apply_reply_changes(prepared, starting, base, raw, parsed, reply, additions)
    if isinstance(changes, DraftLineResult):
        return changes
    additions = validate_placements(starting, reply.additions, additions)
    if additions.refusals:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=additions.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    if reply.commitments:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=[refusal(7, "commitments_not_built", ["commitments"])],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    proposal = _build_proposal(prepared, starting, base, raw, parsed, reply, engine, changes)
    if isinstance(proposal, DraftLineResult):
        return proposal
    return DraftContext(
        prepared=prepared,
        raw=raw,
        reply=reply,
        parsed=parsed,
        starting=starting,
        before=prepared.before,
        base=base,
        source_state=prepared.source_state,
        engine=engine,
        change_result=changes,
        addition_result=additions,
        proposal=proposal[0],
        reveal_id=proposal[1],
        delivery_text=proposal[2],
        resolver_projection=proposal[3],
        discovery=proposal[4],
        review_request=proposal[5],
        review_reasons=proposal[6],
        review=None,
        draft_calls=calls,
        earlier=earlier,
    )


def _json_reply(reply, raw):
    value = json.loads(raw)
    assert isinstance(value, dict)
    return value


def _parse_failure(base, raw, error):
    step = 8 if error.code == "unknown_handle" and error.field == "discovery" else 4
    fields = [error.field] if error.field else []
    record = finish_refusal(
        base, stop="piece_failure", refusals=[refusal(step, error.code, fields)], raw_replies=[raw], usable=step == 8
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
                "", (clarify_failure(base, raw, parsed, reply.prose, "name_not_available", unavailable),)
            )
        if len({item[0] for item in options}) != len(options) or len({item[1].casefold() for item in options}) != len(
            options
        ):
            return DraftLineResult(
                "", (clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),)
            )
        record = clarification_stop(base, options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
    fixed_set = fixed_ids(starting)
    candidates = fixed_candidates(starting, reply, fixed_set)
    if candidates:
        grouped = []
        for thing_id, actor_id in candidates:
            for existing, things in grouped:
                if existing == actor_id:
                    things.append(thing_id)
                    break
            else:
                grouped.append((actor_id, [thing_id]))
        record = fixed_stop(
            base,
            starting,
            tuple((actor, tuple(things)) for actor, things in grouped),
            fixed_other_dropped(starting, reply, {thing for thing, _actor in candidates}),
            raw,
            parsed,
            reply.prose,
        )
        return DraftLineResult(record.text, (record,))
    return None


def _apply_reply_changes(prepared, starting, base, raw, parsed, reply, additions):
    fixed_set = fixed_ids(starting)
    before_changes = deepcopy(starting)
    result = apply_changes(
        starting,
        reply.changes,
        attempt_about=reply.attempt.about,
        attempt_relocates=reply.attempt.relocates,
        fixed_ids=fixed_set,
        refs={record["ref"]: record["id"] for record in additions.records},
    )
    if result.clarification_options:
        record = clarification_stop(base, result.clarification_options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
    if result.refusals:
        record = finish_refusal(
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
        record = fixed_stop(
            base,
            before_changes,
            ((result.fixed_actor, (result.fixed_thing,)),),
            fixed_other_dropped(before_changes, reply, {result.fixed_thing}),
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
            record = finish_refusal(
                base,
                stop="piece_failure",
                refusals=[refusal(8, "discovery_not_eligible", ["discovery"])],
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
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=[refusal(10, getattr(error, "code", None) or "narration_safety", ["prose"])],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    reasons = tuple(review_reasons(reply, starting, changes.records))
    review = _review_request(prepared, reply, parsed, reveal_id, delivery_text, projection) if reasons else None
    return proposal, reveal_id, delivery_text, projection, discovery, review, reasons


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
            discovery=(
                next(item.earn_when for item in projection.reveal_universe if item.id == reveal_id)
                if reveal_id
                else None
            ),
            facts=facts,
            scene=prepared.request.payload["scene"],
            additions=parsed["additions"] if reply.additions else None,
        ),
        {f"f{index}": fact.id for index, fact in enumerate(projection.committed_knowledge, 1)},
    )


def _pending_review(context):
    pending_record = finish_refusal(
        deepcopy(context.base),
        stop="infrastructure",
        raw_replies=[context.raw],
        usable=True,
        line_restored=True,
        model_calls=[*context.draft_calls, model_call(False, "review")],
        discovery=(
            {"requested": context.reply.discovery, "verdict": None, "granted": False}
            if context.reply.discovery is not None
            else None
        ),
        review={
            "requested": True,
            "required_because": list(context.review_reasons),
            "answers_command": None,
            "changes_match": None,
            "conflicts": [],
        },
    )
    return PendingReview(context=context, request=context.review_request, transport_result=pending_record)


def _copy_pending_context(pending: PendingReview) -> DraftContext:
    source = pending.context
    starting = deepcopy(source.starting)
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = deepcopy(source.resolver_projection)
    return DraftContext(
        prepared=source.prepared,
        raw=source.raw,
        reply=deepcopy(source.reply),
        parsed=deepcopy(source.parsed),
        starting=starting,
        before=deepcopy(source.before),
        base=deepcopy(source.base),
        source_state=source.source_state,
        engine=engine,
        change_result=deepcopy(source.change_result),
        addition_result=deepcopy(source.addition_result),
        proposal=deepcopy(source.proposal),
        reveal_id=source.reveal_id,
        delivery_text=source.delivery_text,
        resolver_projection=deepcopy(source.resolver_projection),
        discovery=deepcopy(source.discovery),
        review_request=source.review_request,
        review_reasons=source.review_reasons,
        review=deepcopy(source.review),
        draft_calls=[*source.draft_calls, model_call(True, "review")],
        earlier=source.earlier,
        review_raw=None,
    )


def _review_outcome(context, raw):
    try:
        review = parse_review_reply(raw, fact_handles=context.review_request.handles)
    except ReplyRefused:
        record = finish_refusal(
            deepcopy(context.base),
            stop="piece_failure",
            refusals=[
                refusal(12, "review_unusable", ["discovery" if context.reply.discovery is not None else "additions"])
            ],
            raw_replies=[context.raw, raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            usable=True,
            model_calls=[*context.draft_calls[:-1], model_call(False, "review")],
            discovery=(
                {"requested": context.reply.discovery, "verdict": None, "granted": False}
                if context.reply.discovery is not None
                else None
            ),
            review={
                "requested": True,
                "required_because": list(context.review_reasons),
                "answers_command": None,
                "changes_match": None,
                "conflicts": [],
            },
        )
        return DraftLineResult("", (record,))
    discovery = (
        {"requested": context.reply.discovery, "verdict": review.discovery_met, "granted": False}
        if context.reply.discovery is not None
        else None
    )
    review_record = {
        "requested": True,
        "required_because": list(context.review_reasons),
        "answers_command": review.answers_command,
        "changes_match": review.changes_match,
        "conflicts": [
            {"caused_by": item.caused_by, "fact": item.fact, "uncertain": item.uncertain} for item in review.conflicts
        ],
    }
    refusals = []
    if context.reply.discovery is not None and review.discovery_met != "yes":
        refusals.append(refusal(12, "discovery_denied", ["discovery"]))
    if review.answers_command == "no":
        refusals.append(refusal(12, "review_not_answered", ["prose"]))
    if review.changes_match == "no":
        refusals.append(refusal(12, "review_changes_mismatch", ["changes"]))
    if any(not item.uncertain for item in review.conflicts):
        refusals.append(refusal(12, "review_conflict", ["prose"]))
    if refusals:
        record = finish_refusal(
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
    if warning_needed(context.prepared.state, starting, context.change_result.records):
        record = finish_refusal(
            deepcopy(context.base),
            stop="piece_failure",
            refusals=[refusal(13, "warning_not_built", ["changes"])],
            raw_replies=[context.raw] + ([context.review_raw] if context.review_raw is not None else []),
            parsed=context.parsed,
            prose=context.reply.prose,
            usable=True,
            line_restored=False,
            model_calls=context.draft_calls,
            discovery=context.discovery,
            review=context.review,
        )
        return DraftLineResult(record.text, (record,))
    engine = context.engine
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
    after_facts = facts(starting)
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
            fact.model_dump(mode="json") for fact in sorted(after_facts - facts(state), key=lambda item: item.key)
        ],
        facts_removed=[
            fact.model_dump(mode="json") for fact in sorted(facts(state) - after_facts, key=lambda item: item.key)
        ],
        tentpole_fired=tentpole_for(
            starting.package,
            [fact.model_dump(mode="json") for fact in sorted(after_facts - facts(state), key=lambda item: item.key)],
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
        additions=list(context.addition_result.records),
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
