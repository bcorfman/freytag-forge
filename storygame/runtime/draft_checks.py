"""Story-agnostic engine checks for draft-turn transactions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from storygame.runtime.draft_names import NameBinding, bind_name
from storygame.runtime.draft_reply import Change, DraftReply
from storygame.runtime.facts import Fact
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids


def review_reasons(
    reply: DraftReply,
    after,
    records: Sequence[Mapping[str, object]],
) -> list[str]:
    """Return all review triggers in the public, stable order."""
    reasons: list[str] = []
    if reply.discovery is not None:
        reasons.append("discovery")
    return reasons


def protected_harm_refusals(
    before, after, changes: Sequence[Change], *, refs: Mapping[str, str] | None = None
) -> list[dict[str, object]]:
    """Return step-9 refusals for newly unavailable protected entities."""
    refs = {} if refs is None else refs
    newly_unavailable = unavailable_entity_ids(after.package, after.facts) - unavailable_entity_ids(
        after.package, before.facts
    )
    protected = set(after.package.world.protected_entities)
    protagonist = after.package.world.protagonist_id
    refusals = []
    for index, change in enumerate(changes):
        if change.op not in {"damage", "state"}:
            continue
        binding = bind_name(after, change.thing, refs=refs)
        actor = bind_name(after, change.by, refs=refs)
        if binding.status == "new_ref":
            binding = NameBinding("bound", entity_id=refs.get(binding.ref))
        if actor.status == "new_ref":
            actor = NameBinding("bound", entity_id=refs.get(actor.ref))
        if (
            binding.status == "bound"
            and actor.status == "bound"
            and actor.entity_id != protagonist
            and binding.entity_id in protected & newly_unavailable
        ):
            refusals.append({"step": 9, "code": "protected_harm_not_by_player", "fields": [f"changes.{index}"]})
    return refusals


def warning_needed(before, after, records: Sequence[Mapping[str, object]]) -> bool:
    """Whether the accepted reviewed transaction needs the not-yet-built warning."""
    newly_unavailable = unavailable_entity_ids(after.package, after.facts) - unavailable_entity_ids(
        after.package, before.facts
    )
    protected = set(after.package.world.protected_entities)
    protagonist = after.package.world.protagonist_id
    protected_by_player = any(
        record.get("thing") in protected & newly_unavailable
        and record.get("by") == protagonist
        and record.get("op") in {"damage", "state"}
        and not record.get("engine_added")
        for record in records
    )
    validator = ProgressionValidator(after.package)
    old_unsatisfied = set(validator.unsatisfied_dependencies(after.current_scene_id, before.facts))
    new_unsatisfied = set(validator.unsatisfied_dependencies(after.current_scene_id, after.facts))
    return (
        bool(story_break_for(before, after, records)) or protected_by_player or bool(new_unsatisfied - old_unsatisfied)
    )


def story_break_for(before, after, records: Sequence[Mapping[str, object]]):
    for story_break in after.package.world.story_breaks:
        fact = Fact(predicate=story_break.fact, subject="story", value="true")
        if before.current_scene_id != story_break.scene_id or fact in before.facts.asserted:
            continue
        if any(
            record.get("op") == "place"
            and record.get("thing") == story_break.thing
            and record.get("to") == story_break.holder
            and record.get("by") == after.package.world.protagonist_id
            and not record.get("engine_added")
            for record in records
        ):
            return story_break
    return None
