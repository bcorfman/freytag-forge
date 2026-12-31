"""Pure name binding for draft model replies."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from storygame.runtime.draft_travel import reachable_listing_entity_ids, reachable_places
from storygame.runtime.knowledge import player_known_entity_ids, scoped_alias_entity_ids_all
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import closed_place_ids, display_name, world_for, world_schema_for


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
            entity_id
            for entity_id in world.listed_area_contents(protagonist_area)
            if world.is_moved(entity_id) and world.is_shut_away(entity_id)
        )
        ids.update(
            connection.to_place_id
            for connection in state.package.connections
            if world.contains(connection.from_place_id, protagonist_area)
        )
    ids.update(player_known_entity_ids(state))
    ids.update(reachable_places(state)[0])
    ids.update(closed_place_ids(state.package, state.facts))
    package_ids = set(world_schema_for(state.package).entities)
    ids.update(entity_id for entity_id in world.entity_ids() if entity_id not in package_ids)
    vehicles = tuple(
        entity_id
        for entity_id in world.entity_ids()
        if world.is_a(entity_id, "vehicle") and world.owner(entity_id) == protagonist
    )
    ids.update(vehicles)
    ids.update(seat_id for vehicle_id in vehicles for seat_id in world.vehicle_seats(vehicle_id))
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
    matches = set(world.matching_ids_loose(name)) & known
    normalized = _label_key(name)
    for entity_id in known:
        if not world.is_a(entity_id, "character"):
            continue
        shown = display_name(state.package, state.facts, world, entity_id)
        if shown != world.name(entity_id):
            matches.discard(entity_id)
            if _label_key(shown) == normalized:
                matches.add(entity_id)
    candidates = tuple(sorted(matches))
    if len(candidates) == 1:
        return NameBinding("bound", entity_id=candidates[0])
    if candidates:
        return NameBinding("ambiguous", candidates=candidates)

    listed = reachable_listing_entity_ids(state)
    listed_matches = _listed_full_name_ids(state, world, listed, normalized)
    if len(listed_matches) == 1:
        return NameBinding("bound", entity_id=next(iter(listed_matches)))
    if listed_matches:
        return NameBinding("ambiguous", candidates=tuple(sorted(listed_matches)))

    short_matches = _short_name_ids(state, world, known | listed, name)
    if len(short_matches) == 1:
        return NameBinding("bound", entity_id=next(iter(short_matches)))
    if short_matches:
        return NameBinding("ambiguous", candidates=tuple(sorted(short_matches)))
    lowered = name.casefold()
    for marker in ("'s ", "’s "):
        marker_index = lowered.find(marker)
        if marker_index > 0:
            owner_name = name[:marker_index]
            binding = bind_name(state, name[marker_index + len(marker) :], refs=refs)
            if binding.status == "bound":
                if binding.entity_id not in known:
                    return NameBinding("unavailable")
                owner_id = world.owner(binding.entity_id)
                owner_matches = owner_id is None or (
                    owner_id in world.matching_ids_loose(owner_name)
                    or _label_key(display_name(state.package, state.facts, world, owner_id)) == _label_key(owner_name)
                )
                if not owner_matches:
                    return NameBinding("unavailable")
                if owner_id is None:
                    own_name = world.name(binding.entity_id).casefold()
                    for own_marker in ("'s ", "’s "):
                        own_marker_index = own_name.find(own_marker)
                        if own_marker_index > 0 and _label_key(own_name[:own_marker_index]) != _label_key(owner_name):
                            return NameBinding("unavailable")
            if binding.status == "ambiguous" and not set(binding.candidates) <= known:
                return NameBinding("unavailable")
            return binding
    return NameBinding("unavailable")


def new_name_available(state: RuntimeState, name: str) -> bool:
    if not isinstance(name, str) or not name.strip():
        return False
    world = world_for(state.package, state.facts)
    if world.matching_ids_loose(name) or bind_name(state, name).status in {"bound", "ambiguous"}:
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


def _listed_full_name_ids(state, world, ids, normalized: str) -> set[str]:
    return {
        entity_id
        for entity_id in ids
        if not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
        and _listed_name_matches(state, world, entity_id, normalized)
    }


def _listed_name_matches(state, world, entity_id: str, normalized: str) -> bool:
    shown = display_name(state.package, state.facts, world, entity_id)
    if world.is_a(entity_id, "character") and shown != world.name(entity_id):
        return _label_key(shown) == normalized
    return _label_key(world.name(entity_id)) == normalized or _label_key(shown) == normalized


def elsewhere_entity(state: RuntimeState, name: str) -> str | None:
    """Return the one visible, non-hidden thing the player named that sits in another reachable place."""
    if not isinstance(name, str) or not name.strip():
        return None
    world = world_for(state.package, state.facts)
    places = reachable_places(state)[0]
    here = world.area(state.package.world.protagonist_id)
    ids = {
        entity_id
        for entity_id in world.entity_ids()
        if (area := world.area(entity_id)) is not None and area in places and area != here
    }
    matches = _short_name_ids(state, world, ids, name)
    matches.update(
        entity_id
        for entity_id in world.matching_ids_loose(name)
        if entity_id in ids and world.is_a(entity_id, "character")
    )
    matches = {
        entity_id
        for entity_id in matches
        if not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
    }
    return next(iter(matches)) if len(matches) == 1 else None


def extended_entity(state: RuntimeState, name: str) -> str | None:
    """Return the one visible or nearby entity matching a shortened name."""
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    places = reachable_places(state)[0]
    candidates = {entry.entity_id for entry in world.scene_view(protagonist_id)}
    candidates.update(entity_id for entity_id in world.entity_ids() if world.area(entity_id) in places)
    candidates.discard(protagonist_id)
    candidates = {
        entity_id
        for entity_id in candidates
        if not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
    }
    return world.extended_name_match(name, candidates)


def _short_name_ids(state, world, ids, name: str) -> set[str]:
    if name.casefold().startswith("my "):
        return _my_name_ids(state, world, ids, name[3:])
    scene = next(scene for scene in state.package.scenes if scene.metadata.scene_id == state.current_scene_id)
    protagonist_id = state.package.world.protagonist_id
    matches = set(
        scoped_alias_entity_ids_all(
            state.package.world,
            name,
            scene=scene,
            protagonist_id=protagonist_id,
            scope_world=world,
        )
    ) & set(ids)
    protagonist_area = world.area(protagonist_id)
    if protagonist_area is not None:
        matches.update(
            entity_id
            for entity_id in world.scoped_alias_ids(name, protagonist_area)
            if entity_id in ids and world.is_background(entity_id)
        )
    return {
        entity_id
        for entity_id in matches
        if not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
    }


def _my_name_ids(state, world, ids, suffix: str) -> set[str]:
    protagonist = display_name(state.package, state.facts, world, state.package.world.protagonist_id)
    prefixes = (protagonist, protagonist.split(maxsplit=1)[0])
    wanted = {_label_key(f"{prefix}'s {suffix}") for prefix in prefixes}
    return {
        entity_id
        for entity_id in ids
        if not world.is_a(entity_id, "character")
        and _label_key(world.name(entity_id)) in wanted
        and not any(world.is_hidden(ancestor) for ancestor in (entity_id, *world.chain(entity_id)))
    }
