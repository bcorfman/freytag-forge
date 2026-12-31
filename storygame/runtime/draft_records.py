"""Record construction shared by draft preparation and judging."""

from __future__ import annotations

from types import SimpleNamespace

from storygame.runtime.draft_cue_wiring import tentpole_for
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_pacing import SceneBaseline, npc_move_actor, progress_kind
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_repair import missing_player_named_name
from storygame.runtime.draft_reply import DraftReply
from storygame.runtime.engine_text import clarification_text
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for


def model_call(usable: bool, kind: str = "draft") -> dict[str, object]:
    return {"kind": kind, "usable": usable, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}


def record_update(record: PieceRecord, values: dict) -> PieceRecord:
    data = record.model_dump(mode="python")
    data["draft_prose_published"] = record.draft_prose_published
    data.update(values)
    return PieceRecord.model_validate(data)


def go_back_fields(record: PieceRecord) -> dict:
    """Clear every derived field that would make a held warning count."""
    discovery = None if record.discovery is None else record.discovery.model_copy(update={"granted": False})
    return {
        "progress": False,
        "progress_kind": None,
        "npc_move": False,
        "npc_move_actor": None,
        "pressure_event": False,
        "tentpole_fired": None,
        "deliveries": [],
        "discovery": discovery,
    }


def refusal(step: int, code: str, fields: list[str], *, term: str | None = None) -> dict[str, object]:
    return {"step": step, "code": code, "fields": fields, **({"term": term} if term is not None else {})}


def facts(state: RuntimeState):
    return set(state.facts.asserted)


def committed_reply_fields(context, state: RuntimeState) -> dict:
    about_ids = []
    for name in context.reply.attempt.about:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id not in about_ids:
            about_ids.append(binding.entity_id)
    return {
        "raw_replies": [context.raw] + ([context.review_raw] if context.review_raw is not None else []),
        "parsed_reply": context.parsed,
        "draft_prose": context.reply.prose,
        "draft_prose_published": context.base.get("_draft_prose_published", True),
        "model_calls": context.draft_calls,
        "about_ids": about_ids,
        "changes": list(context.change_result.records),
        "dropped_moves": list(context.change_result.dropped_moves),
        "dropped_changes": list(context.change_result.dropped_changes),
        "additions": list(context.addition_result.records),
        "commitments": list(context.commitment_result.records),
        "discovery": context.discovery,
        "review": context.review,
        "refusals": context.dropped_addition_refusals,
        "deliveries": [context.reveal_id] if context.reveal_id is not None else [],
        "denied_additions": context.denied_additions,
    }


def _timer_transition(before, state: RuntimeState, last_turn) -> bool:
    visit_length = state.turn_index - before.scene_entered_at_turn
    if visit_length <= 0:
        return False
    visit_records = state.turn_records[-visit_length:]
    if not visit_records or last_turn.transition_id is None:
        return False

    transition = next(item for item in state.package.pacing.transitions if item.id == last_turn.transition_id)

    transition_fact_ids = {trigger.fact_id for trigger in transition.triggers}
    fired_beats = {
        event.id: event
        for event in state.package.pacing.events
        if event.scene_id == before.current_scene_id
        and event.id in state.fired_event_ids
        and event.at_turn <= visit_length
    }
    beat_fact_ids = {effect.fact_id for event in fired_beats.values() for effect in event.effects}

    true_facts = {fact.predicate for fact in state.facts.asserted if str(fact.value).lower() == "true"}
    route_events = tuple(
        event
        for event in (*state.package.storylet_routes.bridge_events, *state.package.storylet_routes.resolution_events)
        if event.scene_id == before.current_scene_id and event.id in state.fired_event_ids
    )
    for event in route_events:
        operation_fact_ids = {operation.fact_id for operation in event.operations}
        if not operation_fact_ids & transition_fact_ids:
            continue
        activation_facts = set(event.activation.all_facts_true) | set(event.activation.any_of)
        pacing_activation_facts = activation_facts & beat_fact_ids
        if not pacing_activation_facts:
            continue
        if not event.activation.is_satisfied(true_facts - pacing_activation_facts):
            return True
    return False


def committed_state_fields(before, state: RuntimeState, finished) -> dict:
    before_facts = set(before.facts.asserted)
    after_facts = facts(state)
    added = sorted(after_facts - before_facts, key=lambda item: item.key)
    removed = sorted(before_facts - after_facts, key=lambda item: item.key)
    last_turn = state.turn_records[-1]
    values = {
        "turn_after": before.turn_index + 1,
        "outcome": "committed",
        "line_restored": False,
        "text": finished.narration,
        "committed_facts": list(last_turn.fact_keys),
        "facts_added": [item.model_dump(mode="json") for item in added],
        "facts_removed": [item.model_dump(mode="json") for item in removed],
        "pressure_event": state.last_turn_delivery.complication_text is not None,
        "story_complete": state.story_complete,
    }
    values.update(
        dict(
            tentpole_fired=tentpole_for(state.package, [item.model_dump(mode="json") for item in added]),
            pressure_source=("authored_beat" if state.last_turn_delivery.complication_text is not None else None),
            # A scene move is timer-driven when a deadline backstop fired or a visit pacing beat completed its bridge.
            transition_cause=(
                "none"
                if state.current_scene_id == before.current_scene_id
                else "timer"
                if last_turn.deadline_event_ids or _timer_transition(before, state, last_turn)
                else "earned"
            ),
            ending_latched=state.story_complete,
        )
    )
    return values


def pacing_fields(record: PieceRecord, earlier, baseline: SceneBaseline) -> dict:
    kind = progress_kind(record, earlier, baseline)
    actor = npc_move_actor(record, baseline)
    return {"progress_kind": kind, "progress": kind is not None, "npc_move_actor": actor, "npc_move": actor is not None}


def finish_refusal(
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
    missing_name = next(
        (
            name
            for item in refusals
            if item.get("code") in {"player_named_creation", "name_not_available"}
            for name in [missing_player_named_name(parsed, base.get("command", ""), item, state=fallback_state)]
            if name is not None
        ),
        None,
    )
    values = {key: value for key, value in base.items() if not key.startswith("_")}
    values.update(
        stop=stop,
        rejected=stop == "piece_failure",
        line_restored=line_restored,
        outcome="rejected" if stop == "piece_failure" else "noncommitted",
        refusals=list(refusals),
        raw_replies=list(raw_replies),
        parsed_reply=parsed,
        draft_prose=prose,
        model_calls=model_calls if model_calls is not None else [model_call(usable)],
        discovery=discovery,
        review=review,
        fallback=fallback,
        text=fallback_line(fallback_state, offered, missing_name=missing_name, command=base.get("command"))
        if fallback
        else "",
        stopped_by_call_limit=stopped_by_call_limit,
    )
    return PieceRecord(**values)


def free_stop(base: dict, *, stop: str, text: str, raw: str, parsed: dict, prose: str) -> PieceRecord:
    values = {key: value for key, value in base.items() if not key.startswith("_")}
    values.update(
        stop=stop,
        outcome="noncommitted",
        rejected=False,
        line_restored=False,
        text=text,
        raw_replies=[raw],
        parsed_reply=parsed,
        draft_prose=prose,
        model_calls=[model_call(True)],
        changes=[],
    )
    return PieceRecord(**values)


def clarification_stop(base, options, raw, parsed, prose):
    question = clarification_text(SimpleNamespace(options=tuple(options)))
    return free_stop(base, stop="clarification", text=question, raw=raw, parsed=parsed, prose=prose)


def clarify_failure(base, raw, parsed, prose, code, fields):
    return finish_refusal(
        base,
        stop="piece_failure",
        refusals=[refusal(5, code, fields)],
        raw_replies=[raw],
        parsed=parsed,
        prose=prose,
        usable=True,
    )


def fixed_ids(state: RuntimeState) -> set[str]:
    return {item.id for item in state.package.world.items if item.fixed}


def fixed_candidates(
    state: RuntimeState, reply: DraftReply, fixed: set[str], told: frozenset[str] = frozenset()
) -> tuple[str, ...]:
    world = world_for(state.package, state.facts)
    state_changes = set()
    move_changes = set()
    for change in reply.changes:
        binding = bind_name(state, change.thing)
        if binding.status != "bound":
            continue
        if change.op == "state":
            state_changes.add(binding.entity_id)
        elif change.op == "place":
            move_changes.add(binding.entity_id)

    candidates = []
    for name in reply.attempt.relocates:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id in state_changes and binding.entity_id not in move_changes:
            continue
        if binding.status == "bound" and binding.entity_id in told and binding.entity_id not in move_changes:
            continue
        candidates.append(name)
    candidates.extend(change.thing for change in reply.changes if change.op == "place")
    found = []
    for name in candidates:
        binding = bind_name(state, name)
        if (
            binding.status == "bound"
            and binding.entity_id not in found
            and world.fixed_in_view(binding.entity_id, state.package.world.protagonist_id, fixed)
        ):
            found.append(binding.entity_id)
    return tuple(found)


def fixed_refusal_fields(state: RuntimeState, reply: DraftReply, candidates: set[str]) -> list[str]:
    fields = []
    for index, name in enumerate(reply.attempt.relocates):
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id in candidates:
            fields.append(f"attempt.relocates.{index}")
    for index, change in enumerate(reply.changes):
        binding = bind_name(state, change.thing)
        if change.op == "place" and binding.status == "bound" and binding.entity_id in candidates:
            fields.append(f"changes.{index}")
    return fields


def fixed_told_ids(state: RuntimeState, parsed: dict, refusals) -> frozenset[str]:
    attempt = parsed.get("attempt", {})
    relocates = attempt.get("relocates", []) if isinstance(attempt, dict) else []
    changes = parsed.get("changes", [])
    ids = set()
    for refusal_item in refusals:
        refusal_code = refusal_item.get("code") if isinstance(refusal_item, dict) else refusal_item.code
        if refusal_code != "fixed_in_place":
            continue
        fields = refusal_item.get("fields", []) if isinstance(refusal_item, dict) else refusal_item.fields
        for field in fields:
            parts = field.split(".")
            if parts[:2] == ["attempt", "relocates"] and len(parts) == 3:
                collection, index_text = "relocates", parts[2]
            elif parts[:1] == ["changes"] and len(parts) == 2:
                collection, index_text = "changes", parts[1]
            else:
                continue
            try:
                index = int(index_text)
            except ValueError:
                continue
            if index < 0:
                continue
            if collection == "relocates" and index < len(relocates):
                name = relocates[index]
            elif collection == "changes" and index < len(changes):
                change = changes[index]
                name = change.get("thing") if isinstance(change, dict) else None
            else:
                continue
            if isinstance(name, str):
                binding = bind_name(state, name)
                if binding.status == "bound":
                    ids.add(binding.entity_id)
    return frozenset(ids)


def operated_fixed_ids(state: RuntimeState, parsed: dict) -> frozenset[str]:
    attempt = parsed.get("attempt", {})
    relocates = attempt.get("relocates", []) if isinstance(attempt, dict) else []
    changes = parsed.get("changes", [])
    state_changes = set()
    move_changes = set()
    fixed = fixed_ids(state)
    for change in changes:
        if not isinstance(change, dict):
            continue
        binding = bind_name(state, change.get("thing"))
        if change.get("op") == "state":
            state_changes.add(binding.entity_id)
        elif change.get("op") in {"move", "place"}:
            move_changes.add(binding.entity_id)

    operated = set()
    for name in relocates:
        binding = bind_name(state, name)
        if binding.entity_id in fixed and binding.entity_id in state_changes and binding.entity_id not in move_changes:
            operated.add(binding.entity_id)
    return frozenset(operated)
