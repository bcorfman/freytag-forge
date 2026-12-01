"""Select the one player-made detail a new scene may remember."""

from __future__ import annotations

from collections.abc import Sequence

from storygame.runtime.draft_fallback import bearing_name
from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_pacing import is_charged
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for

INSTRUCTION = "Use the remembered detail only when it fits."


def remembered_detail(state: RuntimeState, earlier: Sequence[PieceRecord]) -> tuple[dict | None, str | None]:
    if any(record.scene == state.current_scene_id and is_charged(record) for record in earlier):
        return None, None
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    memory = world.remembered(protagonist)
    if memory is None:
        return None, None
    known = known_ids(state)
    perceivable = world.perceivable_ids(protagonist)
    if memory.kind == "addition":
        if memory.id not in known:
            return None, None
        description = world.description(memory.id)
        if description is None:
            return None, None
        return {"thing": bearing_name(state, memory.id), "description": description}, memory.id

    commitment = world.commitment(memory.id)
    if commitment is None:
        return None, None
    links = (commitment.by, commitment.to, *commitment.about)
    if commitment.by not in known or any(
        entity_id is not None and entity_id not in known for entity_id in (commitment.to,)
    ):
        return None, None
    if any(entity_id not in known for entity_id in commitment.about):
        return None, None
    entity_id = next(
        (
            entity_id
            for entity_id in links
            if entity_id is not None and entity_id != protagonist and entity_id in perceivable
        ),
        None,
    )
    if entity_id is None:
        return None, None
    detail = {
        "kind": commitment.kind,
        "by": bearing_name(state, commitment.by),
        "text": commitment.text,
    }
    if commitment.about:
        detail["about"] = [bearing_name(state, about_id) for about_id in commitment.about]
    return detail, entity_id
