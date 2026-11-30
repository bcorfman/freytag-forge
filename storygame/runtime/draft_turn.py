"""Atomic, prose-only draft turn transactions."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from types import SimpleNamespace

from storygame.runtime.command_split import split_command
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal, TurnProposal
from storygame.runtime.delivery_text import resolve_delivery_text, true_fact_ids
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_cue_wiring import build_draft_cue, tentpole_for
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_near_miss import near_miss_entity, near_miss_lines
from storygame.runtime.draft_pacing import SceneBaseline, npc_move_actor, progress_kind, quiet_count, stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_repair import MAX_LINE_CALLS, repair_payload
from storygame.runtime.draft_reply import DraftReply, ReplyRefused, parse_draft_reply, parse_review_reply
from storygame.runtime.draft_request import build_draft_payload, offered_opportunities
from storygame.runtime.draft_review import review_payload
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.engine_text import (
    clarification_text,
    fixed_actor_name,
    fixed_article_name,
    fixed_refusal_text,
    protagonist_name,
)
from storygame.runtime.facts import Fact
from storygame.runtime.reveal_eligibility import explain_reveal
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
    handles: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class DraftLineResult:
    published: str
    records: tuple[PieceRecord, ...]


def _published_result(result: DraftLineResult) -> str:
    record = result.records[-1]
    return _published_record(record, result.published)


def _published_record(record: PieceRecord, attempt: str) -> str:
    return record.text if record.stop == "piece_failure" else attempt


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
        "cues": [],
        "_baseline": baseline,
    }


def _model_call(usable: bool, kind: str = "draft") -> dict[str, object]:
    return {"kind": kind, "usable": usable, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}


def _record_update(record: PieceRecord, values: dict) -> PieceRecord:
    data = record.model_dump(mode="python")
    data.update(values)
    return PieceRecord.model_validate(data)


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
    model_calls=None,
    discovery=None,
    review=None,
    stopped_by_call_limit=False,
) -> PieceRecord:
    fallback = stop == "piece_failure"
    fallback_state = base.get("_fallback_state")
    offered = tuple(base.get("offered", {}).values())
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
        model_calls=model_calls if model_calls is not None else [_model_call(usable)],
        discovery=discovery,
        review=review,
        fallback=fallback,
        text=fallback_line(fallback_state, offered) if fallback else "",
        stopped_by_call_limit=stopped_by_call_limit,
    )
    return PieceRecord(**base)


def _free_stop(
    base: dict,
    *,
    stop: str,
    text: str,
    raw: str,
    parsed: dict,
    prose: str,
) -> PieceRecord:
    record_values = {key: value for key, value in base.items() if not key.startswith("_")}
    record_values.update(
        stop=stop,
        outcome="noncommitted",
        rejected=False,
        line_restored=False,
        text=text,
        raw_replies=[raw],
        parsed_reply=parsed,
        draft_prose=prose,
        model_calls=[_model_call(True)],
        changes=[],
    )
    return PieceRecord(**record_values)


def _clarification_stop(
    base: dict, options: Sequence[tuple[str, str]], raw: str, parsed: dict, prose: str
) -> PieceRecord:
    question = clarification_text(SimpleNamespace(options=tuple(options)))
    return _free_stop(base, stop="clarification", text=question, raw=raw, parsed=parsed, prose=prose)


def _clarify_failure(base: dict, raw: str, parsed: dict, prose: str, code: str, fields: list[str]) -> PieceRecord:
    return _finish_refusal(
        base,
        stop="piece_failure",
        refusals=[_refusal(5, code, fields)],
        raw_replies=[raw],
        parsed=parsed,
        prose=prose,
        usable=True,
    )


def _fixed_ids(state: RuntimeState) -> set[str]:
    return {item.id for item in state.package.world.items if item.fixed}


def _fixed_actor(state: RuntimeState, reply: DraftReply, thing_id: str) -> str | None:
    world = world_for(state.package, state.facts)
    moves = []
    for change in reply.changes:
        if change.op != "move":
            continue
        binding = bind_name(state, change.thing)
        if binding.status == "bound" and binding.entity_id == thing_id:
            moves.append(change)
    if moves:
        binding = bind_name(state, moves[0].by)
        if binding.status == "bound":
            actor_id = binding.entity_id
            if actor_id == state.package.world.protagonist_id:
                return actor_id
            if (world.is_a(actor_id, "character") or world.is_a(actor_id, "group")) and world.can_reach(
                actor_id, thing_id
            ).ok:
                return actor_id
        if not any(
            binding.status == "bound" and binding.entity_id == thing_id
            for binding in (bind_name(state, name) for name in reply.attempt.relocates)
        ):
            return None
    return state.package.world.protagonist_id


def _fixed_candidates(state: RuntimeState, reply: DraftReply, fixed_ids: set[str]) -> tuple[tuple[str, str], ...]:
    world = world_for(state.package, state.facts)
    candidates = (*reply.attempt.relocates, *(change.thing for change in reply.changes if change.op == "move"))
    found: list[tuple[str, str]] = []
    for name in candidates:
        binding = bind_name(state, name)
        if (
            binding.status == "bound"
            and binding.entity_id not in {thing_id for thing_id, _actor_id in found}
            and world.fixed_in_view(binding.entity_id, state.package.world.protagonist_id, fixed_ids)
        ):
            actor_id = _fixed_actor(state, reply, binding.entity_id)
            if actor_id is not None:
                found.append((binding.entity_id, actor_id))
    return tuple(found)


def _fixed_other_dropped(state: RuntimeState, reply: DraftReply, refused: set[str]) -> bool:
    if reply.additions or reply.commitments or reply.discovery is not None:
        return True
    for name in reply.attempt.relocates:
        binding = bind_name(state, name)
        if binding.status != "bound" or binding.entity_id not in refused:
            return True
    for change in reply.changes:
        binding = bind_name(state, change.thing)
        if change.op != "move" or binding.status != "bound" or binding.entity_id not in refused:
            return True
    return False


def _fixed_stop(
    base: dict,
    state: RuntimeState,
    actors_and_names: tuple[tuple[str, tuple[str, ...]], ...],
    other_dropped: bool,
    raw: str,
    parsed: dict,
    prose: str,
) -> PieceRecord:
    world = world_for(state.package, state.facts)
    sentences = []
    for index, (actor_id, names) in enumerate(actors_and_names):
        rendered = tuple(display_name(state.package, state.facts, world, entity_id) for entity_id in names)
        actor_display = fixed_actor_name(state, actor_id)
        sentences.append(
            fixed_refusal_text(
                state.package,
                rendered,
                other_dropped and index == len(actors_and_names) - 1,
                actor_name=actor_display,
                group_verb=world.is_a(actor_id, "group"),
            )
        )
    return _free_stop(
        base,
        stop="fixed",
        text=" ".join(sentences),
        raw=raw,
        parsed=parsed,
        prose=prose,
    )


def _json_reply(reply: DraftReply, raw: str) -> dict:
    value = json.loads(raw)
    assert isinstance(value, dict)
    return value


def _run_draft_line_once(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    _call_limit: bool = False,
    _calls_used: int = 0,
    _prepared: dict | None = None,
    _prepared_out: dict | None = None,
    _reuse_draft_raw: str | None = None,
    _review_raw: str | None = None,
) -> DraftLineResult:
    if _prepared is None:
        state.require_turn_allowed()
        if state.story_complete:
            raise RuntimeStateError("the story is complete")
        pieces = split_command(line)
        if len(pieces) >= 2:
            raise NotImplementedError("compound draft lines are not implemented")
        piece = pieces[0]
        setup_state = deepcopy(state)
        before = setup_state.snapshot()
        turn_before = setup_state.turn_index
        setup_state.last_turn_delivery = TurnDelivery()
        setup_state.turn_index += 1
        setup_engine = RuntimeEngine(
            setup_state, lambda _request: (_ for _ in ()).throw(AssertionError("provider called"))
        )
        setup_engine._activate_pacing(realize_complications=True, defer_guarded_events=True)
        setup_state.last_turn_delivery = setup_state.last_turn_delivery.model_copy(
            update={
                "cue_fact_id": setup_state.staged_cue_fact_id,
                "handoff_staged": bool(setup_state.staged_handoff_fact_ids),
            }
        )
        setup_engine.last_projection = setup_engine.projector.project(setup_state, "player", "")
        handles = offered_opportunities(setup_engine.last_projection)
        request = DraftRequest(
            "draft",
            1,
            build_draft_payload(
                setup_state,
                command=piece,
                projection=setup_engine.last_projection,
                earlier=earlier,
                line_index=line_index,
            ),
            handles,
        )
        cue, cue_lines = build_draft_cue(setup_state, tuple(earlier), setup_engine.last_projection)
        if cue is not None:
            request = DraftRequest(
                request.kind,
                request.piece,
                {**request.payload, "instructions": [*request.payload["instructions"], *cue_lines]},
                request.handles,
            )
        base = _base_record(setup_state, line_index=line_index, command=piece, turn_before=turn_before, earlier=earlier)
        base["_fallback_state"] = state
        base["offered"] = dict(handles)
        base["cues"] = [cue] if cue is not None else []
        _prepared = {
            "piece": piece,
            "state": setup_state,
            "before": before,
            "base": base,
            "request": request,
            "projection": setup_engine.last_projection,
        }
        if _prepared_out is not None:
            _prepared_out.update(_prepared)
    starting = deepcopy(_prepared["state"])
    piece = _prepared["piece"]
    before = _prepared["before"]
    base = deepcopy(_prepared["base"])
    turn_before = base["turn_before"]
    request = _prepared["request"]
    handles = request.handles
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = _prepared["projection"]
    if _call_limit:
        base["cues"] = []
        record = _finish_refusal(
            base,
            stop="piece_failure",
            usable=False,
            model_calls=[],
            stopped_by_call_limit=True,
        )
        return DraftLineResult(record.text, (record,))
    draft_calls = [] if _reuse_draft_raw is not None else [_model_call(True)]
    try:
        raw = _reuse_draft_raw if _reuse_draft_raw is not None else model(request)
    except DraftTransportError:
        return DraftLineResult(
            "", (_finish_refusal(base, stop="infrastructure", raw_replies=(), usable=False, line_restored=True),)
        )
    try:
        reply = parse_draft_reply(raw, opportunity_handles=request.handles)
    except ReplyRefused as error:
        if error.code == "unknown_handle" and error.field == "discovery":
            record = _finish_refusal(
                base,
                stop="piece_failure",
                refusals=[_refusal(8, "unknown_handle", ["discovery"])],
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
                (_clarify_failure(base, raw, parsed, reply.prose, "name_not_available", unavailable),),
            )
        if len({entity_id for entity_id, _name in options}) != len(options) or len(
            {name.casefold() for _entity_id, name in options}
        ) != len(options):
            return DraftLineResult(
                "",
                (_clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),),
            )
        record = _clarification_stop(base, options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
    fixed_ids = _fixed_ids(starting)
    fixed_candidates = _fixed_candidates(starting, reply, fixed_ids)
    if fixed_candidates:
        grouped: list[tuple[str, list[str]]] = []
        for thing_id, actor_id in fixed_candidates:
            for existing_actor, things in grouped:
                if existing_actor == actor_id:
                    things.append(thing_id)
                    break
            else:
                grouped.append((actor_id, [thing_id]))
        record = _fixed_stop(
            base,
            starting,
            tuple((actor_id, tuple(things)) for actor_id, things in grouped),
            _fixed_other_dropped(starting, reply, {thing_id for thing_id, _actor_id in fixed_candidates}),
            raw,
            parsed,
            reply.prose,
        )
        return DraftLineResult(record.text, (record,))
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
    before_changes = deepcopy(starting)
    change_result = apply_changes(
        starting,
        reply.changes,
        attempt_about=reply.attempt.about,
        attempt_relocates=reply.attempt.relocates,
        fixed_ids=fixed_ids,
    )
    if change_result.clarification_options:
        record = _clarification_stop(base, change_result.clarification_options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,))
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
    if change_result.fixed_thing is not None:
        record = _fixed_stop(
            base,
            before_changes,
            ((change_result.fixed_actor, (change_result.fixed_thing,)),),
            _fixed_other_dropped(before_changes, reply, {change_result.fixed_thing}),
            raw,
            parsed,
            reply.prose,
        )
        return DraftLineResult(record.text, (record,))
    reveal_id = None
    delivery_text = None
    discovery_record = None
    review_record = None
    resolver_projection = engine.last_projection
    if reply.discovery is not None:
        reveal_id = handles[reply.discovery]
        item = starting.package.knowledge_indexes.by_id[reveal_id]
        eligible = explain_reveal(starting, "player", item).eligible
        if eligible:
            delivery_text = resolve_delivery_text(item, true_fact_ids(starting.facts))
        if not eligible or not isinstance(delivery_text, str):
            discovery_record = {"requested": reply.discovery, "verdict": None, "granted": False}
            return DraftLineResult(
                "",
                (
                    _finish_refusal(
                        base,
                        stop="piece_failure",
                        refusals=[_refusal(8, "discovery_not_eligible", ["discovery"])],
                        raw_replies=[raw],
                        parsed=parsed,
                        prose=reply.prose,
                        usable=True,
                        discovery=discovery_record,
                    ),
                ),
            )
    try:
        segments = [NarrationSegment(kind="narration", text=reply.prose)]
        if reveal_id is not None:
            resolver_projection = resolver_projection.model_copy(
                update={"candidates": resolver_projection.reveal_universe}
            )
            provider_proposal = TurnProposal(
                segments=(
                    *segments,
                    NarrationSegment(kind="narration", text=delivery_text, grounding_ids=(reveal_id,)),
                ),
                selected_knowledge_ids=(reveal_id,),
            )
            proposal, _ = engine.reveal_resolver.resolve(
                starting, resolver_projection, provider_proposal, engine.projector, ""
            )
        else:
            proposal = ResolvedTurnProposal(segments=tuple(segments))
        if starting.last_turn_delivery.complication_verbatim and starting.last_turn_delivery.complication_text:
            segments.append(NarrationSegment(kind="narration", text=starting.last_turn_delivery.complication_text))
            proposal = proposal.model_copy(update={"segments": (*proposal.segments, segments[-1])})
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
    if reveal_id is not None:
        facts = [
            {"handle": f"f{index}", "text": fact.statement}
            for index, fact in enumerate(resolver_projection.committed_knowledge, 1)
        ]
        review_request = DraftRequest(
            "review",
            1,
            review_payload(
                command=piece,
                draft=reply.prose,
                delivery=delivery_text,
                changes=parsed["changes"],
                discovery=next(item.earn_when for item in resolver_projection.reveal_universe if item.id == reveal_id),
                facts=facts,
                scene=request.payload["scene"],
            ),
            {f"f{index}": fact.id for index, fact in enumerate(resolver_projection.committed_knowledge, 1)},
        )
        if _calls_used + len(draft_calls) + 1 > MAX_LINE_CALLS:
            record = _finish_refusal(
                base,
                stop="piece_failure",
                refusals=(),
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
                model_calls=draft_calls,
                discovery={"requested": reply.discovery, "verdict": None, "granted": False},
                stopped_by_call_limit=True,
            )
            text = fallback_line(state, tuple(base["offered"].values()), not_done=True)
            return DraftLineResult(text, (_record_update(record, {"text": text}),))
        review_calls = [_model_call(True, "review")]
        try:
            review_raw = _review_raw if _review_raw is not None else model(review_request)
        except DraftTransportError:
            record = _finish_refusal(
                base,
                stop="infrastructure",
                raw_replies=[raw],
                usable=True,
                line_restored=True,
                model_calls=[*draft_calls, _model_call(False, "review")],
                discovery={"requested": reply.discovery, "verdict": None, "granted": False},
                review={
                    "requested": True,
                    "required_because": ["discovery"],
                    "answers_command": None,
                    "changes_match": None,
                    "conflicts": [],
                },
            )
            return DraftLineResult("", (record,))
        try:
            review = parse_review_reply(review_raw, fact_handles=review_request.handles)
        except ReplyRefused:
            record = _finish_refusal(
                base,
                stop="piece_failure",
                refusals=[_refusal(12, "review_unusable", ["discovery"])],
                raw_replies=[raw, review_raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
                model_calls=[*draft_calls, _model_call(False, "review")],
                discovery={"requested": reply.discovery, "verdict": None, "granted": False},
                review={
                    "requested": True,
                    "required_because": ["discovery"],
                    "answers_command": None,
                    "changes_match": None,
                    "conflicts": [],
                },
            )
            return DraftLineResult("", (record,))
        discovery_record = {"requested": reply.discovery, "verdict": review.discovery_met, "granted": False}
        review_record = {
            "requested": True,
            "required_because": ["discovery"],
            "answers_command": review.answers_command,
            "changes_match": review.changes_match,
            "conflicts": [
                {
                    "caused_by": item.caused_by,
                    "fact": item.fact,
                    "uncertain": item.uncertain,
                }
                for item in review.conflicts
            ],
        }
        review_refusals = []
        if review.discovery_met != "yes":
            review_refusals.append(_refusal(12, "discovery_denied", ["discovery"]))
        if review.answers_command == "no":
            review_refusals.append(_refusal(12, "review_not_answered", ["prose"]))
        if review.changes_match == "no":
            review_refusals.append(_refusal(12, "review_changes_mismatch", ["changes"]))
        if any(not item.uncertain for item in review.conflicts):
            review_refusals.append(_refusal(12, "review_conflict", ["prose"]))
        if review_refusals:
            return DraftLineResult(
                "",
                (
                    _finish_refusal(
                        base,
                        stop="piece_failure",
                        refusals=review_refusals,
                        raw_replies=[raw, review_raw],
                        parsed=parsed,
                        prose=reply.prose,
                        usable=True,
                        model_calls=[*draft_calls, *review_calls],
                        discovery=discovery_record,
                        review=review_record,
                    ),
                ),
            )
        discovery_record["granted"] = True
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
        if change.get("engine_added") and change["op"] == "state"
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
        raw_replies=[raw] + ([review_raw] if reveal_id is not None else []),
        parsed_reply=parsed,
        draft_prose=reply.prose,
        model_calls=draft_calls + (review_calls if reveal_id is not None else []),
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
        changes=list(change_result.records),
        discovery=discovery_record,
        review=review_record,
        deliveries=[reveal_id] if reveal_id is not None else [],
    )
    record = PieceRecord(**record_values)
    record_values["progress_kind"] = progress_kind(record, earlier, baseline)
    record_values["progress"] = record_values["progress_kind"] is not None
    record_values["npc_move_actor"] = npc_move_actor(record, baseline)
    record_values["npc_move"] = record_values["npc_move_actor"] is not None
    record = PieceRecord(**record_values)
    state.restore_snapshot(starting.snapshot())
    return DraftLineResult(finished.narration, (record,))


def run_draft_line(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    repair_used: bool = False,
    calls_used: int = 0,
) -> DraftLineResult:
    """Run one line, allowing at most one bounded repair attempt."""
    prepared: dict = {}
    if calls_used >= MAX_LINE_CALLS:
        limited = _run_draft_line_once(
            state,
            line,
            lambda _request: (_ for _ in ()).throw(DraftTransportError("call limit")),
            earlier=earlier,
            line_index=line_index,
            _call_limit=True,
            _calls_used=calls_used,
        )
        record = _record_update(
            limited.records[-1],
            {"text": fallback_line(state, tuple(limited.records[-1].offered.values()), not_done=True)},
        )
        return DraftLineResult(record.text, (record,))

    first_request: DraftRequest | None = None
    review_request: DraftRequest | None = None

    def first_call(request: DraftRequest) -> str:
        nonlocal first_request, review_request
        if request.kind == "draft":
            first_request = request
        else:
            review_request = request
        return model(request)

    first = _run_draft_line_once(
        state,
        line,
        first_call,
        earlier=earlier,
        line_index=line_index,
        _calls_used=calls_used,
        _prepared_out=prepared,
    )
    record = first.records[-1]
    if repair_used or record.stop != "piece_failure":
        return DraftLineResult(_published_result(first), first.records)
    codes = [refusal.code for refusal in record.refusals]
    if any(code in {"review_not_built", "warning_not_built"} for code in codes):
        return DraftLineResult(_published_result(first), first.records)
    repairable = {4, 5, 7, 8, 10, 12}
    if not any(refusal.step in repairable for refusal in record.refusals):
        return DraftLineResult(_published_result(first), first.records)
    if first_request is None or calls_used + len(record.model_calls) >= MAX_LINE_CALLS:
        limited = _record_update(
            record,
            {
                "text": fallback_line(state, tuple(record.offered.values()), not_done=True),
                "fallback": True,
                "stopped_by_call_limit": True,
            },
        )
        if first_request is not None:
            return DraftLineResult(limited.text, (limited,))
        return DraftLineResult(_published_result(first), first.records)

    if "review_unusable" in codes and review_request is not None:
        try:
            retry_raw = model(review_request)
        except DraftTransportError:
            failed = _record_update(
                record,
                {
                    "stop": "infrastructure",
                    "outcome": "noncommitted",
                    "rejected": False,
                    "line_restored": True,
                    "fallback": False,
                    "text": "",
                    "model_calls": [*record.model_calls, _model_call(False, "review")],
                    "repair": {
                        "attempted": True,
                        "reasons": ["review_unusable"],
                        "repair_dropped": [],
                        "flattened": False,
                    },
                },
            )
            return DraftLineResult("", (failed,))

        def retry_call(request: DraftRequest) -> str:
            return record.raw_replies[0] if request.kind == "draft" else retry_raw

        retried = _run_draft_line_once(
            state,
            line,
            lambda _request: (_ for _ in ()).throw(AssertionError("retry draft was not expected")),
            earlier=earlier,
            line_index=line_index,
            _calls_used=calls_used + len(record.model_calls),
            _prepared=prepared,
            _reuse_draft_raw=record.raw_replies[0],
            _review_raw=retry_raw,
        )
        retried_record = _record_update(
            retried.records[-1],
            {
                "raw_replies": [record.raw_replies[0], record.raw_replies[-1], retry_raw],
                "refusals": [refusal for refusal in retried.records[-1].refusals if refusal.code != "review_unusable"],
                "model_calls": [*record.model_calls, *retried.records[-1].model_calls],
                "repair": {"attempted": True, "reasons": ["review_unusable"], "repair_dropped": [], "flattened": False},
            },
        )
        return DraftLineResult(
            retried_record.text if retried_record.stop == "piece_failure" else retried.published,
            (retried_record,),
        )

    near_lines: list[str] = []
    near_cue = None
    if "discovery_denied" in codes and record.discovery is not None and first_request is not None:
        reveal_id = record.offered.get(record.discovery.requested)
        if reveal_id is not None:
            entity_id = near_miss_entity(prepared["state"], reveal_id, earlier, line_index)
            near_lines = near_miss_lines("")[:2]
            if entity_id is not None:
                world = world_for(prepared["state"].package, prepared["state"].facts)
                if world.is_a(entity_id, "character") or world.is_a(entity_id, "group"):
                    shown = fixed_actor_name(prepared["state"], entity_id, capitalize=False)
                else:
                    shown = fixed_article_name(
                        display_name(prepared["state"].package, prepared["state"].facts, world, entity_id)
                    )
                near_lines = [*near_lines, near_miss_lines(shown)[2]]
                near_cue = {"kind": "near_miss", "opportunity_id": reveal_id, "entity_id": entity_id}

    payload = repair_payload(
        first_request.payload,
        previous_reply=record.raw_replies[0] if record.raw_replies else "",
        refusals=[refusal.model_dump(mode="json") for refusal in record.refusals],
        near_miss=near_lines,
        state=prepared["state"],
        first_reply=record.parsed_reply,
        offered_ids=tuple(record.offered.values()),
        earlier=earlier,
        record=record,
    )
    if record.review is not None and review_request is not None:
        fact_text = {item["handle"]: item["text"] for item in review_request.payload.get("facts", ())}
        fact_text.update(
            {fact_id: fact_text[handle] for handle, fact_id in review_request.handles.items() if handle in fact_text}
        )
        problems = payload["repair"]["problems"]
        prose = record.draft_prose or ""
        parsed_review = parse_review_reply(record.raw_replies[-1], fact_handles=review_request.handles)
        for conflict in parsed_review.conflicts:
            if conflict.uncertain:
                continue
            text = (
                "The draft goes against an established fact."
                if conflict.caused_by == "draft"
                else "The command goes against an established fact. Show the attempt failing or only partly working."
            )
            item = {"field": "prose", "problem": text, "fact": fact_text.get(conflict.fact, conflict.fact)}
            draft_words = conflict.draft_words
            if draft_words and draft_words in prose:
                item["draft_words"] = draft_words
            problems.append(item)
        payload["repair"]["problems"] = problems
    repair_request = DraftRequest("draft", 1, payload, first_request.handles)
    try:
        repair_raw = model(repair_request)
    except DraftTransportError:
        failed_call = _model_call(False, "draft")
        repaired = _record_update(
            record,
            {
                "outcome": "noncommitted",
                "stop": "infrastructure",
                "rejected": False,
                "line_restored": True,
                "fallback": False,
                "text": "",
                "raw_replies": [*record.raw_replies],
                "model_calls": [*record.model_calls, failed_call],
                "repair": {
                    "attempted": True,
                    "reasons": list(dict.fromkeys(codes)),
                    "repair_dropped": [],
                    "flattened": False,
                },
            },
        )
        return DraftLineResult("", (repaired,))

    # A denied discovery is not a second chance to request the same handle.
    if "discovery_denied" in codes and record.discovery is not None:
        try:
            parsed_repair = parse_draft_reply(repair_raw, opportunity_handles=first_request.handles)
        except ReplyRefused:
            parsed_repair = None
        if parsed_repair is not None and parsed_repair.discovery == record.discovery.requested:
            denied = _record_update(
                record,
                {
                    "raw_replies": [*record.raw_replies, repair_raw],
                    "parsed_reply": _json_reply(parsed_repair, repair_raw),
                    "draft_prose": parsed_repair.prose,
                    "refusals": [
                        *record.refusals,
                        _refusal(8, "discovery_denied_before", ["discovery"]),
                    ],
                    "model_calls": [*record.model_calls, _model_call(True)],
                    "repair": {
                        "attempted": True,
                        "reasons": list(dict.fromkeys(codes)),
                        "repair_dropped": [],
                        "flattened": False,
                    },
                    **({"cues": [*record.cues, near_cue]} if near_cue is not None else {}),
                },
            )
            return DraftLineResult(denied.text, (denied,))

    def repair_call(request: DraftRequest) -> str:
        if request.kind == "draft":
            return repair_raw
        return model(request)

    second = _run_draft_line_once(
        state,
        line,
        repair_call,
        earlier=earlier,
        line_index=line_index,
        _calls_used=calls_used + len(record.model_calls),
        _prepared=prepared,
    )
    repaired_record = _record_update(
        second.records[-1],
        {
            "raw_replies": [*record.raw_replies, *second.records[-1].raw_replies],
            "refusals": [*record.refusals, *second.records[-1].refusals],
            "model_calls": [*record.model_calls, *second.records[-1].model_calls],
            "repair": {
                "attempted": True,
                "reasons": list(dict.fromkeys(codes)),
                "repair_dropped": [],
                "flattened": False,
            },
        },
    )
    if repaired_record.discovery is None and record.discovery is not None:
        repaired_record = _record_update(repaired_record, {"discovery": record.discovery})
    if repaired_record.review is None and record.review is not None:
        repaired_record = _record_update(repaired_record, {"review": record.review})
    first_parts = record.parsed_reply if isinstance(record.parsed_reply, dict) else None
    repaired_parts = repaired_record.parsed_reply if isinstance(repaired_record.parsed_reply, dict) else None
    dropped: list[str] = []
    flattened = False
    if first_parts is not None and repaired_parts is not None:
        rejected_fields = {field for refusal in record.refusals for field in refusal.fields}

        def part_rows(reply: dict) -> list[tuple[str, int, str, str]]:
            rows = [
                ("additions", index, str(item.get("name", "")).casefold(), str(item.get("name", "")))
                for index, item in enumerate(reply.get("additions", []))
            ]
            rows.extend(
                (
                    "changes",
                    index,
                    f"{item.get('op', '')}:{str(item.get('thing', '')).casefold()}",
                    str(item.get("thing", "")),
                )
                for index, item in enumerate(reply.get("changes", []))
            )
            rows.extend(
                ("commitments", index, "commitment", "commitment")
                for index, _item in enumerate(reply.get("commitments", []))
            )
            if reply.get("discovery") is not None:
                rows.append(("discovery", 0, "discovery", "discovery"))
            return rows

        first_rows = part_rows(first_parts)
        second_keys = {}
        for group, _index, key, _shown in part_rows(repaired_parts):
            second_keys.setdefault((group, key), 0)
            second_keys[(group, key)] += 1
        retained = 0
        for group, index, key, shown in first_rows:
            rejected = any(
                field == group or field == f"{group}.{index}" or field.startswith(f"{group}.{index}.")
                for field in rejected_fields
            )
            if not rejected:
                retained += 1
                available = second_keys.get((group, key), 0)
                if available:
                    second_keys[(group, key)] = available - 1
                else:
                    dropped.append(shown)
        flattened = retained > 0 and not part_rows(repaired_parts)
    repaired_record = _record_update(
        repaired_record,
        {
            "repair": {
                "attempted": True,
                "reasons": list(dict.fromkeys(codes)),
                "repair_dropped": dropped,
                "flattened": flattened,
            }
        },
    )
    if near_cue is not None:
        repaired_record = _record_update(repaired_record, {"cues": [*repaired_record.cues, near_cue]})
    return DraftLineResult(_published_record(repaired_record, second.published), (repaired_record,))
