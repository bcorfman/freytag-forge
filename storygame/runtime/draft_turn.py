"""Atomic, prose-only draft turn transactions."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from types import SimpleNamespace

from storygame.runtime.command_split import split_command
from storygame.runtime.draft_cue_wiring import build_draft_cue
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_near_miss import near_miss_entity, near_miss_lines
from storygame.runtime.draft_pacing import SceneBaseline, quiet_count, stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_repair import MAX_LINE_CALLS, repair_payload
from storygame.runtime.draft_reply import DraftReply, ReplyRefused, parse_draft_reply, parse_review_reply
from storygame.runtime.draft_request import build_draft_payload, offered_opportunities
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.engine_text import (
    clarification_text,
    fixed_actor_name,
    fixed_article_name,
    fixed_refusal_text,
)
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState, RuntimeStateError, TurnDelivery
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


@dataclass(frozen=True)
class PreparedPiece:
    piece: str
    state: RuntimeState
    before: object
    base: dict
    request: DraftRequest
    projection: object
    source_state: RuntimeState


@dataclass(frozen=True)
class PendingReview:
    prepared: PreparedPiece
    raw: str
    request: DraftRequest
    draft_calls: list[dict[str, object]]
    earlier: Sequence[PieceRecord]
    transport_result: PieceRecord
    reply: DraftReply
    parsed: dict
    starting: RuntimeState
    before: object
    base: dict
    change_records: list[dict]
    proposal: object
    reveal_id: str
    delivery_text: str
    resolver_projection: object
    discovery: dict
    review: dict
    context: object = None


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


def _prepare_piece(
    state: RuntimeState,
    line: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
) -> PreparedPiece:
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
    setup_engine = RuntimeEngine(setup_state, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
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
    return PreparedPiece(piece, setup_state, before, base, request, setup_engine.last_projection, state)


def _judge_piece(
    prepared: PreparedPiece,
    raw: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    draft_calls: list[dict[str, object]] | None = None,
) -> DraftLineResult | PendingReview:
    from storygame.runtime.draft_judge import judge_draft

    return judge_draft(
        prepared,
        raw,
        runtime_engine=RuntimeEngine,
        earlier=earlier,
        draft_calls=draft_calls,
    )


def _call_limit_result(state: RuntimeState, prepared: PreparedPiece) -> DraftLineResult:
    base = deepcopy(prepared.base)
    base["cues"] = []
    record = _finish_refusal(base, stop="piece_failure", usable=False, model_calls=[], stopped_by_call_limit=True)
    record = _record_update(record, {"text": fallback_line(state, tuple(record.offered.values()), not_done=True)})
    return DraftLineResult(record.text, (record,))


def _transport_result(prepared: PreparedPiece) -> DraftLineResult:
    record = _finish_refusal(
        deepcopy(prepared.base),
        stop="infrastructure",
        raw_replies=(),
        usable=False,
        line_restored=True,
    )
    return DraftLineResult("", (record,))


def _review_call_limit_result(pending: PendingReview) -> DraftLineResult:
    reply = parse_draft_reply(pending.raw, opportunity_handles=pending.prepared.request.handles)
    record = _finish_refusal(
        deepcopy(pending.prepared.base),
        stop="piece_failure",
        raw_replies=[pending.raw],
        parsed=_json_reply(reply, pending.raw),
        prose=reply.prose,
        usable=True,
        model_calls=pending.draft_calls,
        discovery={"requested": reply.discovery, "verdict": None, "granted": False},
        stopped_by_call_limit=True,
    )
    text = fallback_line(pending.prepared.source_state, tuple(record.offered.values()), not_done=True)
    return DraftLineResult(text, (_record_update(record, {"text": text}),))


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
    return _apply_one(
        state,
        line,
        model,
        earlier=earlier,
        line_index=line_index,
        repair_used=repair_used,
        calls_used=calls_used,
    )


def _apply_one(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    repair_used: bool = False,
    calls_used: int = 0,
) -> DraftLineResult:
    prepared = _prepare_piece(state, line, earlier=earlier, line_index=line_index)
    if calls_used >= MAX_LINE_CALLS:
        return _call_limit_result(state, prepared)
    first_request = prepared.request
    try:
        first_raw = model(first_request)
    except DraftTransportError:
        return _transport_result(prepared)
    first = _judge_piece(prepared, first_raw, earlier=earlier, draft_calls=[_model_call(True)])
    pending = first if isinstance(first, PendingReview) else None
    first = _finish_first_review(first, model, calls_used)
    if isinstance(first, PendingReview):
        return first.transport_result
    record = first.records[-1]
    if _no_repair(record, repair_used):
        return DraftLineResult(_published_result(first), first.records)
    if calls_used + len(record.model_calls) >= MAX_LINE_CALLS:
        return _line_limit_after_repair(state, record, first)
    if "review_unusable" in {item.code for item in record.refusals}:
        return _retry_unusable_review(pending, record, model)
    return _repair_once(prepared, record, first_request, model, earlier, line_index, calls_used)


def _finish_first_review(result, model, calls_used):
    if not isinstance(result, PendingReview):
        return result
    if calls_used + 2 > MAX_LINE_CALLS:
        return _review_call_limit_result(result)
    try:
        raw = model(result.request)
    except DraftTransportError:
        return DraftLineResult("", (result.transport_result,))
    from storygame.runtime.draft_judge import finish_review

    return finish_review(result, raw, runtime_engine=RuntimeEngine)


def _no_repair(record, repair_used):
    codes = {item.code for item in record.refusals}
    return repair_used or record.stop != "piece_failure" or bool(codes & {"review_not_built", "warning_not_built"})


def _line_limit_after_repair(state, record, result):
    limited = _record_update(
        record,
        {
            "text": fallback_line(state, tuple(record.offered.values()), not_done=True),
            "fallback": True,
            "stopped_by_call_limit": True,
        },
    )
    return DraftLineResult(limited.text, (limited,))


def _retry_unusable_review(pending, record, model):
    try:
        raw = model(pending.request)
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
                "repair": {"attempted": True, "reasons": ["review_unusable"], "repair_dropped": [], "flattened": False},
            },
        )
        return DraftLineResult("", (failed,))
    from storygame.runtime.draft_judge import finish_review

    retried = finish_review(pending, raw, runtime_engine=RuntimeEngine)
    retry_calls = retried.records[-1].model_calls[1:]
    retried_record = _record_update(
        retried.records[-1],
        {
            "raw_replies": [record.raw_replies[0], record.raw_replies[-1], raw],
            "refusals": [item for item in retried.records[-1].refusals if item.code != "review_unusable"],
            "model_calls": [*record.model_calls, *retry_calls],
            "repair": {"attempted": True, "reasons": ["review_unusable"], "repair_dropped": [], "flattened": False},
        },
    )
    return DraftLineResult(
        retried_record.text
        if retried_record.stop == "piece_failure"
        else _published_record(retried_record, retried.published),
        (retried_record,),
    )


def _repair_once(prepared, record, first_request, model, earlier, line_index, calls_used):
    near_lines, near_cue = _near_miss(prepared, record, earlier, line_index)
    payload = repair_payload(
        first_request.payload,
        previous_reply=record.raw_replies[0] if record.raw_replies else "",
        refusals=[item.model_dump(mode="json") for item in record.refusals],
        near_miss=near_lines,
        state=prepared.state,
        first_reply=record.parsed_reply,
        offered_ids=tuple(record.offered.values()),
        earlier=earlier,
        record=record,
    )
    repair_request = DraftRequest("draft", 1, _repair_problems(payload, record, prepared), first_request.handles)
    try:
        raw = model(repair_request)
    except DraftTransportError:
        return DraftLineResult("", (_repair_transport(record),))
    denied = _repeated_denied_discovery(record, raw, first_request, near_cue)
    if denied is not None:
        return denied
    second = _judge_piece(prepared, raw, earlier=earlier, draft_calls=[_model_call(True)])
    if isinstance(second, PendingReview):
        if calls_used + len(record.model_calls) + 2 > MAX_LINE_CALLS:
            second = _review_call_limit_result(second)
        else:
            second = _finish_first_review(second, model, calls_used + len(record.model_calls))
    if isinstance(second, PendingReview):
        return second.transport_result
    return _merge_repair(record, second.records[-1], second.published, near_cue)


def _near_miss(prepared, record, earlier, line_index):
    lines, cue = [], None
    if "discovery_denied" not in {item.code for item in record.refusals} or record.discovery is None:
        return lines, cue
    reveal_id = record.offered.get(record.discovery.requested)
    if reveal_id is None:
        return lines, cue
    entity_id = near_miss_entity(prepared.state, reveal_id, earlier, line_index)
    lines = near_miss_lines("")[:2]
    if entity_id is None:
        return lines, cue
    world = world_for(prepared.state.package, prepared.state.facts)
    shown = (
        fixed_actor_name(prepared.state, entity_id, capitalize=False)
        if world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
        else fixed_article_name(display_name(prepared.state.package, prepared.state.facts, world, entity_id))
    )
    return [*lines, near_miss_lines(shown)[2]], {
        "kind": "near_miss",
        "opportunity_id": reveal_id,
        "entity_id": entity_id,
    }


def _repair_problems(payload, record, prepared):
    if record.review is None:
        return payload
    problems = payload["repair"]["problems"]
    review_handles = {f"f{index}": fact.id for index, fact in enumerate(prepared.projection.committed_knowledge, 1)}
    parsed_review = parse_review_reply(record.raw_replies[-1], fact_handles=review_handles)
    fact_text = {f"f{index}": fact.statement for index, fact in enumerate(prepared.projection.committed_knowledge, 1)}
    prose = record.draft_prose or ""
    for conflict in parsed_review.conflicts:
        if conflict.uncertain:
            continue
        problems.append(
            {
                "field": "prose",
                "problem": "The draft goes against an established fact."
                if conflict.caused_by == "draft"
                else "The command goes against an established fact. Show the attempt failing or only partly working.",
                "fact": fact_text.get(conflict.fact, conflict.fact),
                **(
                    {"draft_words": conflict.draft_words}
                    if conflict.draft_words and conflict.draft_words in prose
                    else {}
                ),
            }
        )
    payload["repair"]["problems"] = problems
    return payload


def _repair_transport(record):
    return _record_update(
        record,
        {
            "outcome": "noncommitted",
            "stop": "infrastructure",
            "rejected": False,
            "line_restored": True,
            "fallback": False,
            "text": "",
            "raw_replies": [*record.raw_replies],
            "model_calls": [*record.model_calls, _model_call(False, "draft")],
            "repair": {
                "attempted": True,
                "reasons": list(dict.fromkeys(item.code for item in record.refusals)),
                "repair_dropped": [],
                "flattened": False,
            },
        },
    )


def _repeated_denied_discovery(record, raw, request, cue):
    if record.discovery is None or "discovery_denied" not in {item.code for item in record.refusals}:
        return None
    try:
        parsed = parse_draft_reply(raw, opportunity_handles=request.handles)
    except ReplyRefused:
        return None
    if parsed.discovery != record.discovery.requested:
        return None
    denied = _record_update(
        record,
        {
            "raw_replies": [*record.raw_replies, raw],
            "parsed_reply": _json_reply(parsed, raw),
            "draft_prose": parsed.prose,
            "refusals": [*record.refusals, _refusal(8, "discovery_denied_before", ["discovery"])],
            "model_calls": [*record.model_calls, _model_call(True)],
            "repair": {
                "attempted": True,
                "reasons": list(dict.fromkeys(item.code for item in record.refusals)),
                "repair_dropped": [],
                "flattened": False,
            },
            **({"cues": [*record.cues, cue]} if cue is not None else {}),
        },
    )
    return DraftLineResult(denied.text, (denied,))


def _merge_repair(record, repaired, published, near_cue):
    reasons = list(dict.fromkeys(item.code for item in record.refusals))
    merged = _record_update(
        repaired,
        {
            "raw_replies": [*record.raw_replies, *repaired.raw_replies],
            "refusals": [*record.refusals, *repaired.refusals],
            "model_calls": [*record.model_calls, *repaired.model_calls],
            "repair": {"attempted": True, "reasons": reasons, "repair_dropped": [], "flattened": False},
        },
    )
    if merged.discovery is None and record.discovery is not None:
        merged = _record_update(merged, {"discovery": record.discovery})
    if merged.review is None and record.review is not None:
        merged = _record_update(merged, {"review": record.review})
    dropped, flattened = _repair_diff(record, merged)
    merged = _record_update(
        merged, {"repair": {"attempted": True, "reasons": reasons, "repair_dropped": dropped, "flattened": flattened}}
    )
    if near_cue is not None:
        merged = _record_update(merged, {"cues": [*merged.cues, near_cue]})
    return DraftLineResult(_published_record(merged, published), (merged,))


def _repair_diff(record, repaired):
    first = record.parsed_reply if isinstance(record.parsed_reply, dict) else None
    second = repaired.parsed_reply if isinstance(repaired.parsed_reply, dict) else None
    if first is None or second is None:
        return [], False
    rejected = {field for item in record.refusals for field in item.fields}

    def rows(reply):
        return (
            [
                ("additions", i, str(item.get("name", "")).casefold(), str(item.get("name", "")))
                for i, item in enumerate(reply.get("additions", []))
            ]
            + [
                (
                    "changes",
                    i,
                    f"{item.get('op', '')}:{str(item.get('thing', '')).casefold()}",
                    str(item.get("thing", "")),
                )
                for i, item in enumerate(reply.get("changes", []))
            ]
            + [("commitments", i, "commitment", "commitment") for i, _item in enumerate(reply.get("commitments", []))]
            + ([("discovery", 0, "discovery", "discovery")] if reply.get("discovery") is not None else [])
        )

    available = {}
    for group, _index, key, _shown in rows(second):
        available[(group, key)] = available.get((group, key), 0) + 1
    dropped, retained = [], 0
    for group, index, key, shown in rows(first):
        rejected_row = any(
            field == group or field == f"{group}.{index}" or field.startswith(f"{group}.{index}.") for field in rejected
        )
        if not rejected_row:
            retained += 1
            if available.get((group, key), 0):
                available[(group, key)] -= 1
            else:
                dropped.append(shown)
    return dropped, retained > 0 and not rows(second)
