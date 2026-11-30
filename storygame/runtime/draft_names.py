"""Pure name binding for draft model replies."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.knowledge import player_known_entity_ids
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import display_name, world_for, world_schema_for


@dataclass(frozen=True)
class NameBinding:
    status: Literal["bound", "new_ref", "ambiguous", "unavailable"]
    entity_id: str | None = None
    ref: str | None = None
    candidates: tuple[str, ...] = ()


def known_ids(state: RuntimeState) -> frozenset[str]:
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    ids = set(world.perceivable_ids(protagonist))
    protagonist_area = world.area(protagonist)
    if protagonist_area is not None:
        ids.update((protagonist_area, *world.chain(protagonist_area)))
        ids.update(
            connection.to_place_id
            for connection in state.package.connections
            if world.contains(connection.from_place_id, protagonist_area)
        )
    ids.update(player_known_entity_ids(state))
    ids.update(reachable_places(state)[0])
    package_ids = set(world_schema_for(state.package).entities)
    ids.update(entity_id for entity_id in world.entity_ids() if entity_id not in package_ids)
    return frozenset(
        entity_id
        for entity_id in ids
        if world.exists(entity_id)
        and not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
    )


def bind_name(state: RuntimeState, name: str, *, refs: Collection[str] = ()) -> NameBinding:
    if not isinstance(name, str) or not name.strip():
        return NameBinding("unavailable")
    if name in refs:
        return NameBinding("new_ref", ref=name)
    world = world_for(state.package, state.facts)
    known = known_ids(state)
    matches = set(world.matching_ids(name)) & known
    normalized = _label_key(name)
    for entity_id in known:
        if not world.is_a(entity_id, "character"):
            continue
        shown = display_name(state.package, state.facts, world, entity_id)
        if shown != world.name(entity_id) and _label_key(shown) == normalized:
            matches.add(entity_id)
        elif shown != world.name(entity_id):
            matches.discard(entity_id)
    candidates = tuple(sorted(matches))
    if len(candidates) == 1:
        return NameBinding("bound", entity_id=candidates[0])
    if candidates:
        return NameBinding("ambiguous", candidates=candidates)
    return NameBinding("unavailable")


def new_name_available(state: RuntimeState, name: str) -> bool:
    if not isinstance(name, str) or not name.strip():
        return False
    world = world_for(state.package, state.facts)
    if world.matching_ids(name):
        return False
    wanted = _label_key(name)
    return not any(
        world.is_a(entity_id, "character")
        and (shown := display_name(state.package, state.facts, world, entity_id)) != world.name(entity_id)
        and _label_key(shown) == wanted
        for entity_id in world.entity_ids()
    )


def _label_key(value: str) -> str:
    words = value.casefold().split()
    if words and words[0] in {"a", "an", "the"}:
        words = words[1:]
    return " ".join(words)
