"""Build the bounded, world-grounded request used for draft turns."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.knowledge import TurnKnowledgeContext, entity_is_protected
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import display_name, world_for
from storygame.story_package.models import scene_entry_texts

ALWAYS_LINES = (
    "Interpret the player's command in the scene provided.",
    "Keep the player's intended target.",
    "Use the scene outline to guide the response.",
    "End on something already here that the player could try.",
    "List proposed physical changes in the changes field.",
    "Write in the present tense.",
    "An observation or conversation may leave physical state unchanged.",
    "Keep what the player attempts separate from what succeeds.",
    "Keep the draft consistent with the changes you propose.",
    "Return only a JSON object that follows the reply format.",
)
CONDITIONAL_LINES = (
    ("travel", "PLACES lists the places {protagonist} can go from here."),
    ("travel", "Walking to something in the same place is not a change."),
    ("opening", "Going through an opening here is not a move."),
    ("travel", "Report that someone goes to another place only when PLACES lists it."),
    ("hold", "When a person ends up holding a thing, report a move of the thing to that person."),
    ("seat", "When a person ends up on a seat or in a vehicle, report a move to it."),
    ("companions", "The people WITH {protagonist} go where {protagonist} goes."),
    ("companions", "To leave one of them behind, report a move for that person to where they stay."),
    ("discovery", "Request a listed discovery only when the command fulfills its stated condition."),
    ("discovery", "Leave protected discovery text to the game."),
    ("repair", "Return the whole reply again, with the listed problems fixed."),
    ("repair", "Keep every part that is not listed as a problem."),
)
TRIGGERS = ("travel", "companions", "opening", "seat", "hold", "discovery", "repair")


def offered_opportunities(projection: TurnKnowledgeContext) -> dict[str, str]:
    return {
        f"o{index}": candidate.id
        for index, candidate in enumerate(
            (item for item in projection.reveal_universe if item.earn_when and item.delivery_text), start=1
        )
    }


def instruction_lines(protagonist: str, flags: Mapping[str, bool]) -> list[str]:
    return [
        *(line for line in ALWAYS_LINES[:5]),
        *(
            line.format(protagonist=protagonist)
            for trigger, line in CONDITIONAL_LINES
            if trigger != "discovery" and flags.get(trigger, False)
        ),
        *ALWAYS_LINES[5:8],
        *(
            line.format(protagonist=protagonist)
            for trigger, line in CONDITIONAL_LINES
            if trigger == "discovery" and flags.get(trigger, False)
        ),
        *ALWAYS_LINES[8:],
    ]


def _name(state: RuntimeState, world, entity_id: str) -> str:
    return display_name(state.package, state.facts, world, entity_id)


def _outline_words(text: str) -> list[str]:
    return re.sub(r"[^A-Za-z0-9\s]", "", text.casefold()).split()


def _scene(state: RuntimeState, *, pool=None, narrowed=False) -> dict:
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
            row["conditions"] = [
                {"now": now, **({"can_be": list(poles)} if not narrowed or entry.entity_id in pool else {})}
                for _, now, poles in entry.axes
            ]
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


def _places(state: RuntimeState) -> tuple[dict, frozenset[str]]:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    here = {"name": _name(state, world, here_id)}
    if description := _description(state, world, here_id):
        here["description"] = description
    reachable, shut = reachable_places(state)
    ordered = world.areas_by_closeness(here_id, reachable)
    rows = []
    row_ids = set()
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
                row_ids.add(entity_id)
        row["people"] = people
        visible_things = [
            entity_id
            for entity_id in world.visible_area_contents(area_id)
            if not (world.is_a(entity_id, "character") or world.is_a(entity_id, "group"))
            and not entity_is_protected(state, entity_id)
        ][:3]
        things = [_name(state, world, entity_id) for entity_id in visible_things]
        row_ids.update(visible_things)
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
    }, frozenset(row_ids)


def _reply_format(*, has_state: bool, side: bool, has_opportunities: bool) -> dict:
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
        "additions": "Leave this as an empty list.",
        "changes": {
            "max": 6,
            "move": {
                "required": ["op", "thing", "to", "by"],
                "optional": ["under", "side"] if side else ["under"],
                "by": "The name of who makes the change.",
                "to": "The name of the new place or holder.",
                "under": "true only when the thing goes under it.",
                **({"side": "A free side listed in the seats of the entry named in to."} if side else {}),
            },
            **(
                {
                    "state": {
                        "required": ["op", "thing", "value", "by"],
                        "by": "The name of who makes the change.",
                        "value": "One of the can_be values listed for that thing.",
                    }
                }
                if has_state
                else {}
            ),
            "status": {
                "required": ["op", "thing", "value", "by"],
                "by": "The name of who makes the change.",
                "value": ["destroyed", "incapacitated"],
            },
        },
        "commitments": "Leave this as an empty list.",
        "discovery": "Null, or the handle of one listed opportunity." if has_opportunities else None,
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


def _request_scope(state: RuntimeState, world, places: dict, place_ids: frozenset[str]):
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    reachable, _ = reachable_places(state)
    reachable_ids = frozenset(reachable) - {here_id}
    scene_ids = frozenset(entry.entity_id for entry in world.scene_view(protagonist_id))
    shown = scene_ids | {here_id, *reachable_ids, *place_ids}
    scoped_aliases = {}
    for entity in (*state.package.world.items, *state.package.world.groups):
        if entity.id in shown and entity.scoped_aliases:
            scoped_aliases[entity.id] = entity.scoped_aliases
    protagonist_label = protagonist_name(state.package)
    for entity_id in shown:
        aliases = list(scoped_aliases.get(entity_id, ()))
        for name in world.names(entity_id):
            prefix = f"{protagonist_label}'s "
            if name.casefold().startswith(prefix.casefold()):
                aliases.append("my " + name[len(prefix) :])
        if aliases:
            scoped_aliases[entity_id] = tuple(aliases)
    replaced = {
        entity_id: (_name(state, world, entity_id),)
        for entity_id in shown
        if _name(state, world, entity_id) != world.name(entity_id)
    }
    return shown, reachable_ids, scene_ids, scoped_aliases, replaced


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
    protagonist_id = state.package.world.protagonist_id
    places, place_ids = _places(state)
    shown, reach, scene_ids, extra_names, replaced_names = _request_scope(state, world, places, place_ids)
    named = world.named_in(command, shown, extra_names=extra_names, replaced_names=replaced_names)
    narrowed = not all(world.is_a(entity_id, "character") or world.is_a(entity_id, "group") for entity_id in named)
    scope = world.with_contents(named, scene_ids) if narrowed else scene_ids
    pool = scene_ids & scope
    with_ids = frozenset(
        entity_id
        for entity_id in world.companions(protagonist_id)
        if world.area(entity_id) == world.area(protagonist_id)
    )
    distant = reach | place_ids
    fixed_ids = {item.id for item in state.package.world.items if item.fixed}
    flags = {
        "travel": bool(reach) and (not narrowed or bool(named & (distant | with_ids))),
        "companions": bool(with_ids)
        and (
            (not narrowed and (bool(reach) or any(world.has_free_place(entity_id) for entity_id in scene_ids)))
            or (
                narrowed
                and (
                    (bool(reach) and bool(named & (distant | with_ids)))
                    or any(world.has_free_place(entity_id) for entity_id in pool)
                )
            )
        ),
        "opening": any(world.is_a(entity_id, "opening") for entity_id in pool),
        "seat": any(world.has_free_place(entity_id) for entity_id in pool),
        "hold": any(world.can_change_hands(entity_id, protagonist_id, fixed_ids) for entity_id in pool),
    }
    handles = offered_opportunities(projection)
    flags["discovery"] = bool(handles)
    scene = _scene(state, pool=pool, narrowed=narrowed)
    has_state = any(
        "can_be" in condition
        for rows in (scene["things"], scene["people"])
        for row in rows
        for condition in row.get("conditions", ())
    )
    side = any(world.seat_positions(entity_id) and world.has_free_place(entity_id) for entity_id in pool)
    payload = {
        "instructions": instruction_lines(protagonist_name(state.package), flags),
        "reply_format": _reply_format(has_state=has_state, side=side, has_opportunities=bool(handles)),
        "command": command,
        "scene": scene,
        "outline": {
            "goal": next(
                item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id
            ).objective
        },
        "PLACES": places,
    }
    if handles:
        known = known_ids(state)
        candidates_by_id = {candidate.id: candidate for candidate in projection.reveal_universe}
        payload["opportunities"] = [
            {
                "handle": handle,
                "earn_when": candidates_by_id[reveal_id].earn_when,
                "needs": [
                    display_name(state.package, state.facts, world, entity_id)
                    for entity_id in state.package.knowledge_indexes.by_id[reveal_id].reach_entity_ids
                    if entity_id in known
                ],
            }
            for handle, reveal_id in handles.items()
        ]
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
