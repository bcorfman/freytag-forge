"""Deterministic fallback text for rejected draft pieces."""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence

from storygame.runtime.draft_bearing import bearing_name
from storygame.runtime.draft_names import elsewhere_entity, extended_entity, known_ids
from storygame.runtime.draft_refusal import refusal_line
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.world_model import world_for


def bearing_thing(state, reveal_ids: Sequence[str], *, exclude: Collection[str] = ()) -> str | None:
    """Return the first known, visible entity that can ground a fallback line."""
    current_scene = state.current_scene_id
    by_id = state.package.knowledge_indexes.by_id
    candidate_ids: list[str] = []

    def add(ids: Sequence[str]) -> None:
        for entity_id in ids:
            if entity_id not in candidate_ids:
                candidate_ids.append(entity_id)

    for reveal_id in reveal_ids:
        item = by_id.get(reveal_id)
        if item is not None:
            add(item.reach_entity_ids)
    for transition in state.package.pacing.transitions:
        if transition.source_scene_id == current_scene:
            add(transition.required_dependencies)
    for item in state.package.knowledge.knowledge:
        if current_scene not in item.available_in_scenes:
            continue
        if any(
            fact.predicate == "knowledge_narrated" and fact.subject == item.id and str(fact.value).lower() == "true"
            for fact in state.facts.asserted
        ):
            continue
        add(item.reach_entity_ids)

    world = world_for(state.package, state.facts)
    visible = {entry.entity_id for entry in world.scene_view(state.package.world.protagonist_id)}
    known = known_ids(state)
    excluded = set(exclude) | {state.package.world.protagonist_id}
    qualified = [entity_id for entity_id in candidate_ids if entity_id in visible & known and entity_id not in excluded]
    for want_people in (False, True):
        for entity_id in qualified:
            is_person = world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
            if is_person == want_people:
                return entity_id
    return None


def _subject_name(state, entity_id: str) -> str:
    world = world_for(state.package, state.facts)
    names = world.names(entity_id)
    article_aliases = [alias for alias in names[1:] if alias.casefold().startswith("the ")]
    return min(article_aliases, key=len) if article_aliases else bearing_name(state, entity_id)


def _area_location(world, area_id: str | None) -> str | None:
    area_name = world.name(area_id)
    if area_name and area_name.casefold().split(maxsplit=1)[0] not in {
        "outside",
        "at",
        "in",
        "on",
        "by",
        "near",
        "inside",
        "behind",
        "beside",
        "under",
        "over",
    }:
        leading_word = area_name.casefold().split(maxsplit=1)[0]
        if leading_word not in {
            "the",
            "a",
            "an",
            "this",
            "that",
            "these",
            "those",
            "her",
            "his",
            "their",
            "its",
            "my",
            "your",
            "our",
        } and not leading_word.endswith(("'s", "’s", "'", "’")):
            area_name = f"in the {area_name}"
        else:
            area_name = f"in {area_name}"
    return area_name


def _where_line(state, entity_id: str, *, include_area: bool = False) -> str | None:
    world = world_for(state.package, state.facts)
    where = world.place_text(entity_id)
    if include_area:
        area_name = _area_location(world, world.area(entity_id))
        if area_name:
            where = area_name if where is None else f"{area_name}, {where}"
    if where is None:
        return None
    if world.is_a(entity_id, "character"):
        return people_elsewhere_line(state, (entity_id,))
    name = bearing_name(state, entity_id)
    subject = name[:1].upper() + name[1:]
    if state.turn_index % 2 == 0:
        return f"{subject} is {where}."
    return f"{subject} is not in reach. It is {where}."


def elsewhere_line(state, missing_name: str) -> str | None:
    """Say where a named thing is when it sits in another reachable place, instead of denying it."""
    thing_id = elsewhere_entity(state, missing_name)
    return None if thing_id is None else _where_line(state, thing_id)


def people_elsewhere_line(state, entity_ids: Sequence[str]) -> str:
    """Say where named people are when they sit in another reachable place."""
    world = world_for(state.package, state.facts)

    def subject_name(entity_id: str) -> str:
        return _subject_name(state, entity_id)

    names_by_area: dict[str | None, list[str]] = {}
    entity_ids_by_area: dict[str | None, list[str]] = {}
    place_by_area: dict[str | None, str | None] = {}
    area_order: list[str | None] = []
    for entity_id in entity_ids:
        area_id = world.area(entity_id)
        if area_id not in names_by_area:
            names_by_area[area_id] = []
            entity_ids_by_area[area_id] = []
            place_by_area[area_id] = world.place_text(entity_id)
            area_order.append(area_id)
        names_by_area[area_id].append(subject_name(entity_id))
        entity_ids_by_area[area_id].append(entity_id)

    clauses = []
    for area_id in area_order:
        names = names_by_area[area_id]
        subject = " and ".join(name[:1].upper() + name[1:] for name in names)
        verb = (
            "are"
            if len(names) > 1 or any(world.is_a(entity_id, "group") for entity_id in entity_ids_by_area[area_id])
            else "is"
        )
        area_name = _area_location(world, area_id)
        place_text = place_by_area[area_id]
        location = area_name if place_text is None else f"{area_name}, {place_text}"
        clauses.append(f"{subject} {verb} {location}")

    location_sentence = clauses[0] if len(clauses) == 1 else ", ".join(clauses[:-1]) + ", and " + clauses[-1]
    protagonist = protagonist_name(state.package)
    endings = (
        f"{protagonist} would have to go there to do that.",
        f"{protagonist} would have to go over there first.",
        f"From here, {protagonist} could only call out.",
    )
    return f"{location_sentence}. {endings[state.turn_index % 3]}"


def _command_names(state, command: str | None, entity_id: str) -> bool:
    if not command:
        return False
    text = command.replace("\u2019", "'").casefold()
    names = world_for(state.package, state.facts).names(entity_id)
    return any(re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", text) for name in names)


def _refusal_bearing_thing(state, reveal_ids: Sequence[str], command: str | None) -> str | None:
    """Pick the visible thing for a refusal line, never one the player's command already named."""
    exclude: set[str] = set()
    for _ in range(4):
        thing_id = bearing_thing(state, reveal_ids, exclude=exclude)
        if thing_id is None or not _command_names(state, command, thing_id):
            return thing_id
        exclude.add(thing_id)
    return None


def fallback_line(
    state,
    reveal_ids: Sequence[str],
    *,
    not_done: bool = False,
    missing_name: str | None = None,
    command: str | None = None,
) -> str:
    """Render the engine-owned line for a rejected or unfinished piece."""
    if not not_done and missing_name is None:
        thing_id = _refusal_bearing_thing(state, reveal_ids, command)
        world = world_for(state.package, state.facts)
        thing = bearing_name(state, thing_id) if thing_id is not None else None
        is_person = thing_id is not None and (world.is_a(thing_id, "character") or world.is_a(thing_id, "group"))
        return refusal_line(
            protagonist_name(state.package), command, thing, turn=state.turn_index, thing_is_person=is_person
        )
    prefix = "That part was not done. Type it again." if not_done else "That did not work."
    if missing_name is not None and not not_done:
        located = elsewhere_line(state, missing_name)
        if located is not None:
            return located
        world = world_for(state.package, state.facts)
        extended_id = extended_entity(state, missing_name)
        if extended_id is not None:
            visible_here = {entry.entity_id for entry in world.scene_view(state.package.world.protagonist_id)}
            if extended_id in visible_here:
                subject = _subject_name(state, extended_id)
                place_text = world.place_text(extended_id)
                location = f"{subject[:1].upper() + subject[1:]} is right here"
                if place_text:
                    location += f", {place_text}"
                return f"{location}."
            exact_name = any(missing_name.casefold() == candidate.casefold() for candidate in world.names(extended_id))
            may_be_named = world.is_a(extended_id, "character") or extended_id in known_ids(state)
            if not exact_name and may_be_named:
                located = _where_line(state, extended_id, include_area=True)
                if located is not None:
                    return located
        person_ids = (
            tuple(entity.id for entity in state.package.world.npcs)
            + tuple(entity.id for entity in state.package.world.groups)
            + tuple(world.companions(state.package.world.protagonist_id))
        )
        missing_name_folded = missing_name.casefold()
        if any(
            missing_name_folded in {name.casefold(), name.split(maxsplit=1)[0].casefold()}
            for entity_id in person_ids
            for name in world.names(entity_id)
        ):
            return f"{missing_name} is not here."
        prefix = (
            f"{protagonist_name(state.package)} finds no {missing_name} here."
            if state.turn_index % 3 == 0
            else f"{protagonist_name(state.package)} searches, but finds no {missing_name}."
            if state.turn_index % 3 == 1
            else f"{protagonist_name(state.package)} looks for the {missing_name} and comes up empty."
        )
    thing_id = bearing_thing(state, reveal_ids)
    if thing_id is None:
        return prefix
    thing = bearing_name(state, thing_id)
    return f"{prefix} {protagonist_name(state.package)} can see {thing}."
