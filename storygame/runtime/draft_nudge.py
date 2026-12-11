"""Draft-turn handling for authored pacing handoff nudges."""

from __future__ import annotations

from collections.abc import Mapping

from storygame.runtime.contracts import FactOperation, NarrationSegment, ResolvedTurnProposal
from storygame.runtime.cue_lifecycle import staged_cue_is_eligible
from storygame.runtime.facts import Fact
from storygame.runtime.validation import unconveyed_terms


def eligible_staged_deliveries(state, final_facts) -> dict[str, object]:
    """Return staged deliveries that pass the normal handoff eligibility filter."""

    deliveries = {
        delivery.fact_id: delivery
        for delivery in state.package.deliveries
        if delivery.fact_id in state.staged_handoff_fact_ids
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


def nudge_deliveries(state, final_facts, narration: str) -> Mapping[str, object] | None:
    """Choose the draft-only nudge path when every eligible delivery is authored for it."""

    deliveries = eligible_staged_deliveries(state, final_facts)
    if (
        not deliveries
        or any(delivery.nudge_text is None for delivery in deliveries.values())
        or not any(unconveyed_terms(delivery.must_convey, narration) for delivery in deliveries.values())
    ):
        return None
    return deliveries


def apply_nudges(proposal: ResolvedTurnProposal, state, deliveries: Mapping[str, object]) -> ResolvedTurnProposal:
    """Append each new authored pointer once and record its durable marker fact."""

    segments = list(proposal.segments)
    operations = list(proposal.operations)
    existing_texts = {segment.text for segment in segments}
    for delivery in deliveries.values():
        already_nudged = any(
            fact.predicate == "handoff_nudged"
            and fact.subject == delivery.fact_id
            and str(fact.value).lower() == "true"
            for fact in state.facts.asserted
        )
        if already_nudged:
            continue
        if delivery.nudge_text not in existing_texts:
            segments.append(NarrationSegment(kind="narration", text=delivery.nudge_text))
            existing_texts.add(delivery.nudge_text)
        operations.append(
            FactOperation(
                operation="assert",
                fact=Fact(predicate="handoff_nudged", subject=delivery.fact_id, value="true"),
            )
        )
    return proposal.model_copy(update={"segments": tuple(segments), "operations": tuple(operations)})
