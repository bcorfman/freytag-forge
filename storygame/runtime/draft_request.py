"""Build the bounded, world-grounded request used for draft turns."""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Mapping, Sequence

from storygame.runtime.draft_additions import invented_people_count, invented_places_count
from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_remembered import remembered_detail
from storygame.runtime.draft_route import is_off_route
from storygame.runtime.draft_screenplay import (
    BRIEFING_LINES,
    ShownCandidate,
    contains_blocked,
    shown_beat_texts,
)
from storygame.runtime.draft_screenplay import blocked_terms_for_scene as _blocked_terms_for_scene
from storygame.runtime.draft_screenplay import blocked_terms_for_state as _blocked_terms_for_state
from storygame.runtime.draft_threads import open_thread_rows
from storygame.runtime.draft_travel import reachable_listing, reachable_places
from storygame.runtime.draft_types import DraftRequestTooLarge
from storygame.runtime.engine_text import draft_name, protagonist_name
from storygame.runtime.knowledge import KnowledgeProjector, TurnKnowledgeContext
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import beat_passage, pacing_event_blocked_by_unless, predicate_matches
from storygame.runtime.world_model import display_name, world_for
from storygame.story_package.models import scene_entry_texts

# Kept as a compatibility export for callers that used the old helper name.
blocked_terms_for_scene = _blocked_terms_for_scene


def blocked_terms_for_state(package, scene_id: str, known_ids: Collection[str]) -> frozenset[str]:
    blocked = _blocked_terms_for_state(package, scene_id, known_ids)
    if blocked_terms_for_scene is not _blocked_terms_for_scene:
        blocked = blocked | blocked_terms_for_scene(package, scene_id)
    return blocked


_PASSAGE_INSTRUCTION = (
    "The moment list is notes, not sentences. Cover every note, in order, in sentences of your own, "
    "without copying its wording. Put speech in quotation marks. Show a feeling through what a person does."
)


def active_passage(state: RuntimeState):
    protagonist_id = state.package.world.protagonist_id
    world = world_for(state.package, state.facts)
    for passage in state.package.world.passages:
        if passage.scene_id != state.current_scene_id:
            continue
        if any(
            any(str(fact.value).lower() == "true" for fact in state.facts.matching(fact_id, "story")) != expected
            for fact_id, expected in passage.when.items()
        ):
            continue
        if passage.holding is not None and world.holder(passage.holding) != protagonist_id:
            continue
        if passage.present is not None and world.area(passage.present) != world.area(protagonist_id):
            continue
        return passage
    return None


def due_verbatim_beat(state: RuntimeState) -> str | None:
    delivery = state.last_turn_delivery
    if delivery.complication_verbatim:
        return delivery.complication_text
    turns_since_entry = state.turn_index - state.scene_entered_at_turn
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    for event in sorted(
        state.package.pacing.events,
        key=lambda item: (item.where is not None, item.trailing if item.where is not None else False),
    ):
        if (
            event.scene_id != state.current_scene_id
            or not event.trailing
            or event.where is None
            or event.id in state.fired_event_ids
            or turns_since_entry != event.at_turn
            or pacing_event_blocked_by_unless(event, state.facts)
            or not all(predicate_matches(predicate, state.facts) for predicate in event.when)
        ):
            continue
        in_where = (
            event.where is None
            or world.area(protagonist_id) == event.where
            or world.contains(event.where, protagonist_id)
        )
        if not in_where and (not event.realizations or event.realizations[0].elsewhere is None):
            continue
        realization = beat_passage(event, state.facts)
        if realization is None or not realization.verbatim:
            continue
        text = realization.text if in_where else realization.elsewhere
        if text is not None:
            return text
    return None


def due_verbatim_beat_lines(state: RuntimeState) -> list[str]:
    text = due_verbatim_beat(state)
    if text is None:
        return []
    return [
        f"After your reply, the game will add this exact text: {text}",
        "Do not write this event yourself.",
    ]


ALWAYS_LINES = (
    "Interpret the player's command in the scene provided.",
    "Keep the player's intended target.",
    "Use the scene outline to guide the response.",
    "End on something already here that the player could try.",
    "List each one you add in the additions field.",
    "List every lasting promise or relationship in the commitments field.",
    "List proposed physical changes in the changes field.",
    "Write in the present tense.",
    "An observation or conversation may leave physical state unchanged.",
    "Keep what the player attempts separate from what succeeds.",
    "Keep the draft consistent with the changes you propose.",
    "Return only a JSON object that follows the reply format.",
)
CONDITIONAL_LINES = (
    ("place_room", "You may add people, objects and one place that fit the setting."),
    ("no_place_room", "You may add people and objects that fit the setting, but no new place."),
    ("travel", "PLACES lists the places {protagonist} can go from here."),
    ("travel", "Walking to something in the same place is not a change."),
    ("opening", "Going through an opening here is not a place change."),
    ("travel", "Report that someone goes to another place only when PLACES lists it."),
    ("hold", "When a person ends up holding a thing, report a place change of the thing to that person."),
    ("seat", "When a person ends up on a seat or in a vehicle, report a place change to it."),
    ("placed", "Keep each object where the scene puts it."),
    ("owned", "Say who owns a thing the first time you name it."),
    ("companions", "The people WITH {protagonist} go where {protagonist} goes."),
    ("companions", "To leave one of them behind, report a place change for that person to where they stay."),
    ("discovery", "Request a listed discovery only when the command fulfills its stated condition."),
    ("discovery", "When the command does what a listed opportunity asks for, put its handle in the discovery field."),
    ("discovery", "Leave protected discovery text to the game."),
    ("people_full", "Add no new person or group."),
    ("repair", "Return the whole reply again, with the listed problems fixed."),
    ("repair", "Keep every part that is not listed as a problem."),
    ("answered", "The player was asked which one they meant and answered: {answer}."),
    ("remembered", "Use the remembered detail only when it fits."),
)
TRIGGERS = (
    "travel",
    "companions",
    "opening",
    "seat",
    "placed",
    "owned",
    "hold",
    "discovery",
    "repair",
    "people_full",
    "place_room",
    "no_place_room",
    "answered",
    "remembered",
)
REQUEST_LIMIT_BYTES = 12 * 1024


def offered_opportunities(projection: TurnKnowledgeContext) -> dict[str, str]:
    return {
        f"o{index}": candidate.id
        for index, candidate in enumerate(
            (item for item in projection.reveal_universe if item.earn_when and item.delivery_text), start=1
        )
    }


def instruction_lines(protagonist: str, flags: Mapping[str, bool], answer: str = "") -> list[str]:
    return [
        *(line for line in ALWAYS_LINES[:2]),
        *(line for line in ALWAYS_LINES[2:3] if flags.get("outline", False)),
        ALWAYS_LINES[3],
        *(
            line.format(protagonist=protagonist, answer=answer)
            for trigger, line in CONDITIONAL_LINES
            if trigger in {"place_room", "no_place_room"} and flags.get(trigger, False)
        ),
        ALWAYS_LINES[4],
        *(
            line.format(protagonist=protagonist, answer=answer)
            for trigger, line in CONDITIONAL_LINES
            if trigger == "people_full" and flags.get(trigger, False)
        ),
        ALWAYS_LINES[5],
        ALWAYS_LINES[6],
        *(
            line.format(protagonist=protagonist, answer=answer)
            for trigger, line in CONDITIONAL_LINES
            if trigger not in {"discovery", "people_full", "place_room", "no_place_room"} and flags.get(trigger, False)
        ),
        *ALWAYS_LINES[7:10],
        *(
            line.format(protagonist=protagonist, answer=answer)
            for trigger, line in CONDITIONAL_LINES
            if trigger == "discovery" and flags.get(trigger, False)
        ),
        *ALWAYS_LINES[10:],
    ]


def _name(state: RuntimeState, world, entity_id: str) -> str:
    return draft_name(state, entity_id, world)


def _article(name: str) -> str:
    return name if name[:1].isupper() else f"the {name}"


def _first_place_where(state: RuntimeState, world, entity_id: str) -> str | None:
    first = world.first_place(entity_id)
    if first is None:
        return None
    parent_id, relation = first
    preposition = {"under": "under", "on": "on", "in": "in", "carried_by": "with"}.get(relation)
    if preposition is None:
        return None
    where = f"{preposition} {_article(_name(state, world, parent_id))}"
    container_id = world.first_place_container(entity_id)
    if container_id is not None:
        where += f" of {_article(_name(state, world, container_id))}"
    return where


def _outline_words(text: str) -> list[str]:
    return re.sub(r"[^A-Za-z0-9\s]", "", text.casefold()).split()


def _scene(
    state: RuntimeState, *, pool=None, narrowed=False, excluded_ids=frozenset(), named=frozenset()
) -> tuple[dict, frozenset[str]]:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    area_id = world.area(protagonist_id)
    rows = {"things": [], "people": []}
    thing_ids = set()
    for entry in world.scene_view(protagonist_id):
        if entry.entity_id in excluded_ids:
            continue
        if world.background_ordinary(entry.entity_id) and not named & {entry.entity_id, entry.parent_id}:
            continue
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
        first = world.first_place(entry.entity_id) if is_thing and entry.entity_id in named else None
        if first is not None and first != (entry.parent_id, entry.relation) and not world.is_hidden(first[0]):
            where = _first_place_where(state, world, entry.entity_id)
            if where is not None:
                protagonist = _name(state, world, protagonist_id)
                row["history"] = (
                    f"{protagonist} first found it {where}, and it was moved later."
                    if world.was_hidden(entry.entity_id)
                    else f"It was first {where} and was moved later."
                )
        if is_thing:
            placed = world.place_text(entry.entity_id)
            if (
                held_by is None
                and isinstance(placed, str)
                and placed
                and not row["name"].casefold().endswith(placed.casefold())
            ):
                row["placed"] = placed
        if entry.axes:
            row["conditions"] = [
                {"now": now, **({"can_be": list(poles)} if not narrowed or entry.entity_id in pool else {})}
                for _, now, poles in entry.axes
            ]
        if entry.status is not None:
            row["damage"] = entry.status
        if entry.conditions:
            row["notes"] = list(entry.conditions)
        if world.is_a(entry.entity_id, "container"):
            row.setdefault("notes", []).append("Things can be put inside it, and it has room")
        in_pool = not narrowed or entry.entity_id in pool
        if in_pool:
            if description := world.description(entry.entity_id):
                row["description"] = description
            if world.is_a(entry.entity_id, "character"):
                part = next((fact.value for fact in state.facts.matching("invention_part", entry.entity_id)), None)
                motivation = next(
                    (fact.value for fact in state.facts.matching("invention_motivation", entry.entity_id)), None
                )
                if part and motivation:
                    row["bio"] = f"{part} {motivation}"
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
            if npc is not None and display_name(state.package, state.facts, world, entry.entity_id) == world.name(
                entry.entity_id
            ):
                bio = getattr(npc, "narrator_bio", None)
                if bio:
                    row["bio"] = bio
            rows["people"].append(row)
        elif world.is_a(entry.entity_id, "group"):
            rows["people"].append(row)
        else:
            rows["things"].append(row)
            thing_ids.add(entry.entity_id)
    custody = [
        {"thing": _name(state, world, thing_id), "holder": _name(state, world, holder_id)}
        for thing_id, holder_id in world.custody(known_ids(state))
        if thing_id not in excluded_ids
    ]
    result = {
        "protagonist": _name(state, world, protagonist_id),
        "place": ", ".join(
            name
            for name in (_name(state, world, world.current_seat(protagonist_id)), _name(state, world, area_id))
            if name
        )
        if world.current_seat(protagonist_id) is not None
        else _name(state, world, area_id),
        "things": rows["things"],
        "people": rows["people"],
        "custody": custody,
    }
    return result, frozenset(thing_ids)


def _description(state: RuntimeState, world, area_id: str) -> str | None:
    if description := world.description(area_id):
        return description
    location = next((item for item in state.package.world.locations if item.id == area_id), None)
    return getattr(location, "description", None) if location is not None else None


def _places(state: RuntimeState) -> tuple[dict, frozenset[str]]:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    here_id = world.area(protagonist_id)
    here = {"name": _name(state, world, here_id)}
    if description := _description(state, world, here_id):
        here["description"] = description
    _, shut = reachable_places(state)
    rows = []
    row_ids = set()
    for area_id, people_ids, thing_ids in reachable_listing(state):
        row = {"name": _name(state, world, area_id)}
        if description := _description(state, world, area_id):
            row["description"] = description
        people = [_name(state, world, entity_id) for entity_id in people_ids]
        row["people"] = people
        things = [_name(state, world, entity_id) for entity_id in thing_ids]
        row["things"] = things
        row_ids.update((*people_ids, *thing_ids))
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


def additions_format(*, people: bool, opportunities: bool, places: bool = False, locks: bool = False) -> dict:
    handles = "a listed discovery, " if opportunities else ""
    value = {
        "max": 4,
        "required": ["ref", "name", "kind", "parent", "description"],
        "optional": [
            "under",
            "fixed",
            "role",
            "points_to",
            "made_from",
            *(["connects_to"] if places else []),
            *(["opens"] if locks else []),
        ],
        "ref": "new1, new2 and so on.",
        "name": "A name nothing here has yet.",
        "kind": ["thing", "container", "supporter", *(["character", "group"] if people else [])],
        "parent": "The name or ref of the place it is in, or of who or what holds it.",
        "description": "What a person would notice about it. At most 300 characters.",
        "under": "true only when it goes under its parent.",
        "fixed": "true only when it is too heavy or awkward to move or carry.",
        "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).",
        "points_to": (
            f"For a lead: goal, {handles}or the name or ref of what it leads to. "
            "For an obstacle: the name or ref of what gets past it."
        ),
        "made_from": ("For a thing listed in attempt.makes: the names of the things here it is made from."),
    }
    if people:
        value["person"] = (
            'Required for a character only: an object with two fields, "part" (who they are here) and '
            '"motivation" (what they want). '
            "At most 200 characters each."
        )
    if places:
        value["kind"].append("area")
        value["connects_to"] = "For a place only: the listed places it opens onto."
    if locks:
        value["opens"] = "For a key or similar thing: the name of the locked thing here that it opens."
    return value


def _reply_format(
    *,
    has_state: bool,
    side: bool,
    has_opportunities: bool,
    has_people_room: bool,
    has_places_room: bool,
    protagonist: str,
    has_lock: bool = False,
) -> dict:
    value = {
        "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"],
        "prose": "The story text for this command.",
        "attempt": {
            "about": (
                "Names of the things and people the command is about, and any place your story text takes "
                f"{protagonist} into."
            ),
            "relocates": "Names of things the player tries to move. List them even if the try fails.",
            "makes": "Names of new things the player makes from things here. Use [] if the command makes nothing.",
        },
        "clarify": (
            "Always include this field. Use [] unless the command could mean more than one thing. "
            "Then list two or more of their names."
        ),
        "additions": additions_format(
            people=has_people_room,
            opportunities=has_opportunities,
            places=has_places_room,
            locks=has_lock,
        ),
        "changes": {
            "max": 6,
            "op": "Each change has an op that is exactly one of: "
            + ", ".join(["place"] + (["state"] if has_state else []) + ["damage"])
            + ".",
            "place": {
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
            "damage": {
                "required": ["op", "thing", "value", "by"],
                "by": "The name of who makes the change.",
                "thing": (
                    "Use damage only when a thing is destroyed or can no longer be used. "
                    "Describe tearing, bending or marking in the prose only."
                ),
                "value": ["destroyed", "incapacitated"],
            },
        },
        "commitments": {
            "max": 2,
            "required": ["kind", "by", "about", "text"],
            "optional": ["to"],
            "kind": ["promise", "relationship"],
            "by": "The name or ref of the person or group who makes it.",
            "to": "The name or ref of who it is made to.",
            "about": "Names or refs of what it concerns. A promise needs at least one.",
            "text": "It in one sentence, at most 300 characters.",
        },
        "discovery": "Null, or the handle of the listed opportunity the command fulfills."
        if has_opportunities
        else None,
    }
    return value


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


def _just_shown(
    state: RuntimeState, world, records: Sequence[PieceRecord], line_index: int | None = None
) -> str | None:
    current_line = line_index if line_index is not None else max((record.line_index for record in records), default=0)
    for record in reversed(records):
        if record.line_index != current_line or record.scene != state.current_scene_id:
            continue
        if record.outcome == "committed":
            text = record.text.strip()
            return text or None
    committed_current_scene = any(
        record.scene == state.current_scene_id and record.outcome == "committed" for record in records
    )
    if committed_current_scene:
        return None
    scene = next(item for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    if scene.metadata.scripted_opening:
        return None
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
    for entity in (*state.package.world.locations, *state.package.world.items, *state.package.world.groups):
        if entity.id in shown and entity.scoped_aliases:
            scoped_aliases[entity.id] = entity.scoped_aliases
    for entity_id in shown:
        aliases = world.scoped_aliases(entity_id)
        if aliases:
            scoped_aliases[entity_id] = aliases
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
        if display_name(state.package, state.facts, world, entity_id) != world.name(entity_id)
    }
    return shown, reachable_ids, scene_ids, scoped_aliases, replaced


def _build_draft_payload(
    state: RuntimeState,
    *,
    command: str,
    narrow_on: str | None = None,
    projection: TurnKnowledgeContext,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    answered: str | None = None,
    excluded_ids: Collection[str] = frozenset(),
    shown_skip: int = 0,
) -> dict:
    """Build a deterministic, JSON-serialisable request without changing state."""
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    places, place_ids = _places(state)
    shown_ids, reach, scene_ids, extra_names, replaced_names = _request_scope(state, world, places, place_ids)
    request_text = narrow_on if narrow_on is not None else command
    named = world.named_in(request_text, shown_ids, extra_names=extra_names, replaced_names=replaced_names)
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
    flags["people_full"] = invented_people_count(state) >= 2
    flags["place_room"] = state.phase != "climax" and invented_places_count(state) == 0
    flags["no_place_room"] = not flags["place_room"]
    flags["answered"] = answered is not None
    current_scene = next(item for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    off_route = is_off_route(state)
    outline: dict[str, str] = {}
    if off_route:
        outline["goal"] = "None now. The planned route has no set goal."
    if projection.pressure and _outline_words(projection.pressure) != _outline_words(current_scene.metadata.objective):
        outline["pressure"] = projection.pressure
    flags["outline"] = bool(outline)
    handles = offered_opportunities(projection)
    flags["discovery"] = bool(handles)
    remembered, _remembered_id = remembered_detail(state, earlier)
    flags["remembered"] = remembered is not None
    scene, scene_thing_ids = _scene(state, pool=pool, narrowed=narrowed, excluded_ids=excluded_ids, named=named)
    flags["placed"] = any("placed" in row for row in scene["things"])
    flags["owned"] = any(
        (owner_id := world.owner(entity_id)) is not None
        and world.is_a(owner_id, "character")
        and owner_id != protagonist_id
        for entity_id in scene_thing_ids
    )
    has_state = any(
        "can_be" in condition
        for rows in (scene["things"], scene["people"])
        for row in rows
        for condition in row.get("conditions", ())
    )
    has_lock = any(world.is_lockable(entity_id) for entity_id in pool)
    side = any(world.seat_positions(entity_id) and world.has_free_place(entity_id) for entity_id in pool)
    payload = {
        "instructions": instruction_lines(protagonist_name(state.package), flags, answered or ""),
        "reply_format": _reply_format(
            has_state=has_state,
            has_lock=has_lock,
            side=side,
            has_opportunities=bool(handles),
            has_people_room=not flags["people_full"],
            has_places_room=flags["place_room"],
            protagonist=protagonist_name(state.package),
        ),
        "command": command,
        "scene": scene,
        **({"outline": outline} if outline else {}),
        "PLACES": places,
    }
    if handles:
        candidates_by_id = {candidate.id: candidate for candidate in projection.reveal_universe}
        payload["opportunities"] = [
            {
                "handle": handle,
                "earn_when": candidates_by_id[reveal_id].earn_when,
            }
            for handle, reveal_id in handles.items()
        ]
    if open_threads := open_thread_rows(state, off_route=off_route):
        payload["open_threads"] = open_threads
    if remembered is not None:
        payload["remembered"] = remembered
    claims_by_id = {claim.id: claim for claim in state.package.knowledge.knowledge}
    listed_claim_ids = [
        item.id
        for item in projection.committed_knowledge
        if item.id not in projection.rested_ids or KnowledgeProjector.recalls(claims_by_id[item.id], named)
    ]
    committed = [claims_by_id[item_id].statement for item_id in listed_claim_ids]
    if committed:
        payload["known"] = committed
    earlier_values = _earlier(state, world, earlier, line_index)
    if earlier_values:
        payload["earlier_in_line"] = earlier_values
    if shown := _just_shown(state, world, earlier, line_index):
        payload["just_shown"] = shown
    blocked = blocked_terms_for_state(
        state.package, state.current_scene_id, [item.id for item in projection.committed_knowledge]
    )
    frame = next(item for item in state.package.knowledge.scene_frames if item.scene_id == state.current_scene_id)
    standing_facts: list[str] = []
    people = frozenset(item.id for item in (*state.package.world.npcs, *state.package.world.groups)) - {protagonist_id}
    named_here = people & world.named_in(
        request_text, shown_ids, extra_names=extra_names, replaced_names=replaced_names
    )
    absent = world.named_in(request_text, people - shown_ids)
    if absent and not named_here:
        absent_lines = [
            (
                f"{(name := display_name(state.package, state.facts, world, entity_id))[:1].upper() + name[1:]} "
                "is not here."
            )
            for entity_id in sorted(absent)
        ]
        standing_facts.extend(line for line in absent_lines if contains_blocked(line, blocked) is None)
    if frame.situation:
        standing_facts.extend([frame.situation] if contains_blocked(frame.situation, blocked) is None else [])
    standing_facts.extend(
        f"{_name(state, world, entity_id)}: {text}."
        for entity_id, text in world.placed_people(protagonist_id)
        if contains_blocked(text, blocked) is None
    )
    candidates = [
        ShownCandidate(text, None)
        for event in state.package.pacing.events
        if event.scene_id == state.current_scene_id and event.id in state.fired_event_ids
        for realization in event.realizations
        for text in (realization.text, realization.elsewhere)
        if text is not None
    ]
    candidates.extend(
        ShownCandidate(text, item_id)
        for item_id in listed_claim_ids
        for item in [claims_by_id[item_id]]
        for text in (item.delivery_text, *(variant.text for variant in item.delivery_variants))
        if text is not None
    )
    record_texts = [
        record.text for record in earlier if record.scene == state.current_scene_id and record.outcome == "committed"
    ]
    already_shown = shown_beat_texts(candidates, record_texts, blocked=blocked, listed_claim_ids=listed_claim_ids)
    already_shown = already_shown[shown_skip:]
    committed_ids = {item.id for item in projection.committed_knowledge}
    not_known_yet = []
    passage = active_passage(state)
    told_claim = passage.tells if passage is not None else None
    told_not_known = next(
        (item.not_yet_known for item in state.package.knowledge.knowledge if item.id == told_claim), None
    )
    for item in state.package.knowledge.knowledge:
        if (
            item.not_yet_known is not None
            and state.current_scene_id in item.available_in_scenes
            and item.id not in committed_ids
            and item.not_yet_known not in not_known_yet
            and item.not_yet_known != told_not_known
        ):
            not_known_yet.append(item.not_yet_known)
    for text in not_known_yet:
        if (term := contains_blocked(text, blocked)) is not None:
            raise ValueError(f"not known yet line contains a blocked term: '{term}'")
    for key, values in (
        ("standing_facts", standing_facts),
        ("already_shown", already_shown),
        ("not_known_yet", not_known_yet),
    ):
        if values:
            payload[key] = values
    insert_at = payload["instructions"].index("Return only a JSON object that follows the reply format.")
    briefing_keys = ["standing_facts", "already_shown"]
    if not_known_yet:
        briefing_keys.append("not_known_yet")
        if "opportunities" in payload:
            briefing_keys.append("not_known_yet_opportunity")
    briefing_values = {
        "standing_facts": standing_facts,
        "already_shown": already_shown,
        "not_known_yet": not_known_yet,
        "not_known_yet_opportunity": True,
    }
    payload["instructions"][insert_at:insert_at] = [
        line for key in briefing_keys if briefing_values[key] for line in BRIEFING_LINES[key]
    ]
    if passage is not None:
        payload["moment"] = {
            **({"if": passage.if_command} if passage.if_command else {}),
            "notes": list(passage.notes),
        }
        insert_at = payload["instructions"].index("Return only a JSON object that follows the reply format.")
        payload["instructions"].insert(insert_at, _PASSAGE_INSTRUCTION)
        if passage.tells is not None:
            payload["instructions"] = [
                line for line in payload["instructions"] if line != "Leave protected discovery text to the game."
            ]
    return payload


def _trim_candidates(
    state: RuntimeState, command: str, projection: TurnKnowledgeContext, *, narrow_on: str | None = None
) -> list[str]:
    world = world_for(state.package, state.facts)
    places, place_ids = _places(state)
    shown, _reach, _scene_ids, extra_names, replaced_names = _request_scope(state, world, places, place_ids)
    named = world.named_in(
        narrow_on if narrow_on is not None else command, shown, extra_names=extra_names, replaced_names=replaced_names
    )
    protagonist_id = state.package.world.protagonist_id
    invented = {
        fact.subject
        for fact in state.facts.matching("invention_scene")
        if world.exists(fact.subject) and world.is_a(fact.subject, "thing") and fact.subject in shown
    }
    protected = set(named & invented)
    protected.update(
        entry.entity_id
        for entry in world.scene_view(protagonist_id)
        if entry.entity_id in invented and entry.parent_id == protagonist_id
    )
    reveal_ids = set(offered_opportunities(projection).values())
    for reveal_id in reveal_ids:
        protected.update(
            entity_id
            for entity_id in state.package.knowledge_indexes.by_id[reveal_id].reach_entity_ids
            if entity_id in invented
        )

    serials = {
        fact.subject: int(fact.value)
        for fact in state.facts.matching("invention_serial")
        if fact.value is not None and fact.value.isdigit()
    }
    return sorted(
        invented - protected,
        key=lambda entity_id: (0, -1, entity_id) if entity_id not in serials else (1, serials[entity_id], entity_id),
    )


def _build_draft_payload_with_trim(
    state: RuntimeState,
    *,
    command: str,
    narrow_on: str | None = None,
    projection: TurnKnowledgeContext,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    answered: str | None = None,
) -> tuple[dict, int]:
    excluded_ids: set[str] = set()
    payload = _build_draft_payload(
        state,
        command=command,
        narrow_on=narrow_on,
        projection=projection,
        earlier=earlier,
        line_index=line_index,
        answered=answered,
    )
    candidates = _trim_candidates(state, command, projection, narrow_on=narrow_on)
    if len(json.dumps(payload)) > REQUEST_LIMIT_BYTES and candidates:
        low, high = 1, len(candidates)
        fitting_count = None
        while low <= high:
            count = (low + high) // 2
            trial_excluded = set(candidates[:count])
            trial_payload = _build_draft_payload(
                state,
                command=command,
                narrow_on=narrow_on,
                projection=projection,
                earlier=earlier,
                line_index=line_index,
                answered=answered,
                excluded_ids=trial_excluded,
            )
            if len(json.dumps(trial_payload)) <= REQUEST_LIMIT_BYTES:
                fitting_count = count
                high = count - 1
            else:
                low = count + 1
        if fitting_count is not None:
            excluded_ids.update(candidates[:fitting_count])
        else:
            excluded_ids.update(candidates)
        payload = _build_draft_payload(
            state,
            command=command,
            narrow_on=narrow_on,
            projection=projection,
            earlier=earlier,
            line_index=line_index,
            answered=answered,
            excluded_ids=excluded_ids,
        )
    if len(json.dumps(payload)) > REQUEST_LIMIT_BYTES:
        shown_count = len(payload.get("already_shown", ()))
        if shown_count:
            low, high = 1, shown_count
            fitting_skip = None
            while low <= high:
                skip = (low + high) // 2
                trial_payload = _build_draft_payload(
                    state,
                    command=command,
                    narrow_on=narrow_on,
                    projection=projection,
                    earlier=earlier,
                    line_index=line_index,
                    answered=answered,
                    excluded_ids=excluded_ids,
                    shown_skip=skip,
                )
                if len(json.dumps(trial_payload)) <= REQUEST_LIMIT_BYTES:
                    fitting_skip = skip
                    high = skip - 1
                else:
                    low = skip + 1
            shown_skip = fitting_skip if fitting_skip is not None else shown_count
            payload = _build_draft_payload(
                state,
                command=command,
                narrow_on=narrow_on,
                projection=projection,
                earlier=earlier,
                line_index=line_index,
                answered=answered,
                excluded_ids=excluded_ids,
                shown_skip=shown_skip,
            )
    size = len(json.dumps(payload))
    if size > REQUEST_LIMIT_BYTES:
        raise DraftRequestTooLarge(size, REQUEST_LIMIT_BYTES, len(excluded_ids))
    return payload, len(excluded_ids)


def build_draft_payload(
    state: RuntimeState,
    *,
    command: str,
    projection: TurnKnowledgeContext,
    earlier: Sequence[PieceRecord] = (),
    line_index: int = 1,
    answered: str | None = None,
) -> dict:
    """Build a deterministic, JSON-serialisable request without changing state."""
    payload, _trimmed = _build_draft_payload_with_trim(
        state,
        command=command,
        projection=projection,
        earlier=earlier,
        line_index=line_index,
        answered=answered,
    )
    return payload
