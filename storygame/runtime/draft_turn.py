"""Atomic, prose-only draft turn transactions."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import replace

from storygame.runtime import draft_line
from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_cue_wiring import build_draft_cue
from storygame.runtime.draft_fallback import fallback_line, people_elsewhere_line
from storygame.runtime.draft_history import append_records, records_from_log
from storygame.runtime.draft_judge import finish_review, judge_draft, listed_names_in
from storygame.runtime.draft_near_miss import near_miss_entity, near_miss_lines
from storygame.runtime.draft_pacing import SceneBaseline, quiet_count, stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_records import (
    finish_refusal,
    fixed_told_ids,
    model_call,
    operated_fixed_ids,
    record_update,
    refusal,
)
from storygame.runtime.draft_remembered import remembered_detail
from storygame.runtime.draft_repair import (
    MAX_LINE_CALLS,
    _command_vehicle,
    go_command_target,
    last_retry_payload,
    missing_player_move_names,
    missing_player_named_name,
    prose_only,
    repair_payload,
)
from storygame.runtime.draft_reply import (
    Change,
    DraftReply,
    parse_draft_reply,
)
from storygame.runtime.draft_request import (
    _build_draft_payload_with_trim,
    _places,
    _request_scope,
    due_verbatim_beat_lines,
    offered_opportunities,
)
from storygame.runtime.draft_threads import failed_thread_events
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.draft_types import (
    DraftLineResult,
    DraftRequest,
    DraftRequestTooLarge,
    DraftTransportError,
    PendingReview,
    PreparedPiece,
)
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.engine_text import (
    draft_name,
    fixed_actor_name,
    fixed_article_name,
    protagonist_name,
)
from storygame.runtime.reference_resolution import Clarification, answer_option, rewrite_owner_aware_command
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import PendingReferenceQuestion, RuntimeState, RuntimeStateError, TurnDelivery
from storygame.runtime.traversal import match_traversal_command
from storygame.runtime.world_model import (
    closed_place_ids,
    passage_blockers,
    reached_through_map,
    world_for,
    world_schema_for,
)

_TAKE_VERBS = ("take", "grab", "pick up", "lift", "get", "collect", "hold")
_LAPTOP_USE_VERBS = ("read", "plug", "insert", "open", "check", "view", "search", "load", "play")
_DISTANCE_VERBS = ("look", "watch", "observe", "listen", "call", "shout", "wave", "honk", "radio")
_DISCOVERY_USE_VERBS = ("plug", "insert", "read", "view", "check")


def _published_record(record: PieceRecord, attempt: str) -> str:
    return record.text if record.stop == "piece_failure" else attempt


def _base_record(
    state: RuntimeState, *, line_index: int, command: str, turn_before: int, earlier: Sequence[PieceRecord]
) -> dict:
    scene = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == state.current_scene_id)
    schema = world_schema_for(state.package)
    character_ids = frozenset(entity.id for entity in schema.entities.values() if entity.kind == "character")
    bootstrap = RuntimeState.bootstrap(state.package)
    baseline_world = world_for(bootstrap.package, bootstrap.facts)
    start_values = {}
    for entity_id in schema.entities:
        start_values[(entity_id, "place")] = (
            baseline_world.parent(entity_id),
            baseline_world.relation(entity_id) == "under",
        )
        for axis, value in baseline_world.axis_values(entity_id).items():
            start_values[(entity_id, axis)] = value
        status = baseline_world.status(entity_id)
        if status is not None:
            start_values[(entity_id, "damage")] = status
    baseline = SceneBaseline(
        frozenset(schema.entities), character_ids, state.package.world.protagonist_id, start_values=start_values
    )
    return {
        "line_index": line_index,
        "piece_index": 1,
        "command": command,
        "scene": state.current_scene_id,
        "freytag_phase": scene.freytag_phase,
        "objective_id": state.current_scene_id,
        "turn_before": turn_before,
        "turn_after": turn_before,
        "outcome": "noncommitted",
        "line_restored": True,
        "quiet_count": quiet_count(earlier, state.current_scene_id),
        "stall_count": stall_count(earlier, state.current_scene_id),
        "cues": [],
        "_baseline": baseline,
    }


def _json_reply(reply: DraftReply, raw: str) -> dict:
    value = json.loads(raw)
    assert isinstance(value, dict)
    return value


def _prepare_held_use(state: RuntimeState, command: str) -> str:
    bare_command = command.strip().casefold()
    if bare_command.startswith("please "):
        bare_command = bare_command[7:].lstrip()
    if bare_command.startswith("where "):
        return command
    if any(bare_command == verb or bare_command.startswith(f"{verb} ") for verb in _TAKE_VERBS):
        return command

    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    items = {item.id: item for item in state.package.world.items}
    item_ids = tuple(items)
    fixed_ids = {item.id for item in state.package.world.items if item.fixed}
    for item_id in world.takeable_items(item_ids, protagonist, fixed_ids):
        item = items.get(item_id)
        if item is None:
            continue
        if not item.use_held or not _command_names_thing(command, world.names(item_id)):
            continue
        result = world.move(item_id, protagonist)
        if not result.ok:
            continue
    return command


def _prepare_seated_use(state: RuntimeState, command: str) -> str:
    bare_command = command.strip().casefold()
    if bare_command.startswith("please "):
        bare_command = bare_command[7:].lstrip()
    verb = next(
        (candidate for candidate in _LAPTOP_USE_VERBS if bare_command.startswith(f"{candidate} ")),
        None,
    )
    if verb is None:
        return command

    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    items = {item.id: item for item in state.package.world.items}
    held = tuple(item_id for item_id in items if world.holder(item_id) == protagonist)

    def item_names(item_id: str) -> tuple[str, ...]:
        return tuple(
            name
            for item in items.values()
            if item.id == item_id or item_id in item.fallback_ids
            for name in (*world.names(item.id), *item.scoped_aliases)
        )

    held_item = next((item_id for item_id in held if _names_thing(command, item_names(item_id))), None)
    if held_item is None:
        return command
    for definition in state.package.knowledge.knowledge:
        lists_held_item = any(
            held_item == entity_id or (items.get(entity_id) is not None and held_item in items[entity_id].fallback_ids)
            for entity_id in definition.entity_ids
        )
        if not lists_held_item:
            continue
        for laptop_id in definition.reach_entity_ids:
            laptop = items.get(laptop_id)
            if laptop is None or not laptop.use_seated or not world.can_reach(protagonist, laptop_id).ok:
                continue
            laptop_names = (*world.names(laptop_id), *laptop.scoped_aliases)
            if verb in {"plug", "insert"} and not _names_thing(command, laptop_names):
                continue
            if world.axis_values(laptop_id).get("closed") == "closed":
                world.set_axis(laptop_id, "open")
            return command
    return command


def _place_phrase(world, place_id: str) -> str:
    place_name = world.name(place_id)
    leading_word = place_name.casefold().split(maxsplit=1)[0]
    if leading_word in {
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
        return place_name
    if leading_word in {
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
    } or leading_word.endswith(("'s", "’s", "'", "’")):
        return place_name
    return f"the {place_name}"


def _prepare_route_walk(
    setup_state: RuntimeState, command: str, setup_engine: RuntimeEngine
) -> tuple[str, str | None, str | None]:
    scene = next(item for item in setup_state.package.scenes if item.metadata.scene_id == setup_state.current_scene_id)
    if not scene.metadata.route_walk:
        return command, None, None

    world = world_for(setup_state.package, setup_state.facts)
    protagonist = setup_state.package.world.protagonist_id
    origin = world.area(protagonist)
    vehicle_id = _command_vehicle(command, world, protagonist)
    target = go_command_target(setup_state, command)
    if target is None and vehicle_id is None:
        return command, None, None
    reached_through = reached_through_map(setup_state.package)
    if vehicle_id is not None:
        if world.vehicle_aboard(protagonist) is not None or any(
            world.is_a(place, "vehicle") for place in (protagonist, *world.chain(protagonist))
        ):
            return command, None, None
        reachable, _ = reachable_places(setup_state)
        vehicle_area = world.area(vehicle_id)
        if vehicle_area not in reachable:
            return command, None, None
        area_hops = () if origin == vehicle_area else world.route(origin, vehicle_area, reached_through)
        hops = (*area_hops, vehicle_id)
    else:
        if any(
            world.is_a(place, "vehicle")
            for place in (target, *world.chain(target), protagonist, *world.chain(protagonist))
        ):
            return command, None, None
        if target not in reached_through:
            return command, None, None
        hops = world.route(origin, target, reached_through)
    last_place, reason, stopped_place = world.walk_stop(
        origin,
        hops,
        closed=closed_place_ids(setup_state.package, setup_state.facts),
        blockers=passage_blockers(setup_state.package, setup_state.facts),
    )
    route_target = vehicle_id if vehicle_id is not None else target
    if reason is None and last_place == route_target and len(hops) > 1 and setup_engine.text_beat_due():
        last_place, reason, stopped_place = hops[0], "event", None
    if last_place != origin:
        applied = apply_changes(
            setup_state,
            (
                Change(
                    "place",
                    world.name(protagonist),
                    world.name(protagonist),
                    world.name(vehicle_id if vehicle_id is not None and last_place == vehicle_id else last_place),
                    False,
                    None,
                ),
            ),
        )
        if applied.refusals:
            return command, None, None

    route_walk_instruction = None
    if last_place != origin:
        origin_phrase = _place_phrase(world, origin)
        origin_name = origin.replace("_", " ")
        if origin_phrase.casefold().endswith(origin_name.casefold()):
            origin_phrase = f"the {origin_name}"
        destination_phrase = (
            world.name(vehicle_id)
            if vehicle_id is not None and last_place == vehicle_id
            else _place_phrase(world, last_place)
        )
        if vehicle_id is not None and last_place == vehicle_id:
            seat_id = world.current_seat(protagonist)
            seat_phrase = _place_phrase(world, seat_id) if seat_id is not None else world.name(vehicle_id)
            if not seat_phrase.casefold().startswith(("the ", "a ", "an ")):
                seat_phrase = f"the {seat_phrase}"
            route_walk_instruction = (
                f"{fixed_actor_name(setup_state, protagonist)} walked from {origin_phrase} to {destination_phrase} "
                f"on this command and is now in {seat_phrase}. Show the walk to the vehicle. "
                "Do not describe her getting in or sitting down, because the game adds that line, "
                "and do not say she was already there or that she gets out."
            )
        else:
            route_walk_instruction = (
                f"{fixed_actor_name(setup_state, protagonist)} walked from {origin_phrase} "
                f"to {destination_phrase} on this command. Show the walk and her arrival in the story text, "
                "and do not say she was already there."
            )

    last_phrase = _place_phrase(world, last_place)
    if vehicle_id is not None and last_place == vehicle_id:
        prepared_command = command
    elif last_place != origin:
        prepared_command = f"Go to {last_phrase}."
    elif reason in {"person", "closed"}:
        prepared_command = f"Stay in {last_phrase}."
    else:
        prepared_command = command

    if reason == "event":
        sentence = None
    elif reason == "person":
        person = fixed_actor_name(setup_state, stopped_place)
        if last_place == origin:
            protagonist_name = fixed_actor_name(setup_state, protagonist)
            sentence = f"{person} is in the way, so {protagonist_name} stays in {last_phrase}."
        else:
            protagonist_name = fixed_actor_name(setup_state, protagonist)
            sentence = f"{protagonist_name} gets as far as {last_phrase}, where {person} is in the way."
    elif reason == "closed":
        location = next(item for item in setup_state.package.world.locations if item.id == stopped_place)
        sentence = (
            f"{fixed_actor_name(setup_state, protagonist)} gets as far as {last_phrase}. "
            f"{location.closed_text or 'That way is closed.'}"
        )
    else:
        sentence = None
    return prepared_command, sentence, route_walk_instruction


def _names_thing(command: str, names: tuple[str, ...]) -> bool:
    command = command.replace("’", "'").casefold()
    return any(re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", command) for name in names)


_command_names_thing = _names_thing


def _prepare_stand_from_seat(setup_state: RuntimeState, command: str) -> str | None:
    world = world_for(setup_state.package, setup_state.facts)
    protagonist = setup_state.package.world.protagonist_id
    seat = world.current_seat(protagonist)
    if seat is None:
        return None

    bare_command = command.strip().casefold()
    if bare_command.startswith("please "):
        bare_command = bare_command[7:].lstrip()
    if any(bare_command == verb or bare_command.startswith(f"{verb} ") for verb in _DISTANCE_VERBS):
        return None
    if (
        go_command_target(setup_state, command) is not None
        or _command_vehicle(command, world, protagonist) is not None
        or match_traversal_command(setup_state.package, setup_state.facts, world, command) is not None
    ):
        return None

    items = {item.id: item for item in setup_state.package.world.items}

    def entity_names(entity_id: str) -> tuple[str, ...]:
        item = items.get(entity_id)
        scoped_aliases = item.scoped_aliases if item is not None else ()
        return (*world.names(entity_id), *scoped_aliases)

    if not any(
        _command_names_thing(command, entity_names(entity_id))
        for entity_id in world.out_of_reach_from_seat(seat, protagonist)
    ):
        return None

    area = world.area(seat)
    if area is None or not world.move(protagonist, area).ok:
        return None
    seat_item = items.get(seat)
    if seat_item is not None and seat_item.leave_text:
        return seat_item.leave_text
    anchor = world.seat_anchor(seat)
    return next((item.leave_text for item in items.values() if item.seat_for == anchor and item.leave_text), None)


def _prepare_piece(
    state: RuntimeState,
    line: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    delivered_claims: frozenset[str] = frozenset(),
    line_index: int = 1,
    piece_index: int = 1,
    pacing_earlier: Sequence[PieceRecord] | None = None,
    include_cue: bool = True,
    answered: str | None = None,
    repair_used: bool = False,
) -> PreparedPiece:
    state.require_turn_allowed()
    if state.story_complete:
        raise RuntimeStateError("the story is complete")
    setup_state = deepcopy(state)
    before = setup_state.snapshot()
    turn_before = setup_state.turn_index
    setup_state.last_turn_delivery = TurnDelivery()
    setup_state.turn_index += 1
    setup_engine = RuntimeEngine(setup_state, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    setup_engine._activate_pacing(realize_complications=True, defer_guarded_events=True, hold_text_beats=True)
    setup_state.last_turn_delivery = setup_state.last_turn_delivery.model_copy(
        update={
            "cue_fact_id": setup_state.staged_cue_fact_id,
            "handoff_staged": bool(setup_state.staged_handoff_fact_ids),
        }
    )
    stand_text = _prepare_stand_from_seat(setup_state, line)
    piece = _prepare_held_use(setup_state, line)
    piece = _prepare_seated_use(setup_state, piece)
    route_walk_result = _prepare_route_walk(setup_state, piece, setup_engine)
    piece, route_walk_text = route_walk_result[:2]
    route_walk_instruction = route_walk_result[2] if len(route_walk_result) > 2 else None
    setup_engine.last_projection = setup_engine.projector.project(setup_state, PLAYER_AUDIENCE, "")
    handles = offered_opportunities(setup_engine.last_projection)
    forced_discovery = _seated_use_discovery(setup_state, piece, setup_engine.last_projection)
    authored_handoff = None
    if forced_discovery not in handles.values():
        offered = tuple(
            candidate for candidate in setup_engine.last_projection.reveal_universe if candidate.id in handles.values()
        )
        exact_ids = frozenset(
            candidate.id
            for candidate in offered
            if setup_state.package.knowledge_indexes.by_id[candidate.id].draft_exact_handoff
        )
        handoff = uniquely_matched_authored_handoff(piece, offered, whole_command_ids=exact_ids)
        authored_handoff = handoff.candidate.id if handoff else None
        forced_discovery = authored_handoff if handoff and handoff.candidate.id in exact_ids else None
    if forced_discovery in delivered_claims:
        forced_discovery = None
    if authored_handoff in delivered_claims:
        authored_handoff = None
    payload, trimmed = _build_draft_payload_with_trim(
        setup_state,
        command=piece,
        narrow_on=line,
        projection=setup_engine.last_projection,
        earlier=earlier,
        line_index=line_index,
        answered=answered,
    )
    payload = {**payload, "command": rewrite_owner_aware_command(setup_state, piece)}
    due_beat_lines = due_verbatim_beat_lines(setup_state)
    if due_beat_lines:
        payload["instructions"] = [*payload["instructions"], *due_beat_lines]
    request = DraftRequest(
        kind="draft",
        piece=piece_index,
        payload=payload,
        handles=handles,
    )
    cue, cue_lines = (
        build_draft_cue(setup_state, tuple(earlier), setup_engine.last_projection) if include_cue else (None, [])
    )
    if cue is not None:
        request = DraftRequest(
            kind=request.kind,
            piece=request.piece,
            payload={**request.payload, "instructions": [*request.payload["instructions"], *cue_lines]},
            handles=request.handles,
        )
    if route_walk_instruction is not None:
        request = DraftRequest(
            kind=request.kind,
            piece=request.piece,
            payload={**request.payload, "instructions": [*request.payload["instructions"], route_walk_instruction]},
            handles=request.handles,
        )
    base = _base_record(
        setup_state,
        line_index=line_index,
        command=piece,
        turn_before=turn_before,
        earlier=earlier if pacing_earlier is None else pacing_earlier,
    )
    base["piece_index"] = piece_index
    base["_fallback_state"] = state
    base["request_trimmed"] = trimmed
    base["listed_names"] = list(listed_names_in(payload))
    base["_stand_text"] = stand_text
    base["_route_walk_text"] = route_walk_text
    base["_route_walk_boarded"] = _route_walk_boarded(before, setup_state)
    base["offered"] = dict(handles)
    base["cues"] = [cue] if cue is not None else []
    _remembered, remembered_id = remembered_detail(setup_state, earlier)
    if remembered_id is not None:
        base["cues"].append({"kind": "remembered", "entity_id": remembered_id})
    return PreparedPiece(
        piece=piece,
        state=setup_state,
        before=before,
        base=base,
        request=request,
        projection=setup_engine.last_projection,
        source_state=state,
        forced_discovery=forced_discovery,
        authored_handoff=authored_handoff,
        repair_used=repair_used,
    )


def _attach_step_texts(prepared: PreparedPiece, result: DraftLineResult) -> DraftLineResult:
    if not result.records or result.records[-1].outcome != "committed":
        return result
    record = result.records[-1]
    text = record.text.rstrip()
    stand_text = prepared.base.get("_stand_text")
    route_walk_text = prepared.base.get("_route_walk_text")
    if stand_text:
        text = f"{stand_text} {text}"
    if route_walk_text:
        text = f"{text} {route_walk_text}"
    if text == record.text:
        return result
    updated = record_update(record, {"text": text})
    return DraftLineResult(updated.text, (*result.records[:-1], updated), question=result.question)


def _route_walk_repair_state(prepared: PreparedPiece):
    protagonist = prepared.state.package.world.protagonist_id
    current = world_for(prepared.state.package, prepared.state.facts).area(protagonist)
    source_world = world_for(prepared.source_state.package, prepared.source_state.facts)
    if source_world.vehicle_aboard(protagonist) is not None:
        return prepared.state
    original = source_world.area(protagonist)
    return prepared.source_state if current != original else prepared.state


def _route_walk_boarded(before, state) -> str | None:
    protagonist = state.package.world.protagonist_id
    source_world = world_for(state.package, before.facts)
    prepared_world = world_for(state.package, state.facts)
    if source_world.vehicle_aboard(protagonist) is not None:
        return None
    return prepared_world.vehicle_aboard(protagonist)


def _seated_use_discovery(state, command, projection):
    bare = command.strip().casefold()
    if bare.startswith("please "):
        bare = bare[7:].lstrip()
    if not any(bare == verb or bare.startswith(f"{verb} ") for verb in _DISCOVERY_USE_VERBS):
        return None
    return next((item.id for item in projection.reveal_universe if _seated_use_matches(state, command, item)), None)


def _seated_use_matches(state, command, definition):
    definition = state.package.knowledge_indexes.by_id[definition.id]
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    items = {item.id: item for item in state.package.world.items}
    held = {item_id for item_id in items if world.holder(item_id) == protagonist}
    held_item = next(
        (
            item_id
            for entity_id in definition.entity_ids
            for item_id in held
            if item_id == entity_id or (items.get(entity_id) is not None and item_id in items[entity_id].fallback_ids)
        ),
        None,
    )
    if held_item is None or not _names_thing(command, (*world.names(held_item), *items[held_item].scoped_aliases)):
        return False
    return any(
        items.get(entity_id) is not None and items[entity_id].use_seated and world.can_reach(protagonist, entity_id).ok
        for entity_id in definition.reach_entity_ids
    )


def _judge_piece(
    prepared: PreparedPiece,
    raw: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    draft_calls: list[dict[str, object]] | None = None,
    fixed_told: frozenset[str] = frozenset(),
    answered_entity_id: str | None = None,
) -> DraftLineResult | PendingReview:
    return judge_draft(
        prepared,
        raw,
        earlier=earlier,
        draft_calls=draft_calls,
        fixed_told=fixed_told,
        answered_entity_id=answered_entity_id,
    )


def _call_limit_result(state: RuntimeState, prepared: PreparedPiece) -> DraftLineResult:
    base = deepcopy(prepared.base)
    base["cues"] = []
    base["request_trimmed"] = 0
    record = finish_refusal(base, stop="piece_failure", usable=False, model_calls=[], stopped_by_call_limit=True)
    record = record_update(record, {"text": fallback_line(state, tuple(record.offered.values()), not_done=True)})
    return DraftLineResult(record.text, (record,))


def _people_elsewhere_ids(state: RuntimeState, prepared: PreparedPiece) -> frozenset[str]:
    world = world_for(state.package, state.facts)
    protagonist_id = state.package.world.protagonist_id
    reachable_areas = frozenset(reachable_places(state)[0])
    reachable_ids = frozenset(entity_id for entity_id in world.entity_ids() if world.area(entity_id) in reachable_areas)
    reachable_people = frozenset(
        entity_id for entity_id in reachable_ids if world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
    )
    named_people = world.named_in(prepared.piece, reachable_people)
    elsewhere = world.people_elsewhere(protagonist_id, reachable_people, reachable_areas)
    named_elsewhere = named_people & elsewhere
    if not named_elsewhere:
        return frozenset()

    places, place_ids = _places(state)
    shown, _reachable_ids, _scene_ids, extra_names, replaced_names = _request_scope(state, world, places, place_ids)
    scoped_people_names = dict(extra_names)
    for person in (*state.package.world.npcs, *state.package.world.groups):
        if person.id in shown and person.scoped_aliases:
            scoped_people_names[person.id] = (*scoped_people_names.get(person.id, ()), *person.scoped_aliases)
    named_in_scope = world.named_in(
        prepared.piece, shown, extra_names=scoped_people_names, replaced_names=replaced_names
    )
    other_named = named_in_scope - named_elsewhere
    elsewhere_areas = frozenset(world.area(entity_id) for entity_id in named_elsewhere)
    named_in_scope = frozenset(
        entity_id
        for entity_id in named_in_scope
        if entity_id not in elsewhere_areas and world.area(entity_id) not in elsewhere_areas
    )
    if other_named and re.search(r"(?<!\w)about(?!\w)", prepared.piece, re.IGNORECASE):
        return frozenset()
    if named_in_scope - named_elsewhere:
        return frozenset()

    command = re.sub(r"^\s*please\b\s*", "", prepared.piece, count=1, flags=re.IGNORECASE)
    if not re.match(
        r"(?:ask|question|interrogate|talk|speak|tell|show|give|hand|pass|take|grab|search|frisk|help|push|pull|"
        r"hit|stop|calm|comfort|hug)(?!\w)",
        command,
        re.IGNORECASE,
    ):
        return frozenset()
    if re.search(
        r"(?<!\w)(?:radio|phone|call|intercom|speaker|speakers|shout|yell|wave|signal|whistle|gesture|watch|"
        r"look|listen|observe|over\s+the)(?!\w)",
        command,
        re.IGNORECASE,
    ):
        return frozenset()
    if re.search(
        r"(?<!\w)(?:go|walk|run|head|step|move|follow|approach|leave|exit|enter|return|drive|climb|cross|open|lead|"
        r"guide|join|meet|chase|catch\s+up)(?!\w)",
        command,
        re.IGNORECASE,
    ):
        return frozenset()
    if named_elsewhere & set(world.companions(protagonist_id)):
        return frozenset()
    authored_people = frozenset(
        entity_id
        for claim_id in prepared.request.handles.values()
        for entity_id in (
            *state.package.knowledge_indexes.by_id[claim_id].reach_entity_ids,
            *state.package.knowledge_indexes.by_id[claim_id].entity_ids,
        )
    )
    if named_elsewhere & authored_people:
        return frozenset()
    return frozenset(sorted(named_elsewhere))


def _people_elsewhere_result(
    state: RuntimeState, prepared: PreparedPiece, entity_ids: frozenset[str]
) -> DraftLineResult:
    base = deepcopy(prepared.base)
    base["cues"] = []
    base["request_trimmed"] = 0
    record = finish_refusal(base, stop="piece_failure", usable=False, model_calls=[])
    record = record_update(record, {"text": people_elsewhere_line(state, tuple(entity_ids))})
    return DraftLineResult(record.text, (record,))


def _transport_result(prepared: PreparedPiece) -> DraftLineResult:
    record = finish_refusal(
        deepcopy(prepared.base),
        stop="infrastructure",
        raw_replies=(),
        usable=False,
        line_restored=True,
    )
    return DraftLineResult("", (record,))


def _request_too_large_result(
    state: RuntimeState,
    line: str,
    error: DraftRequestTooLarge,
    *,
    earlier: Sequence[PieceRecord],
    line_index: int,
    piece_index: int,
) -> DraftLineResult:
    base = _base_record(state, line_index=line_index, command=line, turn_before=state.turn_index, earlier=earlier)
    base["piece_index"] = piece_index
    base["_fallback_state"] = state
    base["request_trimmed"] = error.trimmed_count
    record = finish_refusal(
        base,
        stop="piece_failure",
        refusals=[refusal(2, "request_too_large", ["request"])],
        model_calls=[],
    )
    record = record_update(record, {"text": fallback_line(state, (), not_done=True)})
    return DraftLineResult(record.text, (record,))


def _review_call_limit_result(pending: PendingReview) -> DraftLineResult:
    raw = pending.context.raw
    reply = parse_draft_reply(
        raw,
        opportunity_handles=pending.context.prepared.request.handles,
    )
    context = pending.context
    record = finish_refusal(
        deepcopy(pending.context.prepared.base),
        stop="piece_failure",
        raw_replies=[raw],
        parsed=_json_reply(reply, raw),
        prose=reply.prose,
        usable=True,
        model_calls=pending.context.draft_calls,
        discovery=(
            {"requested": reply.discovery, "verdict": None, "granted": False} if reply.discovery is not None else None
        ),
        review={
            "requested": True,
            "required_because": list(context.review_reasons),
            "answers_command": None,
            "changes_match": None,
            "conflicts": [],
        },
        stopped_by_call_limit=True,
    )
    text = fallback_line(pending.context.prepared.source_state, tuple(record.offered.values()), not_done=True)
    return DraftLineResult(text, (record_update(record, {"text": text}),))


def _run_piece(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] = (),
    delivered_claims: frozenset[str] = frozenset(),
    line_index: int = 1,
    repair_used: bool = False,
    calls_used: int = 0,
    piece_index: int = 1,
    pacing_earlier: Sequence[PieceRecord] = (),
    include_cue: bool = True,
    answered_entity_id: str | None = None,
    answered: str | None = None,
) -> DraftLineResult:
    try:
        prepared = _prepare_piece(
            state,
            line,
            earlier=earlier,
            delivered_claims=delivered_claims,
            line_index=line_index,
            piece_index=piece_index,
            pacing_earlier=pacing_earlier,
            include_cue=include_cue,
            answered=answered,
            repair_used=repair_used,
        )
    except DraftRequestTooLarge as error:
        return _request_too_large_result(
            state,
            line,
            error,
            earlier=earlier,
            line_index=line_index,
            piece_index=piece_index,
        )
    if elsewhere_ids := _people_elsewhere_ids(state, prepared):
        return _people_elsewhere_result(state, prepared, elsewhere_ids)
    if calls_used >= MAX_LINE_CALLS:
        return _call_limit_result(state, prepared)
    first_request = prepared.request
    try:
        first_raw = model(first_request)
    except DraftTransportError:
        return _transport_result(prepared)
    first = _judge_piece(
        prepared,
        first_raw,
        earlier=earlier,
        draft_calls=[model_call(True)],
        answered_entity_id=answered_entity_id,
    )
    first = _finish_first_review(first, model, calls_used)
    if isinstance(first, PendingReview):
        return first.transport_result
    record = first.records[-1]
    repair_state = _route_walk_repair_state(prepared)
    missing_player_move = bool(
        missing_player_move_names(record.parsed_reply, repair_state)
    ) and not _route_walk_boarded(prepared.before, prepared.state)
    if _no_repair(record, repair_used) and not missing_player_move:
        return _attach_step_texts(
            prepared,
            DraftLineResult(
                _published_record(first.records[-1], first.published), first.records, question=first.question
            ),
        )
    if repair_used:
        return _attach_step_texts(
            prepared,
            DraftLineResult(_published_record(record, first.published), first.records, question=first.question),
        )
    if calls_used + len(record.model_calls) >= MAX_LINE_CALLS:
        if missing_player_move:
            return DraftLineResult(_published_record(record, first.published), first.records, question=first.question)
        return _line_limit_after_repair(state, record, first)
    return _attach_step_texts(
        prepared,
        _repair_once(
            prepared,
            record,
            first_request,
            model,
            earlier,
            line_index,
            calls_used,
            answered_entity_id,
            missing_move_only=not record.refusals,
            first_result=first,
            repair_state=repair_state,
        ),
    )


def run_draft_line(
    state: RuntimeState,
    line: str,
    model: Callable[[DraftRequest], str],
    *,
    earlier: Sequence[PieceRecord] | None = None,
    line_index: int | None = None,
    repair_used: bool = False,
    calls_used: int = 0,
) -> DraftLineResult:
    if earlier is None:
        earlier = records_from_log(state.draft_log)
    if line_index is None:
        line_index = max((record.line_index for record in earlier), default=0) + 1
    pending = state.pending_reference_question
    answered = _current_answer(state, pending, line)
    pieces = (pending.original_command,) if answered is not None else draft_line.pieces_for_line(state, line)
    working = deepcopy(state)
    working.pending_reference_question = None
    records: list[PieceRecord] = []
    delivered_claims: set[str] = set()
    used_calls = calls_used
    used_repair = repair_used
    question_options = None
    for piece_index, piece in enumerate(pieces, 1):
        before_scene = working.current_scene_id
        result = _run_piece(
            working,
            piece,
            model,
            earlier=(*earlier, *records),
            delivered_claims=frozenset(delivered_claims),
            line_index=line_index,
            repair_used=used_repair,
            calls_used=used_calls,
            piece_index=piece_index,
            pacing_earlier=earlier,
            include_cue=piece_index == len(pieces),
            answered_entity_id=answered[0] if answered is not None else None,
            answered=answered[1] if answered is not None else None,
        )
        if result.records and result.records[-1].stop == "piece_failure":
            result = DraftLineResult(
                result.published,
                tuple(failed_thread_events(working, item, (*earlier, *records)) for item in result.records),
                question=result.question,
            )
        record = result.records[-1]
        question_options = result.question
        records.extend(result.records)
        for item in result.records:
            delivered_claims.update(item.deliveries)
        used_calls += len(record.model_calls)
        used_repair |= bool(record.repair and record.repair.attempted)
        if record.stop == "infrastructure":
            return DraftLineResult("", draft_line.restore_line_records(records, "infrastructure"))
        if draft_line.should_stop(record, before_scene, working):
            break
    if draft_line.composed_line_rejected(working, records):
        return DraftLineResult("", draft_line.restore_line_records(records, "composed_rejected"))
    working.draft_log = append_records(working.draft_log, records)
    clarify_values = (records[-1].parsed_reply or {}).get("clarify", []) if records[-1].parsed_reply else []
    question = (
        PendingReferenceQuestion(
            original_command=records[-1].command,
            noun=clarify_values[0] if clarify_values else "that",
            options=question_options,
            turn_index=working.turn_index,
            scene_entered_at_turn=working.scene_entered_at_turn,
        )
        if question_options
        else None
    )
    working.pending_reference_question = question
    if any(record.outcome == "committed" for record in records):
        draft_line.publish_state(state, working)
    else:
        state.draft_log = append_records(state.draft_log, records)
        state.pending_reference_question = question
    return DraftLineResult(draft_line.compose_published(records), tuple(records), question=question_options)


def _current_answer(state, pending, line):
    if (
        pending is None
        or pending.turn_index != state.turn_index
        or pending.scene_entered_at_turn != state.scene_entered_at_turn
    ):
        return None
    choice = answer_option(Clarification(pending.original_command, pending.noun, pending.options, 0), line)
    return (choice[0], choice[1]) if choice is not None else None


def _finish_first_review(result, model, calls_used):
    if not isinstance(result, PendingReview):
        return result
    if calls_used + 2 > MAX_LINE_CALLS:
        return _review_call_limit_result(result)
    try:
        raw = model(result.request)
    except DraftTransportError:
        return DraftLineResult("", (result.transport_result,))
    return finish_review(result, raw)


def _no_repair(record, repair_used):
    return repair_used or record.stop != "piece_failure"


def _line_limit_after_repair(state, record, result):
    limited = record_update(
        record,
        {
            "text": fallback_line(state, tuple(record.offered.values()), not_done=True),
            "fallback": True,
            "stopped_by_call_limit": True,
        },
    )
    return DraftLineResult(limited.text, (limited,))


def _repair_once(
    prepared,
    record,
    first_request,
    model,
    earlier,
    line_index,
    calls_used,
    answered_entity_id=None,
    *,
    missing_move_only,
    first_result,
    repair_state,
):
    near_lines, near_cue = _near_miss(prepared, record, earlier, line_index)
    payload = repair_payload(
        first_request.payload,
        previous_reply=record.raw_replies[0] if record.raw_replies else "",
        refusals=[item.model_dump(mode="json") for item in record.refusals],
        near_miss=near_lines,
        state=repair_state,
        first_reply=record.parsed_reply,
        offered_ids=tuple(record.offered.values()),
        earlier=earlier,
        record=record,
    )
    repair_request = DraftRequest(
        kind="draft", piece=first_request.piece, payload=payload, handles=first_request.handles
    )
    try:
        raw = model(repair_request)
    except DraftTransportError:
        if missing_move_only:
            return first_result
        return DraftLineResult("", (_repair_transport(record),))
    second = _judge_piece(
        replace(prepared, request=repair_request),
        raw,
        earlier=earlier,
        draft_calls=[model_call(True)],
        fixed_told=fixed_told_ids(prepared.state, record.parsed_reply or {}, record.refusals)
        | operated_fixed_ids(prepared.state, record.parsed_reply or {}),
        answered_entity_id=answered_entity_id,
    )
    if isinstance(second, PendingReview):
        if calls_used + len(record.model_calls) + 2 > MAX_LINE_CALLS:
            second = _review_call_limit_result(second)
        else:
            second = _finish_first_review(second, model, calls_used + len(record.model_calls))
    if isinstance(second, PendingReview):
        return second.transport_result
    if missing_move_only and second.records[-1].stop in {"piece_failure", "infrastructure"}:
        return first_result
    second = _last_retry(prepared, record, second, first_request, model, earlier, calls_used, answered_entity_id)
    return _merge_repair(record, second.records[-1], second.published, near_cue, prepared.source_state, second.question)


def _last_retry(prepared, record, second, first_request, model, earlier, calls_used, answered_entity_id):
    """Ask once more for prose only when the repaired draft was also refused, before the engine's own line."""
    failed = second.records[-1]
    if not failed.fallback or failed.stop != "piece_failure" or failed.stopped_by_call_limit:
        return second
    if any(item.code == "held_story_move" for item in record.refusals):
        noted = record_update(
            failed,
            {
                "text": f"{protagonist_name(prepared.source_state.package)} starts to, then stops.",
                "fallback": True,
            },
        )
        return DraftLineResult(noted.text, (noted,), question=second.question)
    rescue_discovery = prepared.forced_discovery or prepared.authored_handoff
    if record.fallback and rescue_discovery is not None:
        handle = next(
            (handle for handle, reveal_id in prepared.request.handles.items() if reveal_id == rescue_discovery),
            None,
        )
        candidate = next(
            (candidate for candidate in prepared.projection.reveal_universe if candidate.id == rescue_discovery),
            None,
        )
        if handle is not None and candidate is not None and isinstance(candidate.delivery_text, str):
            raw = json.dumps(
                {
                    "prose": candidate.delivery_text,
                    "attempt": {"about": [], "relocates": [], "makes": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": handle,
                }
            )
            authored = _judge_piece(
                prepared, raw, earlier=earlier, draft_calls=[], answered_entity_id=answered_entity_id
            )
            if not isinstance(authored, PendingReview) and authored.records[-1].outcome == "committed":
                kept = record_update(
                    authored.records[-1],
                    {
                        "raw_replies": [*failed.raw_replies, *authored.records[-1].raw_replies],
                        "refusals": [*failed.refusals, *authored.records[-1].refusals],
                        "model_calls": [*failed.model_calls, *authored.records[-1].model_calls],
                    },
                )
                return DraftLineResult(authored.published, (kept,), question=authored.question)
    if calls_used + len(record.model_calls) + len(failed.model_calls) >= MAX_LINE_CALLS:
        return second
    request = DraftRequest(
        kind="draft",
        piece=first_request.piece,
        payload=last_retry_payload(first_request.payload),
        handles=first_request.handles,
    )
    try:
        answer = model(request)
    except DraftTransportError:
        return _with_failed_try(second, [], [model_call(False)])
    raw = prose_only(answer)
    if raw is None:
        return _with_failed_try(second, [answer] if isinstance(answer, str) else [], [model_call(False)])
    last = _judge_piece(
        prepared, raw, earlier=earlier, draft_calls=[model_call(True)], answered_entity_id=answered_entity_id
    )
    if isinstance(last, PendingReview):
        return _with_failed_try(second, [raw], [model_call(False)])
    if last.records[-1].fallback:
        tried = last.records[-1]
        return _with_failed_try(second, tried.raw_replies, tried.model_calls, tried.refusals)
    kept = record_update(
        last.records[-1],
        {
            "raw_replies": [*failed.raw_replies, *last.records[-1].raw_replies],
            "refusals": [*failed.refusals, *last.records[-1].refusals],
            "model_calls": [*failed.model_calls, *last.records[-1].model_calls],
        },
    )
    return DraftLineResult(last.published, (kept,), question=last.question)


def _with_failed_try(second, raw_replies, model_calls, refusals=()):
    """Keep the engine's line but show in the log that the last prose-only try was made and failed."""
    failed = second.records[-1]
    noted = record_update(
        failed,
        {
            "raw_replies": [*failed.raw_replies, *raw_replies],
            "refusals": [*failed.refusals, *refusals],
            "model_calls": [*failed.model_calls, *model_calls],
        },
    )
    return DraftLineResult(second.published, (noted,), question=second.question)


def _near_miss(prepared, record, earlier, line_index):
    lines, cue = [], None
    if "discovery_denied" not in {item.code for item in record.refusals} or record.discovery is None:
        return lines, cue
    reveal_id = record.offered.get(record.discovery.requested)
    if reveal_id is None:
        return lines, cue
    entity_id = near_miss_entity(prepared.state, reveal_id, earlier, line_index)
    lines = near_miss_lines("")[:2]
    if entity_id is None:
        return lines, cue
    world = world_for(prepared.state.package, prepared.state.facts)
    shown = (
        fixed_actor_name(prepared.state, entity_id, capitalize=False)
        if world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
        else fixed_article_name(draft_name(prepared.state, entity_id, world))
    )
    return [*lines, near_miss_lines(shown)[2]], {
        "kind": "near_miss",
        "opportunity_id": reveal_id,
        "entity_id": entity_id,
    }


def _repair_transport(record):
    return record_update(
        record,
        {
            "outcome": "noncommitted",
            "stop": "infrastructure",
            "rejected": False,
            "line_restored": True,
            "fallback": False,
            "text": "",
            "raw_replies": [*record.raw_replies],
            "model_calls": [*record.model_calls, model_call(False, "draft")],
            "repair": {
                "attempted": True,
                "reasons": list(dict.fromkeys(item.code for item in record.refusals)),
                "repair_dropped": [],
                "flattened": False,
            },
        },
    )


def _merge_repair(record, repaired, published, near_cue, state, question=None):
    reasons = list(dict.fromkeys(item.code for item in record.refusals))
    merged = record_update(
        repaired,
        {
            "raw_replies": [*record.raw_replies, *repaired.raw_replies],
            "refusals": [*record.refusals, *repaired.refusals],
            "model_calls": [*record.model_calls, *repaired.model_calls],
            "repair": {"attempted": True, "reasons": reasons, "repair_dropped": [], "flattened": False},
        },
    )
    discovery_problem = any(field.startswith("discovery") for item in record.refusals for field in item.fields)
    if merged.discovery is None and record.discovery is not None and not discovery_problem:
        merged = record_update(merged, {"discovery": record.discovery})
    if merged.review is None and record.review is not None:
        merged = record_update(merged, {"review": record.review})
    first_missing_name = next(
        (
            name
            for refusal_item in record.refusals
            for name in [
                missing_player_named_name(
                    record.parsed_reply,
                    record.command,
                    refusal_item.model_dump(mode="python"),
                    state=state,
                )
            ]
            if name is not None
        ),
        None,
    )
    if not merged.fallback:
        first_missing_name = None
    if first_missing_name is not None:
        merged = record_update(
            merged,
            {
                "text": fallback_line(
                    state,
                    tuple(merged.offered.values()),
                    missing_name=first_missing_name,
                    command=getattr(merged, "command", None),
                )
            },
        )
    dropped, flattened = _repair_diff(record, merged)
    merged = record_update(
        merged, {"repair": {"attempted": True, "reasons": reasons, "repair_dropped": dropped, "flattened": flattened}}
    )
    if near_cue is not None:
        merged = record_update(merged, {"cues": [*merged.cues, near_cue]})
    return DraftLineResult(_published_record(merged, published), (merged,), question=question)


def _repair_diff(record, repaired):
    first = record.parsed_reply if isinstance(record.parsed_reply, dict) else None
    second = repaired.parsed_reply if isinstance(repaired.parsed_reply, dict) else None
    if first is None or second is None:
        return [], False
    rejected = {field for item in record.refusals for field in item.fields}

    def rows(reply):
        additions = reply.get("additions", [])
        changes = reply.get("changes", [])
        commitments = reply.get("commitments", [])
        return (
            [
                ("additions", i, str(item.get("name", "")).casefold(), str(item.get("name", "")))
                for i, item in enumerate(additions if isinstance(additions, list) else [])
                if isinstance(item, Mapping)
            ]
            + [
                (
                    "changes",
                    i,
                    f"{item.get('op', '')}:{str(item.get('thing', '')).casefold()}",
                    str(item.get("thing", "")),
                )
                for i, item in enumerate(changes if isinstance(changes, list) else [])
                if isinstance(item, Mapping)
            ]
            + [
                ("commitments", i, "commitment", "commitment")
                for i, _item in enumerate(commitments if isinstance(commitments, list) else [])
            ]
            + ([("discovery", 0, "discovery", "discovery")] if reply.get("discovery") is not None else [])
        )

    available = {}
    for group, _index, key, _shown in rows(second):
        available[(group, key)] = available.get((group, key), 0) + 1
    dropped, retained = [], 0
    for group, index, key, shown in rows(first):
        rejected_row = any(
            field == group or field == f"{group}.{index}" or field.startswith(f"{group}.{index}.") for field in rejected
        )
        if not rejected_row:
            retained += 1
            if available.get((group, key), 0):
                available[(group, key)] -= 1
            else:
                dropped.append(shown)
    return dropped, retained > 0 and not rows(second)
