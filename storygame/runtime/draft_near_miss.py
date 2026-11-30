"""Pure helpers for future near-miss hints."""

from __future__ import annotations


def near_miss_entity(state, reveal_id, records, line_index) -> str | None:
    item = state.package.knowledge_indexes.by_id[reveal_id]
    established = all(
        any(
            fact.predicate == effect.fact_id and str(fact.value).lower() == str(effect.value).lower()
            for fact in state.facts.asserted
        )
        for effect in item.establishes
        if effect.op == "assert"
    )
    if established or any(reveal_id in record.deliveries for record in records):
        return None
    latest = next(
        (
            cue
            for record in reversed(records)
            for cue in reversed(record.cues)
            if cue.kind == "near_miss" and cue.opportunity_id == reveal_id
        ),
        None,
    )
    if latest is not None:
        latest_record = next(record for record in reversed(records) if latest in record.cues)
        if latest_record.line_index > line_index - 3:
            return None
    from storygame.runtime.world_model import world_for

    world = world_for(state.package, state.facts)
    visible = {entry.entity_id for entry in world.scene_view(state.package.world.protagonist_id)}
    needed = [entity_id for entity_id in item.reach_entity_ids if entity_id in visible]
    return next((entity_id for entity_id in needed if latest is None or entity_id != latest.entity_id), None)


def near_miss_lines(name: str) -> list[str]:
    return [
        "The listed discovery was not earned.",
        "Answer the attempt without it.",
        f"Show one thing the player notices about {name}.",
    ]
