"""Build the bounded, world-grounded request used for draft turns."""

from __future__ import annotations

import re
from collections.abc import Sequence

from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.knowledge import TurnKnowledgeContext, entity_is_protected
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import display_name, world_for
from storygame.story_package.models import scene_entry_texts


def _instructions(protagonist: str) -> list[str]:
    lines = [
        "Interpret the player's command in the scene provided.",
        "Draft what happens next.",
        "Keep the player's intended target.",
        "Use the scene outline to guide the response.",
        "You may add details that fit the setting.",
        "List every new person, physical object and usable place in the additions field.",
        "Mark a new thing as fixed only when it is too heavy or impractical to move or carry.",
        "List every lasting promise or relationship in the commitments field.",
        "Mark each new thing as scenery, a lead or an obstacle.",
        "A lead must point to the goal, a listed discovery or something already here.",
        "An obstacle must name what gets past it.",
        "End on something already here that the player could try.",
        "List proposed physical changes in the changes field.",
        f"PLACES lists the places {protagonist} can go from here.",
        "Walking to something in the same place is not a change.",
        "Going through an opening here is not a move.",
        "Report that someone goes to another place only when PLACES lists it.",
        "When a person ends up holding a thing, report a move of the thing to that person.",
        "When a person ends up on a seat or in a vehicle, report a move to it.",
        f"The people WITH {protagonist} go where {protagonist} goes.",
        "To leave one of them behind, report a move for that person to where they stay.",
        "Write in the present tense.",
        "Use only the fields and values shown in the reply format.",
        "An observation or conversation may leave physical state unchanged.",
        "Keep what the player attempts separate from what succeeds.",
        "Request a listed discovery only when the command fulfills its stated condition.",
        "Leave protected discovery text to the game.",
        "Keep the draft consistent with the changes you propose.",
        "Return only the requested JSON object.",
    ]
    return lines


def _name(state: RuntimeState, world, entity_id: str) -> str:
    return display_name(state.package, state.facts, world, entity_id)


def _outline_words(text: str) -> list[str]:
    return re.sub(r"[^A-Za-z0-9\s]", "", text.casefold()).split()


def _scene(state: RuntimeState) -> dict:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    area_id = world.area(protagonist_id)
    rows = {"things": [], "people": []}
    for entry in world.scene_view(protagonist_id):
        row = {"name": _name(state, world, entry.entity_id)}
        is_thing = not (world.is_a(entry.entity_id, "character") or world.is_a(entry.entity_id, "group"))
        held_by = (
            entry.parent_id
            if is_thing and entry.parent_id is not None and world.is_a(entry.parent_id, "character")
            else None
        )
        if held_by is not None:
            row["held_by"] = _name(state, world, held_by)
        elif entry.parent_id is not None:
            row["place"] = _name(state, world, entry.parent_id)
        if entry.relation == "under" and held_by is None:
            row["under"] = True
        if entry.axes:
            row["conditions"] = [{"now": now, "can_be": list(poles)} for _, now, poles in entry.axes]
        if entry.status is not None:
            row["status"] = entry.status
        if entry.conditions:
            row["notes"] = list(entry.conditions)
        if entry.seats:
            seats = []
            for side, occupant in entry.seats:
                seat = {}
                if side is not None:
                    seat["side"] = side
                seat["taken_by"] = None if occupant is None else _name(state, world, occupant)
                seats.append(seat)
            row["seats"] = seats
        if world.is_a(entry.entity_id, "character"):
            npc = next((item for item in state.package.world.npcs if item.id == entry.entity_id), None)
            if npc is not None and _name(state, world, entry.entity_id) == world.name(entry.entity_id):
                bio = getattr(npc, "narrator_bio", None)
                if bio:
                    row["bio"] = bio
            rows["people"].append(row)
        elif world.is_a(entry.entity_id, "group"):
            rows["people"].append(row)
        else:
            rows["things"].append(row)
    custody = [
        {"thing": _name(state, world, thing_id), "holder": _name(state, world, holder_id)}
        for thing_id, holder_id in world.custody(known_ids(state))
    ]
    result = {
        "protagonist": _name(state, world, protagonist_id),
        "place": _name(state, world, area_id),
        "things": rows["things"],
        "people": rows["people"],
        "custody": custody,
    }
    return result


def _description(state: RuntimeState, world, area_id: str) -> str | None:
    location = next((item for item in state.package.world.locations if item.id == area_id), None)
    return getattr(location, "description", None) if location is not None else None


def _places(state: RuntimeState) -> dict:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    here = {"name": _name(state, world, here_id)}
    if description := _description(state, world, here_id):
        here["description"] = description
    reachable, shut = reachable_places(state)
    ordered = world.areas_by_closeness(here_id, reachable)
    rows = []
    for area_id in ordered[:6]:
        row = {"name": _name(state, world, area_id)}
        if description := _description(state, world, area_id):
            row["description"] = description
        people = []
        for entity_id in world.entity_ids():
            if entity_id == protagonist_id or world.area(entity_id) != area_id:
                continue
            if not (world.is_a(entity_id, "character") or world.is_a(entity_id, "group")):
                continue
            if world.is_visible(entity_id) and not entity_is_protected(state, entity_id):
                people.append(_name(state, world, entity_id))
        row["people"] = people
        things = [
            _name(state, world, entity_id)
            for entity_id in world.visible_area_contents(area_id)
            if not (world.is_a(entity_id, "character") or world.is_a(entity_id, "group"))
            and not entity_is_protected(state, entity_id)
        ][:3]
        row["things"] = things
        rows.append(row)
    return {
        "here": here,
        "reachable": rows,
        "shut": [{"name": _name(state, world, area_id), "note": "the way is shut now"} for area_id in sorted(shut)],
        "WITH": [
            _name(state, world, entity_id)
            for entity_id in world.companions(protagonist_id)
            if world.area(entity_id) == here_id
        ],
    }


def _reply_format() -> dict:
    return {
        "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"],
        "prose": "The story text for this command.",
        "attempt": {
            "about": "Names of the things and people the command is about.",
            "relocates": "Names of things the player tries to move. List them even if the try fails.",
        },
        "clarify": (
            "Leave this empty unless the command could mean more than one thing. Then list two or more of their names."
        ),
        "additions": {
            "max": 4,
            "required": ["ref", "name", "kind", "parent", "description"],
            "optional": ["under", "fixed", "role", "points_to", "person", "connects_to"],
            "kind": ["thing", "container", "supporter", "character", "group", "area"],
            "role": ["scenery", "lead", "obstacle"],
            "ref": "new1, new2 and so on.",
            "parent": "The name or ref of what holds the new entry.",
            "description": "What anyone can see.",
            "under": "true only when it is under its parent.",
            "fixed": "true only when it is too heavy or impractical to move or carry.",
            "points_to": "For a lead or an obstacle: goal, or a name or ref.",
            "person": (
                "Required for a character. Leave it out for any other kind. It holds part, which is who they are here, "
                "and motivation."
            ),
            "connects_to": "For an area only. List the existing areas it connects to.",
        },
        "changes": {
            "max": 6,
            "move": {
                "required": ["op", "thing", "to", "by"],
                "optional": ["under", "side"],
                "by": "The name of who makes the change.",
                "to": "The name of the new place or holder.",
                "under": "true only when the thing goes under it.",
                "side": "A free side listed in the seats of the entry named in to.",
            },
            "state": {
                "required": ["op", "thing", "value", "by"],
                "by": "The name of who makes the change.",
                "value": "One of the can_be values listed for that thing.",
            },
            "status": {
                "required": ["op", "thing", "value", "by"],
                "by": "The name of who makes the change.",
                "value": ["destroyed", "incapacitated"],
            },
        },
        "commitments": {
            "max": 2,
            "required": ["kind", "by", "about", "text"],
            "optional": ["to"],
            "kind": ["promise", "relationship"],
            "by": "The name of who makes it.",
            "to": "The name of who it is made to.",
            "about": "Names or refs it concerns. A promise needs at least one.",
            "text": "What is promised, or how the people are tied.",
        },
        "discovery": None,
        "limits": {"name": 80, "description": 300, "part": 200, "motivation": 200, "text": 300},
    }


def _earlier(state: RuntimeState, world, records: Sequence[PieceRecord], line_index: int) -> list[dict]:
    result = []
    for record in records:
        if record.outcome != "committed" or record.line_index != line_index:
            continue
        result.append(
            {
                "command": record.command,
                "about": [_name(state, world, entity_id) for entity_id in record.about_ids],
                "prose": record.text,
            }
        )
    return result


def _just_shown(state: RuntimeState, world, records: Sequence[PieceRecord]) -> str | None:
    for record in reversed(records):
        if record.outcome == "committed":
            text = record.text.strip()
            return text or None
    scene = next(item for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    true_facts = {fact.predicate for fact in state.facts.asserted if str(fact.value).lower() == "true"}
    texts = scene_entry_texts(scene.metadata, true_facts)
    text = "\n\n".join(texts).strip()
    return text or None


def build_draft_payload(
    state: RuntimeState,
    *,
    command: str,
    projection: TurnKnowledgeContext,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
) -> dict:
    """Build a deterministic, JSON-serialisable request without changing state."""
    world = world_for(state.package, state.facts)
    payload = {
        "instructions": _instructions(protagonist_name(state.package)),
        "reply_format": _reply_format(),
        "command": command,
        "scene": _scene(state),
        "outline": {
            "goal": next(
                item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id
            ).objective
        },
        "PLACES": _places(state),
    }
    goal = payload["outline"]["goal"]
    if projection.pressure and _outline_words(projection.pressure) != _outline_words(goal):
        payload["outline"]["pressure"] = projection.pressure
    committed = [item.statement for item in projection.committed_knowledge]
    if committed:
        payload["known"] = committed
    earlier_values = _earlier(state, world, earlier, line_index)
    if earlier_values:
        payload["earlier_in_line"] = earlier_values
    if shown := _just_shown(state, world, earlier):
        payload["just_shown"] = shown
    return payload
