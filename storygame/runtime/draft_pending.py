"""Durable warning decisions for reviewed draft candidates."""

from __future__ import annotations

from storygame.runtime.contracts import ResolvedTurnProposal
from storygame.runtime.draft_detour import is_off_route
from storygame.runtime.draft_history import replace_last_record
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_records import (
    committed_reply_fields,
    committed_state_fields,
    go_back_fields,
    pacing_fields,
    record_update,
)
from storygame.runtime.draft_threads import apply_thread_effects, sent_closing_thread_ids
from storygame.runtime.draft_types import DraftLineResult
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.engine_text import fixed_article_name, protagonist_name
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import TurnKnowledgeContext
from storygame.runtime.state import RuntimeSnapshot, RuntimeState, RuntimeStateError
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids
from storygame.runtime.world_model import display_name, world_for


def _scene(package, scene_id):
    return next(item.metadata for item in package.scenes if item.metadata.scene_id == scene_id)


def _route_remained(state: RuntimeState) -> bool:
    ending = state.package.storylet_routes.sole_ending_scene_id
    validator = ProgressionValidator(state.package)
    available = unavailable_entity_ids(state.package, state.facts)
    paths = [(state.current_scene_id, {state.current_scene_id})]
    while paths:
        scene_id, seen = paths.pop()
        if scene_id == ending:
            return True
        for transition in state.package.pacing.transitions:
            if transition.source_scene_id != scene_id or transition.target_scene_id in seen:
                continue
            if all(
                dependency not in available
                or any(fallback not in available for fallback in validator._fallbacks(dependency))
                for dependency in transition.required_dependencies
            ):
                paths.append((transition.target_scene_id, {*seen, transition.target_scene_id}))
    return False


def _warning_parts(before, candidate, changes):
    old_unavailable = unavailable_entity_ids(candidate.package, before.facts)
    new_unavailable = unavailable_entity_ids(candidate.package, candidate.facts) - old_unavailable
    protected = set(candidate.package.world.protected_entities)
    protected_ids = [item for item in protected if item in new_unavailable]
    protected_ids.sort(
        key=lambda item: next((index for index, change in enumerate(changes) if change["thing"] == item), 0)
    )
    validator = ProgressionValidator(candidate.package)
    old_needs = set(validator.unsatisfied_dependencies(candidate.current_scene_id, before.facts))
    new_needs = set(validator.unsatisfied_dependencies(candidate.current_scene_id, candidate.facts))
    dependency_ids = sorted(new_needs - old_needs)
    threatened = list(dict.fromkeys([*protected_ids, *dependency_ids]))
    sources = []
    if protected_ids:
        sources.append("protected_list")
    if dependency_ids:
        sources.append("dependency")
    by = next((change["by"] for change in changes if change["thing"] in threatened), None)
    return sources, threatened, by, dependency_ids


def _warning_text(candidate, threatened, by_entity, route_remained, dependency_lost):
    world = world_for(candidate.package, candidate.facts)
    protagonist = protagonist_name(candidate.package)
    lines = []
    for entity_id in threatened:
        status = world.status(entity_id)
        outcome = "badly hurt" if status == "incapacitated" else "gone for good" if status == "destroyed" else "lost"
        name = display_name(candidate.package, candidate.facts, world, entity_id)
        subject = (
            name if world.is_a(entity_id, "character") or world.is_a(entity_id, "group") else fixed_article_name(name)
        )
        prefix = (
            f"If {protagonist} does this"
            if by_entity.get(entity_id) == candidate.package.world.protagonist_id
            else "If this happens"
        )
        lines.append(f"{prefix}, {subject} will be {outcome}.")
    if dependency_lost:
        current = _scene(candidate.package, candidate.current_scene_id)
        current_transitions = [
            item for item in candidate.package.pacing.transitions if item.source_scene_id == current.scene_id
        ]
        if any(set(item.required_dependencies) & set(dependency_lost) for item in current_transitions):
            lines.append(f"This goal depends on it: {current.objective}")
        else:
            lines.append(f"Something {protagonist} will need later depends on it.")
    if not route_remained:
        lines.append("The story as planned would end here.")
    lines.append("Continue, or go back?")
    return " ".join(lines)


def prepare_draft_warning(context, starting, proposal, canonical_event_id, staged_cue_fact_id, staged_cue_stage):
    source = context.prepared.source_state
    changes = list(context.change_result.records)
    sources, threatened, by, dependency_ids = _warning_parts(source, starting, changes)
    by_entity = {change["thing"]: change["by"] for change in changes}
    route = _route_remained(starting)
    text = _warning_text(starting, threatened, by_entity, route, dependency_ids)
    values = {key: value for key, value in context.base.items() if not key.startswith("_")}
    values.update(
        stop="warning",
        outcome="noncommitted",
        turn_after=context.base["turn_before"] + 1,
        line_restored=False,
        rejected=False,
        text=text,
        game_break={"sources": sources, "threatened_ids": threatened},
        warning={"sources": sources, "threatened_ids": threatened, "by": by, "route_remained": route, "choice": None},
        **committed_reply_fields(context, source),
    )
    if values.get("detour") is not None and (context.reply.detour is not None or context.reply.detour_bad_format):
        values["detour"] = {"id": None, "event": "refused", "code": "detour_warned"}
    record = PieceRecord(**values)
    charged = record_update(
        record,
        {
            "outcome": "committed",
            "turn_after": record.turn_before + 1,
            "warning": {**record.warning.model_dump(), "choice": "continue"},
        },
    )
    values.update(pacing_fields(charged, context.earlier, context.base["_baseline"]))
    record = PieceRecord(**values)
    state_dump = starting.snapshot().model_dump(mode="json", exclude={"draft_log"})
    source_dump = context.before.model_dump(mode="json", exclude={"draft_log"})
    source.pending_draft = {
        "before": source_dump,
        "candidate": state_dump,
        "proposal": proposal.model_dump(mode="json"),
        "canonical_event_id": canonical_event_id,
        "staged_cue_fact_id": staged_cue_fact_id,
        "staged_cue_stage": staged_cue_stage,
        "knowledge_projection": context.resolver_projection.model_dump(mode="json"),
        "record": record.model_dump(mode="json"),
        "route_remained": route,
        "sent_closing_thread_ids": sent_closing_thread_ids(context.earlier),
    }
    starting.restore_snapshot(starting.snapshot())
    return DraftLineResult(text, (record,))


def update_pending_draft_record(state: RuntimeState, record: PieceRecord) -> None:
    if state.pending_draft is not None:
        state.pending_draft["record"] = record.model_dump(mode="json")


def _finish_record(state, pending, candidate, finished, choice):
    held = PieceRecord.model_validate(pending["record"])
    before = RuntimeSnapshot.model_validate(pending["before"])
    values = held.model_dump(mode="python")
    was_off_route = is_off_route(state)
    if not pending["route_remained"]:
        state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    values.update(
        **committed_state_fields(before, state, finished),
        warning={**values["warning"], "choice": choice},
    )
    if not pending["route_remained"]:
        values["off_route"] = True
        if not was_off_route:
            values["text"] += (
                "\n\nThe story as planned can no longer finish. "
                f"{protagonist_name(state.package)} can keep going, with no set goal."
            )
    return PieceRecord.model_validate(values)


def resolve_draft_warning(state: RuntimeState, decision: str) -> DraftLineResult:
    pending = state.pending_draft
    if pending is None or decision not in {"continue", "go_back"}:
        raise RuntimeStateError("there is no pending draft warning")
    saved_log = state.draft_log
    if decision == "go_back":
        state.restore_snapshot(RuntimeSnapshot.model_validate(pending["before"]))
        state.pending_draft = None
        held = PieceRecord.model_validate(pending["record"])
        text = f"{protagonist_name(state.package)} holds back, and that is not done."
        record = record_update(
            held,
            {
                **go_back_fields(held),
                "outcome": "noncommitted",
                "text": text,
                "warning": {**held.warning.model_dump(), "choice": "go_back"},
                "turn_after": held.turn_before,
            },
        )
        state.draft_log = replace_last_record(saved_log, record)
        return DraftLineResult(text, (record,))
    state.restore_snapshot(RuntimeSnapshot.model_validate(pending["candidate"]))
    state.pending_draft = None
    proposal = ResolvedTurnProposal.model_validate(pending["proposal"])
    engine = RuntimeEngine(state, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = TurnKnowledgeContext.model_validate(pending["knowledge_projection"])
    finished = engine._complete_accepted_turn(
        proposal,
        before=RuntimeSnapshot.model_validate(pending["before"]),
        canonical_event_id=pending["canonical_event_id"],
        staged_cue_fact_id=pending["staged_cue_fact_id"],
        staged_cue_stage=pending["staged_cue_stage"],
    )
    record = _finish_record(state, pending, state, finished, "continue")
    record = apply_thread_effects(state, record, set(pending.get("sent_closing_thread_ids", ())))
    if any(event.event == "paid_off" for event in record.thread_events) and not record.progress:
        record = record_update(record, {"progress": True, "progress_kind": "thread"})
    state.draft_log = replace_last_record(saved_log, record)
    return DraftLineResult(record.text, (record,))
