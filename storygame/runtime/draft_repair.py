"""Bounded repair helpers for draft-turn replies."""

from __future__ import annotations

import json
import re
import string
from collections.abc import Mapping, Sequence
from copy import deepcopy

from storygame.runtime.draft_additions import _name_words_in_command, _without_possessive, _words
from storygame.runtime.draft_cues import cue_sent
from storygame.runtime.draft_fallback import bearing_name, bearing_thing
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_reply import ALLOWED_DAMAGE_VALUES, ReplyRefused, read_changes
from storygame.runtime.draft_request import _PASSAGE_INSTRUCTION
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.engine_text import protagonist_name
from storygame.runtime.validation import predicate_matches
from storygame.runtime.world_model import world_for
from storygame.story_package.models import FactPredicate

MAX_LINE_CALLS = 4
REPAIR_LINES = (
    "Return the whole reply again, with the listed problems fixed.",
    "Keep every part that is not listed as a problem.",
)
LAST_RETRY_LINES = (
    "Your last two replies could not be used. Write the reply once more with only prose and attempt.",
    "Show the player's attempt running into one concrete obstacle that is already in the scene, "
    "and give one character in the scene a short line of speech.",
    "Leave clarify, additions, changes and commitments empty and discovery null. Nothing in the world changes.",
)
TRAVEL_UNREACHABLE = "{mover} cannot get to {place} from here now. Show the attempt."
TRAVEL_SHUT = "The way to {place} is shut."
TRAVEL_THING = "Show one thing the player notices about {thing}."
TRAVEL_LINES = (
    ("travel_unreachable", TRAVEL_UNREACHABLE),
    ("travel_shut", TRAVEL_SHUT),
    ("travel_thing", TRAVEL_THING),
)
DAMAGE_REPAIR_PROBLEM = (
    "This field has a value that is not allowed. Use damage only for destroyed or incapacitated. "
    "Otherwise remove that change and keep the rest of your reply."
)
MISSING_PLAYER_MOVE_PROBLEM = (
    "{name} is listed as moving but no change moves {name}. If the player asked to go there, add the place change; "
    "if not, keep the reply as it is."
)

_REASONS = {
    "bad_json": "The reply was not valid JSON.",
    "not_object": "The reply must be one JSON object.",
    "duplicate_key": "A key appears twice.",
    "unknown_field": "This field is not part of the reply format.",
    "missing_field": "This required field is missing.",
    "bad_type": "This field has the wrong type.",
    "bad_value": "This field has a value that is not allowed.",
    "too_long": "This value is too long.",
    "too_many": "This list has too many entries.",
    "duplicate_ref": "A reference is used twice.",
    "unknown_handle": "That handle is not in the list.",
    "clarify_invalid": "List two or more different things with different names, or leave clarify empty.",
    "name_not_available": "That name is not available.",
    "player_named_creation": (
        "The player named that in the command, so do not add it. If it is not here, the attempt fails."
    ),
    "actor_invalid": "Only a person or a group can make a change.",
    "holder_invalid": "A group cannot hold a thing.",
    "way_shut": "That way is shut.",
    "place_unreachable": "That place cannot be reached from here now.",
    "place_closed": "That place is closed to the story now.",
    "seat_taken": "That seat or side is not free.",
    "out_of_reach": "That is out of reach.",
    "container_closed": "It is inside something closed.",
    "change_refused": "That change is not possible.",
    "lock_needs_key": "A lock changes only when the person holds a key that goes with it.",
    "undeclared_state": "Use only a value listed in can_be for that thing.",
    "move_refused": "That move is not possible.",
    "fixed_in_place": (
        "That thing is fixed in place and cannot be moved. Show the try failing. Do not list a move change for it."
    ),
    "too_many_people": "No more new people can come into this scene.",
    "too_many_places": "No more new places can come into this scene.",
    "no_places_now": "No new place can appear now.",
    "bad_connection": "A new place may open only onto places that can be reached from here.",
    "place_unconnected": "A new place must be reachable from here.",
    "batch_cycle": "New things cannot be placed inside each other.",
    "bad_reference": "A parent ref must be the ref of another addition in this reply.",
    "bad_parent": "That cannot hold the new thing.",
    "bad_opens": "A thing may open only a locked or unlocked thing that is here.",
    "parent_unreachable": "That place cannot be reached from here.",
    "bad_description": "Give each new thing a short description.",
    "place_shut": "The place for the new thing stays shut.",
    "fixed_thing_moved": "A new thing marked fixed cannot be moved.",
    "commitment_actor_invalid": "Only a person or a group can make a promise or hold a relationship.",
    "commitment_refused": "That promise or relationship is not possible.",
    "discovery_not_eligible": "That discovery cannot be earned after these changes.",
    "discovery_denied": "The listed discovery was not earned.",
    "passage_tells_missing": "The discovery passage must include every required term: {term}.",
    "find_owns_move": "Only the listed discovery can move that, and it was not earned. Leave it where it is.",
    "find_owns_custody": "Only a listed discovery can hand that to someone. Leave it where it is.",
    "protected_harm_not_by_player": "That harm must not happen unless the player character causes it.",
    "narration_safety": "The prose says something it may not say here.",
    "held_story_move": (
        "That move cannot be completed without changing the story's current situation. "
        "Show the protagonist beginning it and stopping, with a reason the character would have; "
        "make no world changes."
    ),
}


def reason_for(step: int, code: str) -> str:
    if step == 10:
        return "The prose says something it may not say here."
    try:
        return _REASONS[code]
    except KeyError:
        raise KeyError(code) from None


def _capitalize_first(value: str) -> str:
    return value[:1].upper() + value[1:]


def missing_player_named_name(reply: Mapping | None, command: str, refusal: Mapping, state=None) -> str | None:
    if not isinstance(reply, Mapping):
        return None
    for field in refusal.get("fields", ()) or ():
        parts = field.split(".")
        if (
            len(parts) != 3
            or parts[0] not in {"additions", "changes"}
            or not parts[1].isdigit()
            or (parts[0] == "additions" and parts[2] != "name")
            or (parts[0] == "changes" and parts[2] not in {"thing", "to"})
        ):
            continue
        entries = reply.get(parts[0])
        index = int(parts[1])
        if not isinstance(entries, Sequence) or index >= len(entries):
            continue
        entry = entries[index]
        if not isinstance(entry, Mapping) or not isinstance(entry.get(parts[2]), str):
            continue
        name = entry[parts[2]].strip()
        if not name:
            continue
        name = _without_possessive(name, state)
        if not name:
            continue
        if state is not None and bind_name(state, name).status in {"bound", "ambiguous"}:
            continue
        if refusal.get("code") == "name_not_available" and not _name_words_in_command(name, _words(command)):
            continue
        return name
    return None


def _bind_place_name(state, name: str):
    for marker in ("'s ", "’s "):
        if marker in name:
            return bind_name(state, name.split(marker, 1)[1])
    return bind_name(state, name)


_GO_COMMAND_PHRASES = (
    "go through to ",
    "go out to ",
    "go into ",
    "go to ",
    "go in ",
    "walk into ",
    "walk to ",
    "head into ",
    "head for ",
    "head to ",
    "step into ",
    "enter ",
)


def go_command_target(state, command) -> str | None:
    if not isinstance(command, str):
        return None
    normalized = command.strip().casefold().rstrip(string.punctuation).rstrip()
    if normalized.startswith("please "):
        normalized = normalized[7:].lstrip()
    phrase = next((phrase for phrase in _GO_COMMAND_PHRASES if normalized.startswith(phrase)), None)
    if phrase is None:
        return None
    target_name = re.sub(r"^(?:a|an|the)\s+", "", normalized[len(phrase) :])
    binding = _bind_place_name(state, target_name)
    if binding.status != "bound":
        return None
    world = world_for(state.package, state.facts)
    if not world.is_a(binding.entity_id, "area"):
        return None
    reachable, _ = reachable_places(state)
    if binding.entity_id not in reachable or binding.entity_id == world.area(state.package.world.protagonist_id):
        return None
    return binding.entity_id


def _command_vehicle(command, world, protagonist):
    bare = command.strip().casefold()
    if bare.startswith("please "):
        bare = bare[7:].lstrip()
    match = re.match(r"^(?:go|head|walk|run|get|climb|return|step|hop)(?: out)? (?:back to|to|into|in) (.+)$", bare)
    if match is None:
        return None
    target = match.group(1).rstrip(".!?")
    for vehicle_id in world.entity_ids():
        if not world.is_a(vehicle_id, "vehicle") or world.owner(vehicle_id) != protagonist:
            continue
        vehicle_name = world.name(vehicle_id)
        names = (
            *world.names(vehicle_id),
            *((vehicle_name.rsplit("'s ", 1)[-1],) if "'s " in vehicle_name else ()),
            *(name for seat in world.vehicle_seats(vehicle_id) for name in world.names(seat)),
        )
        if any(re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", target) for name in names):
            return vehicle_id
    return None


def missing_player_move_names(reply: Mapping | None, state) -> tuple[tuple[str, int], ...]:
    if not isinstance(reply, Mapping):
        return ()
    attempt = reply.get("attempt")
    relocates = attempt.get("relocates") if isinstance(attempt, Mapping) else None
    changes = reply.get("changes")
    if not isinstance(relocates, Sequence) or not isinstance(changes, Sequence):
        return ()
    protagonist_id = state.package.world.protagonist_id
    world = world_for(state.package, state.facts)
    moved = {
        binding.entity_id
        for change in changes
        if isinstance(change, Mapping)
        and change.get("op") == "place"
        and (binding := bind_name(state, change.get("thing"))).status == "bound"
    }
    named_relocates = ((index, name) for index, name in enumerate(relocates) if isinstance(name, str))
    missing_relocates = tuple(
        (name, index)
        for index, name in named_relocates
        if (binding := bind_name(state, name)).status == "bound"
        and binding.entity_id == protagonist_id
        and protagonist_id not in moved
    )
    if missing_relocates:
        if _automatic_vehicle_move_is_available(state, attempt, world, protagonist_id):
            return ()
        return missing_relocates

    current_place = world.area(protagonist_id)
    reachable, _ = reachable_places(state)
    reachable_places_by_id = set(reachable) - {current_place}
    about = attempt.get("about", ()) if isinstance(attempt, Mapping) else ()
    if protagonist_id in moved:
        destination = next(
            (
                binding.entity_id
                for change in changes
                if isinstance(change, Mapping)
                and change.get("op") == "place"
                and (thing := bind_name(state, change.get("thing"))).status == "bound"
                and thing.entity_id == protagonist_id
                and isinstance(change.get("to"), str)
                and (binding := _bind_place_name(state, change.get("to"))).status == "bound"
                and world.is_a(binding.entity_id, "area")
            ),
            None,
        )
        if destination is None or any(
            (binding := _bind_place_name(state, name)).status == "bound" and binding.entity_id == destination
            for name in about
            if isinstance(name, str)
        ):
            return ()
        for index, name in enumerate(about):
            if not isinstance(name, str):
                continue
            binding = _bind_place_name(state, name)
            if (
                binding.status == "bound"
                and binding.entity_id in reachable_places_by_id
                and binding.entity_id != destination
            ):
                return ((name, index),)
        return ()

    for index, name in enumerate(about):
        if not isinstance(name, str):
            continue
        binding = _bind_place_name(state, name)
        if binding.status == "bound" and binding.entity_id in reachable_places_by_id:
            return ((name, index),)

    additions = reply.get("additions")
    if not isinstance(additions, Sequence) or isinstance(additions, (str, bytes)):
        return ()
    for index, addition in enumerate(additions):
        if not isinstance(addition, Mapping):
            continue
        if addition.get("kind") != "thing":
            continue
        parent = addition.get("parent")
        if not isinstance(parent, str):
            continue
        binding = _bind_place_name(state, parent)
        if (
            binding.status == "bound"
            and world.is_a(binding.entity_id, "area")
            and binding.entity_id in reachable_places_by_id
        ):
            return ((world.name(binding.entity_id), index),)
    return ()


def _automatic_vehicle_move_is_available(state, attempt, world, protagonist_id: str) -> bool:
    vehicles = tuple(
        entity_id
        for entity_id in world.entity_ids()
        if world.is_a(entity_id, "vehicle") and world.owner(entity_id) == protagonist_id
    )
    if not vehicles or world.vehicle_aboard(protagonist_id) is not None:
        return False
    reachable, _ = reachable_places(state, protagonist_id)
    return any(
        bind_name(state, name).entity_id in vehicles and world.area(bind_name(state, name).entity_id) in reachable
        for name in attempt.get("about", ())
        if isinstance(name, str)
    )


def _invalid_status_change(previous_reply: str, field: str) -> bool:
    parts = field.split(".")
    if len(parts) != 3 or parts[0] != "changes" or not parts[1].isdigit() or parts[2] != "value":
        return False
    try:
        reply = json.loads(previous_reply)
        if not isinstance(reply, Mapping):
            return False
        normalized = read_changes(reply.get("changes"))
    except (ReplyRefused, TypeError, ValueError, json.JSONDecodeError):
        return False
    index = int(parts[1])
    if index >= len(normalized) or not isinstance(normalized[index], Mapping):
        return False
    change = normalized[index]
    return (
        change.get("op") == "damage"
        and isinstance(change.get("value"), str)
        and change["value"] not in ALLOWED_DAMAGE_VALUES
    )


def _sent_goal_ids(records, scene: str) -> set[str]:
    used = set()
    for record in records:
        if record.scene != scene:
            continue
        used.update(
            cue.entity_id
            for cue in record.cues
            if cue.kind == "goal" and cue.entity_id is not None and cue_sent(record, "goal")
        )
    return used


def _travel_mover(state, change: Mapping) -> str:
    world = world_for(state.package, state.facts)
    binding = bind_name(state, str(change.get("thing", "")))
    thing_id = binding.entity_id
    protagonist_id = state.package.world.protagonist_id
    if thing_id == protagonist_id or protagonist_id in world.carried_characters(thing_id):
        return protagonist_name(state.package)
    name = bearing_name(state, thing_id)
    return name[:1].upper() + name[1:]


def travel_repair_lines(
    state,
    first_reply: Mapping,
    refusals: Sequence[Mapping],
    *,
    offered_ids: Sequence[str],
    earlier=(),
    record=None,
) -> list[str]:
    records = (*earlier, *((record,) if record is not None else ()))
    used = _sent_goal_ids(records, state.current_scene_id)
    thing_id = bearing_thing(state, offered_ids, exclude=used)
    thing_line = None if thing_id is None else TRAVEL_THING.format(thing=bearing_name(state, thing_id))
    lines = []
    world = world_for(state.package, state.facts)
    changes = first_reply.get("changes", ())
    if not isinstance(changes, list):
        return lines
    for refusal in refusals:
        code = refusal.get("code")
        for field in refusal.get("fields", ()) or ():
            parts = str(field).split(".")
            if len(parts) < 2 or parts[0] != "changes" or not parts[1].isdigit():
                continue
            index = int(parts[1])
            if index >= len(changes):
                continue
            change = changes[index]
            if not isinstance(change, Mapping):
                continue
            if code in {"place_unreachable", "way_shut", "place_closed"}:
                place = str(change.get("to", "")).strip()
                if code == "place_unreachable":
                    lines.append(TRAVEL_UNREACHABLE.format(mover=_travel_mover(state, change), place=place))
                elif code == "way_shut":
                    lines.append(TRAVEL_SHUT.format(place=place))
                else:
                    destination = bind_name(state, place)
                    location = next(
                        (
                            candidate
                            for candidate in state.package.world.locations
                            if candidate.id == destination.entity_id
                        ),
                        None,
                    )
                    if location is not None and location.closed_text:
                        lines.append(f"{location.closed_text} Show {_travel_mover(state, change)} deciding against it.")
                    else:
                        lines.append(TRAVEL_UNREACHABLE.format(mover=_travel_mover(state, change), place=place))
                if thing_line is not None:
                    lines.append(thing_line)
            elif code == "name_not_available":
                if change.get("op") != "place" or field != f"changes.{index}.to":
                    continue
                binding = bind_name(state, str(change.get("thing", "")))
                if binding.status != "bound":
                    continue
                if not (world.is_a(binding.entity_id, "character") or world.is_a(binding.entity_id, "group")):
                    continue
                if thing_line is not None:
                    lines.append(thing_line)
    return lines


def repair_payload(
    first_payload: Mapping,
    *,
    previous_reply: str,
    refusals: Sequence[Mapping],
    near_miss: Sequence[str] = (),
    state=None,
    first_reply: Mapping | None = None,
    offered_ids: Sequence[str] = (),
    earlier=(),
    record=None,
) -> dict:
    payload = deepcopy(dict(first_payload))
    travel = (
        travel_repair_lines(
            state,
            first_reply or {},
            refusals,
            offered_ids=offered_ids,
            earlier=earlier,
            record=record,
        )
        if state is not None
        else []
    )
    payload["instructions"] = [*payload["instructions"], *REPAIR_LINES, *near_miss, *travel]
    if any(item.get("code") == "held_story_move" for item in refusals):
        payload.pop("moment", None)
        payload["instructions"] = [line for line in payload["instructions"] if line != _PASSAGE_INSTRUCTION]
        payload["instructions"].extend(_held_story_guidance(state))
        payload["instructions"].append(_held_next_attention(first_payload, first_reply))
    problems = []
    for refusal in refusals:
        code = refusal["code"]
        for field in refusal.get("fields", ("",)) or ("",):
            problem = reason_for(refusal["step"], code)
            if code == "narration_known_term_leak" and refusal.get("term"):
                problem = f'Do not write "{refusal["term"]}".'
            if code == "passage_tells_missing" and refusal.get("term"):
                problem = _REASONS[code].format(term=refusal["term"])
            if code == "find_owns_custody" and refusal.get("term"):
                problem = (
                    f"Only a listed discovery can hand that to someone. If the command does what "
                    f"{refusal['term']} asks, put {refusal['term']} in the discovery field. "
                    "If not, leave it where it is."
                )
            if code == "undeclared_state" and field.startswith("changes.") and field.count(".") == 1:
                index_text = field.split(".")[1]
                changes = first_reply.get("changes") if isinstance(first_reply, Mapping) else None
                if index_text.isdigit() and isinstance(changes, Sequence) and int(index_text) < len(changes):
                    change = changes[int(index_text)]
                    if (
                        isinstance(change, Mapping)
                        and isinstance(change.get("thing"), str)
                        and isinstance(change.get("value"), str)
                    ):
                        problem = (
                            f"{_capitalize_first(change['thing'])} cannot be {change['value']}. Remove that change."
                        )
            if (
                code == "name_not_available"
                and field.startswith("changes.")
                and field.endswith(".by")
                and state is not None
            ):
                parts = field.split(".")
                changes = first_reply.get("changes") if isinstance(first_reply, Mapping) else None
                if parts[1].isdigit() and isinstance(changes, Sequence) and int(parts[1]) < len(changes):
                    change = changes[int(parts[1])]
                    by = change.get("by") if isinstance(change, Mapping) else None
                    if isinstance(by, str) and bind_name(state, by).status == "unavailable":
                        problem = (
                            f"{_capitalize_first(by)} is not a person here. If no person makes this change, remove it."
                        )
            missing_name = missing_player_named_name(
                first_reply, first_payload.get("command", ""), refusal, state=state
            )
            if (
                missing_name is not None
                and code in {"player_named_creation", "name_not_available"}
                and state is not None
            ):
                protagonist = protagonist_name(state.package)
                problem = f"There is no {missing_name} here. Show {protagonist} look for it and not find it."
            if code == "bad_value" and _invalid_status_change(previous_reply, field):
                problem = DAMAGE_REPAIR_PROBLEM
            row = {"field": field, "problem": problem}
            problems.append(row)
    for name, index in missing_player_move_names(first_reply, state):
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id == state.package.world.protagonist_id:
            field = f"attempt.relocates.{index}"
            problem = MISSING_PLAYER_MOVE_PROBLEM.format(name=name)
        else:
            protagonist = protagonist_name(state.package)
            attempt = first_reply.get("attempt") if isinstance(first_reply, Mapping) else None
            about = attempt.get("about") if isinstance(attempt, Mapping) else None
            additions = first_reply.get("additions") if isinstance(first_reply, Mapping) else None
            world = world_for(state.package, state.facts)
            changes = first_reply.get("changes") if isinstance(first_reply, Mapping) else None
            destination = next(
                (
                    change_binding.entity_id
                    for change in changes
                    if isinstance(change, Mapping)
                    and change.get("op") == "place"
                    and (thing_binding := bind_name(state, change.get("thing"))).status == "bound"
                    and thing_binding.entity_id == state.package.world.protagonist_id
                    and isinstance(change.get("to"), str)
                    and (change_binding := _bind_place_name(state, change.get("to"))).status == "bound"
                    and world.is_a(change_binding.entity_id, "area")
                ),
                None,
            )
            place_binding = _bind_place_name(state, name)
            if destination is not None and place_binding.status == "bound":
                place_name = world.name(place_binding.entity_id)
                destination_name = world.name(destination)
                if place_name != destination_name:
                    field = f"attempt.about.{index}"
                    problem = (
                        f"Your reply is about {place_name}, but the place change moves {protagonist} to "
                        f"{destination_name}. If your story text has {protagonist} go to {place_name}, "
                        f"change the place change to {place_name}. If she stops at {destination_name}, "
                        f"rewrite the story text so it does not say or imply she is going to {place_name}."
                    )
                    problems.append(
                        {
                            "field": field,
                            "problem": problem,
                        }
                    )
                    continue
            is_about_signal = (
                isinstance(about, Sequence)
                and not isinstance(about, (str, bytes))
                and index < len(about)
                and about[index] == name
            )
            is_addition_signal = False
            if (
                not is_about_signal
                and isinstance(additions, Sequence)
                and not isinstance(additions, (str, bytes))
                and index < len(additions)
                and isinstance(additions[index], Mapping)
                and isinstance(additions[index].get("parent"), str)
            ):
                parent_binding = _bind_place_name(state, additions[index]["parent"])
                is_addition_signal = parent_binding.status == "bound" and parent_binding.entity_id == binding.entity_id
            field = f"additions.{index}.parent" if is_addition_signal else f"attempt.about.{index}"
            problem = (
                f"Your reply is about {name}, but no change moves {protagonist} there. "
                f"If your story text has {protagonist} go there, add the place change. "
                "If she stays where she is, rewrite the story text so she stays."
            )
        problems.append(
            {
                "field": field,
                "problem": problem,
            }
        )
    payload["repair"] = {"previous_reply": previous_reply, "problems": problems}
    return payload


def _held_next_attention(payload: Mapping, first_reply: Mapping | None) -> str:
    scene = payload.get("scene")
    people = scene.get("people", ()) if isinstance(scene, Mapping) else ()
    choices = [row.get("name") for row in people if isinstance(row, Mapping) and row.get("name")]
    if not choices:
        opportunities = payload.get("opportunities", ())
        choices = [row.get("earn_when") for row in opportunities if isinstance(row, Mapping) and row.get("earn_when")]
    choice = str(choices[0]) if choices else "one listed person or opportunity"
    stopped = None
    changes = first_reply.get("changes") if isinstance(first_reply, Mapping) else None
    if isinstance(changes, Sequence) and not isinstance(changes, (str, bytes)):
        for change in changes:
            if isinstance(change, Mapping) and isinstance(change.get("thing"), str):
                stopped = change["thing"]
                break
    if stopped:
        return (
            f"End with the protagonist's attention on {choice}, which is still possible here. "
            f"Do not move toward handing over or using up {stopped}."
        )
    return f"End with the protagonist's attention on {choice}, which is still possible here."


def _held_story_guidance(state) -> list[str]:
    if state is None:
        return []
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    lines = [
        f"The current scene objective is: {scene.objective}",
        "Use the objective to steer the scene back toward its planned story.",
    ]
    facts = state.facts
    transitions = tuple(
        transition
        for transition in state.package.pacing.transitions
        if transition.source_scene_id == state.current_scene_id
    )
    required_entities = {dependency for transition in transitions for dependency in transition.required_dependencies}
    missing = {
        trigger.fact_id
        for transition in transitions
        if any(not predicate_matches(trigger, facts) for trigger in transition.triggers)
        for trigger in transition.triggers
        if not predicate_matches(trigger, facts)
    }
    missing.update(
        delivery.fact_id
        for delivery in state.package.deliveries
        if delivery.scene_id == state.current_scene_id
        if delivery.source_entity_id in required_entities
        and not predicate_matches(FactPredicate(fact_id=delivery.fact_id, equals=True), facts)
    )
    authored = []
    for delivery in state.package.deliveries:
        if delivery.fact_id not in missing:
            continue
        claims = tuple(
            claim
            for claim in state.package.knowledge.knowledge
            if any(
                effect.op == "assert" and effect.fact_id == delivery.fact_id and str(effect.value).lower() == "true"
                for effect in claim.establishes
            )
        )
        if claims and not any(
            all(predicate_matches(requirement, facts) for requirement in claim.requires) for claim in claims
        ):
            continue
        for text in (delivery.cue_text, delivery.nudge_text):
            if text and text not in authored:
                authored.append(text)
    lines.extend(f"Authored steering cue: {text}" for text in authored)
    return lines


def last_retry_payload(first_payload: Mapping) -> dict:
    """Return the request for the last prose-only try after two refused drafts."""
    payload = deepcopy(dict(first_payload))
    payload["instructions"] = [*payload["instructions"], *LAST_RETRY_LINES]
    return payload


def prose_only(raw) -> str | None:
    """Keep only prose and attempt from a reply; the last try never changes the world."""
    if not isinstance(raw, str):
        return None
    try:
        value = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(value, dict) or not isinstance(value.get("prose"), str):
        return None
    attempt = value.get("attempt")
    about = attempt.get("about", []) if isinstance(attempt, dict) else []
    return json.dumps(
        {
            "prose": value["prose"],
            "attempt": {"about": about if isinstance(about, list) else [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )
