"""Draft-turn handling for authored pacing handoff nudges."""

from __future__ import annotations

from collections.abc import Mapping

from storygame.runtime.contracts import FactOperation, NarrationSegment, ResolvedTurnProposal
from storygame.runtime.cue_lifecycle import staged_cue_is_eligible
from storygame.runtime.facts import Fact
from storygame.runtime.validation import unconveyed_terms

_NUDGE_TURN_PREDICATE = "handoff_nudge_turn"


def _early_nudge_window_open(state) -> bool:
    turns_since_entry = state.turn_index - state.scene_entered_at_turn
    window = next(window for window in state.package.pacing.scenes if window.scene_id == state.current_scene_id)
    return window.nudge_after_turns <= turns_since_entry < window.handoff_after_turns


def _nudge_candidate_fact_ids(state) -> tuple[tuple[str, ...], bool]:
    if state.staged_handoff_fact_ids:
        return state.staged_handoff_fact_ids, False
    if not _early_nudge_window_open(state):
        return (), False

    from storygame.runtime.engine import RuntimeEngine

    engine = RuntimeEngine(state, lambda _request: None)
    if engine._unresolved_incident() is not None or not engine._escalation_eligible():
        return (), True
    missing = engine._bridge_delivery_fact_ids()
    return missing or engine._bridge_missing_fact_ids(), True


def eligible_staged_deliveries(state, final_facts, fact_ids: tuple[str, ...] | None = None) -> dict[str, object]:
    """Return staged deliveries that pass the normal handoff eligibility filter."""

    staged_fact_ids = state.staged_handoff_fact_ids if fact_ids is None else fact_ids
    deliveries = {
        delivery.fact_id: delivery for delivery in state.package.deliveries if delivery.fact_id in staged_fact_ids
    }
    return {
        fact_id: delivery
        for fact_id, delivery in deliveries.items()
        if staged_cue_is_eligible(
            state,
            delivery,
            final_scene_id=state.current_scene_id,
            final_facts=final_facts,
            reveal_available=True,
            check_stage=False,
        )
    }


def _already_nudged(delivery, facts) -> bool:
    return any(
        fact.predicate == "handoff_nudged" and fact.subject == delivery.fact_id and str(fact.value).lower() == "true"
        for fact in facts.asserted
    )


def _nudge_was_added_on_previous_turn(state, facts) -> bool:
    previous_turn = state.turn_index - 1
    return any(
        fact.predicate == _NUDGE_TURN_PREDICATE and fact.subject == "story" and str(fact.value) == str(previous_turn)
        for fact in facts.asserted
    )


def nudge_delivery_for_turn(
    state,
    final_facts,
    narration: str | None = None,
    *,
    deliveries: Mapping[str, object] | None = None,
):
    """Pick the one staged delivery that may receive a draft-only nudge."""

    candidate_fact_ids, early_window = _nudge_candidate_fact_ids(state)
    if deliveries is None:
        deliveries = eligible_staged_deliveries(state, final_facts, candidate_fact_ids)
    if early_window:
        deliveries = {fact_id: delivery for fact_id, delivery in deliveries.items() if delivery.nudge_text is not None}
    if not deliveries or (not early_window and any(delivery.nudge_text is None for delivery in deliveries.values())):
        return None
    if narration is not None and not any(
        unconveyed_terms(delivery.must_convey, narration) for delivery in deliveries.values()
    ):
        return None
    if _nudge_was_added_on_previous_turn(state, final_facts):
        return None

    from storygame.runtime.engine import RuntimeEngine

    ranked_state = state.model_copy(update={"facts": final_facts})
    engine = RuntimeEngine(ranked_state, lambda _request: None)
    ranked = engine._ranked_cue_fact_ids()
    ordered_fact_ids = (*ranked, *candidate_fact_ids)
    seen: set[str] = set()
    for fact_id in ordered_fact_ids:
        if fact_id in seen:
            continue
        seen.add(fact_id)
        delivery = deliveries.get(fact_id)
        if delivery is None or _already_nudged(delivery, final_facts):
            continue
        if not engine._cue_reveal_available(fact_id):
            continue
        if narration is not None and not unconveyed_terms(delivery.must_convey, narration):
            continue
        return delivery
    return None


def nudge_deliveries(state, final_facts, narration: str) -> Mapping[str, object] | None:
    """Choose the draft-only nudge path for eligible deliveries the reply does not convey."""

    candidate_fact_ids, early_window = _nudge_candidate_fact_ids(state)
    deliveries = eligible_staged_deliveries(state, final_facts, candidate_fact_ids)
    if early_window:
        deliveries = {fact_id: delivery for fact_id, delivery in deliveries.items() if delivery.nudge_text is not None}
    if not deliveries:
        return None
    if not any(unconveyed_terms(delivery.must_convey, narration) for delivery in deliveries.values()):
        return None
    nudgeable_deliveries = {
        fact_id: delivery for fact_id, delivery in deliveries.items() if delivery.nudge_text is not None
    }
    delivery = nudge_delivery_for_turn(state, final_facts, narration, deliveries=nudgeable_deliveries)
    return {} if delivery is None else {delivery.fact_id: delivery}


def apply_nudges(proposal: ResolvedTurnProposal, state, deliveries: Mapping[str, object]) -> ResolvedTurnProposal:
    """Append the selected authored pointer once and record durable marker facts."""

    if not deliveries:
        return proposal

    segments = list(proposal.segments)
    operations = list(proposal.operations)
    existing_texts = {segment.text for segment in segments}
    added = False
    for delivery in deliveries.values():
        if _already_nudged(delivery, state.facts):
            continue
        if delivery.nudge_text not in existing_texts:
            segments.append(NarrationSegment(kind="narration", text=delivery.nudge_text))
            existing_texts.add(delivery.nudge_text)
        added = True
        operations.append(
            FactOperation(
                operation="assert",
                fact=Fact(predicate="handoff_nudged", subject=delivery.fact_id, value="true"),
            )
        )
    if added:
        operations.append(
            FactOperation(
                operation="assert",
                fact=Fact(predicate=_NUDGE_TURN_PREDICATE, subject="story", value=str(state.turn_index)),
            )
        )
    return proposal.model_copy(update={"segments": tuple(segments), "operations": tuple(operations)})
