"""Record construction shared by draft preparation and judging."""

from __future__ import annotations

from types import SimpleNamespace

from storygame.runtime.draft_cue_wiring import tentpole_for
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_pacing import SceneBaseline, npc_move_actor, progress_kind
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_reply import DraftReply
from storygame.runtime.engine_text import clarification_text, draft_name, fixed_actor_name, fixed_refusal_text
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for


def model_call(usable: bool, kind: str = "draft") -> dict[str, object]:
    return {"kind": kind, "usable": usable, "input_tokens": 0, "output_tokens": 0, "latency_ms": 0}


def record_update(record: PieceRecord, values: dict) -> PieceRecord:
    data = record.model_dump(mode="python")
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


def refusal(step: int, code: str, fields: list[str]) -> dict[str, object]:
    return {"step": step, "code": code, "fields": fields}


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
        "model_calls": context.draft_calls,
        "about_ids": about_ids,
        "changes": list(context.change_result.records),
        "additions": list(context.addition_result.records),
        "commitments": list(context.commitment_result.records),
        "discovery": context.discovery,
        "review": context.review,
        "deliveries": [context.reveal_id] if context.reveal_id is not None else [],
    }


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
            transition_cause=(
                "timer"
                if last_turn.deadline_event_ids
                else "forced"
                if state.current_scene_id != before.current_scene_id
                else "none"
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
        text=fallback_line(fallback_state, offered) if fallback else "",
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


def fixed_actor(state: RuntimeState, reply: DraftReply, thing_id: str) -> str | None:
    world = world_for(state.package, state.facts)
    moves = []
    for change in reply.changes:
        if change.op == "move" and bind_name(state, change.thing).entity_id == thing_id:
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
            bind_name(state, name).status == "bound" and bind_name(state, name).entity_id == thing_id
            for name in reply.attempt.relocates
        ):
            return None
    return state.package.world.protagonist_id


def fixed_candidates(state: RuntimeState, reply: DraftReply, fixed: set[str]) -> tuple[tuple[str, str], ...]:
    world = world_for(state.package, state.facts)
    state_changes = set()
    move_changes = set()
    for change in reply.changes:
        binding = bind_name(state, change.thing)
        if binding.status != "bound":
            continue
        if change.op == "state":
            state_changes.add(binding.entity_id)
        elif change.op == "move":
            move_changes.add(binding.entity_id)

    candidates = []
    for name in reply.attempt.relocates:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id in state_changes and binding.entity_id not in move_changes:
            continue
        candidates.append(name)
    candidates.extend(change.thing for change in reply.changes if change.op == "move")
    found = []
    for name in candidates:
        binding = bind_name(state, name)
        if (
            binding.status == "bound"
            and binding.entity_id not in {thing_id for thing_id, _actor_id in found}
            and world.fixed_in_view(binding.entity_id, state.package.world.protagonist_id, fixed)
        ):
            actor_id = fixed_actor(state, reply, binding.entity_id)
            if actor_id is not None:
                found.append((binding.entity_id, actor_id))
    return tuple(found)


def fixed_other_dropped(state: RuntimeState, reply: DraftReply, refused: set[str]) -> bool:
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


def fixed_stop(base, state, actors_and_names, other_dropped, raw, parsed, prose):
    world = world_for(state.package, state.facts)
    sentences = []
    for index, (actor_id, names) in enumerate(actors_and_names):
        rendered = tuple(draft_name(state, entity_id, world) for entity_id in names)
        sentences.append(
            fixed_refusal_text(
                state.package,
                rendered,
                other_dropped and index == len(actors_and_names) - 1,
                actor_name=fixed_actor_name(state, actor_id),
                group_verb=world.is_a(actor_id, "group"),
            )
        )
    return free_stop(base, stop="fixed", text=" ".join(sentences), raw=raw, parsed=parsed, prose=prose)
