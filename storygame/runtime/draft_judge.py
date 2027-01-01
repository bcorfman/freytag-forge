"""Reply-only judging for prepared draft pieces."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import replace

from storygame.runtime.contracts import ResolvedTurnProposal, TurnProposal
from storygame.runtime.delivery_text import resolve_delivery_text, true_fact_ids
from storygame.runtime.draft_additions import (
    _name_words_in_command,
    _words,
    apply_additions,
    denied_addition_refs,
    validate_placements,
)
from storygame.runtime.draft_changes import apply_changes
from storygame.runtime.draft_checks import held_story_move_fields, review_reasons, story_break_for
from storygame.runtime.draft_commitments import apply_commitments
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_names import bind_name, extended_entity
from storygame.runtime.draft_nudge import apply_nudges, nudge_deliveries
from storygame.runtime.draft_pressure import with_pressure_moment
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_records import (
    clarification_stop,
    clarify_failure,
    committed_reply_fields,
    committed_state_fields,
    finish_refusal,
    fixed_candidates,
    fixed_ids,
    fixed_refusal_fields,
    model_call,
    pacing_fields,
    record_update,
    refusal,
)
from storygame.runtime.draft_repair import _command_vehicle, missing_player_named_name
from storygame.runtime.draft_reply import Change, ReplyRefused, parse_draft_reply, parse_review_reply
from storygame.runtime.draft_request import active_passage
from storygame.runtime.draft_review import review_payload
from storygame.runtime.draft_route import return_to_route
from storygame.runtime.draft_threads import apply_thread_effects, sent_closing_thread_ids, with_closing_line
from storygame.runtime.draft_travel import reachable_places
from storygame.runtime.draft_types import (
    DraftContext,
    DraftLineResult,
    DraftRequest,
    PendingReview,
    PreparedPiece,
)
from storygame.runtime.engine import NarrationSegment, RuntimeEngine
from storygame.runtime.engine_text import draft_name, fixed_article_name, protagonist_name
from storygame.runtime.facts import Fact
from storygame.runtime.reference_binding import _explicit_names
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE, explain_reveal
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError, unconveyed_terms
from storygame.runtime.world_model import apply_world_effects, world_for


def judge_draft(
    prepared: PreparedPiece,
    raw: str,
    *,
    earlier: Sequence[PieceRecord] = (),
    draft_calls: list[dict[str, object]] | None = None,
    fixed_told: frozenset[str] = frozenset(),
    answered_entity_id: str | None = None,
) -> DraftLineResult | PendingReview:
    """Judge one already-obtained draft reply and prepare any review."""
    context = _build_context(prepared, raw, earlier, draft_calls, fixed_told, answered_entity_id)
    if isinstance(context, DraftLineResult):
        return context
    held_fields = held_story_move_fields(context.before, context.starting, context.change_result.records)
    if held_fields:
        record = finish_refusal(
            context.base,
            stop="piece_failure",
            refusals=[refusal(9, "held_story_move", held_fields)],
            raw_replies=[context.raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            model_calls=context.draft_calls,
            usable=True,
        )
        return DraftLineResult("", (record,))
    owned_by_handle = {
        handle: _discovery_owned_moves(context, reveal_id) for handle, reveal_id in prepared.request.handles.items()
    }
    owned = set().union(*owned_by_handle.values())
    claimed_handle = context.reply.discovery
    if claimed_handle is not None:
        owned.difference_update(owned_by_handle.get(claimed_handle, ()))
    world = world_for(prepared.state.package, context.starting.facts)
    refused_changes = [
        (index, record)
        for index, record in enumerate(context.change_result.records)
        if (
            _change_field(record, "op") == "place"
            and _change_field(record, "thing") in owned
            and (
                world.is_a(_change_field(record, "to"), "character") or world.is_a(_change_field(record, "to"), "group")
            )
        )
    ]
    if refused_changes:
        refused_things = {record["thing"] for _, record in refused_changes}
        handles = sorted(
            handle
            for handle, handle_owned in owned_by_handle.items()
            if handle != claimed_handle and handle_owned & refused_things
        )
        fields = [f"changes.{index}" for index, _ in refused_changes]
        record = finish_refusal(
            context.base,
            stop="piece_failure",
            refusals=[
                refusal(12, "find_owns_custody", fields, term=" or ".join(handles)),
            ],
            raw_replies=[context.raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            model_calls=context.draft_calls,
            usable=True,
        )
        return DraftLineResult("", (record,))
    if context.review_request is None:
        return _commit(context)
    return _pending_review(context)


def finish_review(pending: PendingReview, review_raw: str) -> DraftLineResult:
    """Evaluate a review reply against copies of the pending transaction."""
    context = _copy_pending_context(pending)
    context.review_raw = review_raw
    outcome = _review_outcome(context, review_raw)
    if isinstance(outcome, DraftLineResult):
        return outcome
    context.discovery, context.review = outcome
    if context.discovery is not None:
        if context.discovery["verdict"] != "yes":
            return _commit_without_discovery_context(context, review_raw)
        context.discovery["granted"] = True
    return _commit(context)


def _discovery_owned_moves(context: DraftContext, claim_id: str | None = None) -> set[str]:
    package = context.prepared.state.package
    if claim_id is None:
        claim_id = context.prepared.request.handles.get(context.discovery["requested"])
    world = world_for(package, context.prepared.state.facts)
    return {
        effect.move
        for established in package.knowledge_indexes.by_id[claim_id].establishes
        for effect in package.world.fact_effects.get(established.fact_id, ())
        if effect.move is not None and not world.is_a(effect.move, "character") and not world.is_a(effect.move, "group")
    }


def _change_field(record, field: str):
    if isinstance(record, Mapping):
        return record.get(field)
    return getattr(record, field, None)


def _find_covers_reply(starting, reveal_id, reply, changes) -> bool:
    item = starting.package.knowledge_indexes.by_id[reveal_id]
    owned = _find_owned_entities(starting, item)
    return (
        not reply.additions
        and not reply.commitments
        and all(_change_field(record, "thing") in owned for record in changes.records)
    )


def _find_owned_entities(starting, item) -> set[str]:
    owned = {
        effect.move
        for fact in item.establishes
        for effect in starting.package.world.fact_effects.get(fact.fact_id, ())
        if effect.move
    }
    owned |= set(item.entity_ids) | set(item.reach_entity_ids)
    return owned


def _authored_only_reveal_id(prepared, starting, reply, forced_discovery) -> str | None:
    if reply.discovery is None:
        return None
    reveal_id = prepared.request.handles[reply.discovery]
    item = starting.package.knowledge_indexes.by_id[reveal_id]
    if not item.authored_only:
        return None
    if forced_discovery is None and not explain_reveal(starting, PLAYER_AUDIENCE, item).eligible:
        return None
    return reveal_id


def _keep_authored_only_changes(starting, reply):
    invented_names = {value.casefold() for addition in reply.additions for value in (addition.ref, addition.name)}
    return tuple(
        change
        for change in reply.changes
        if bind_name(starting, change.thing).status == "bound"
        and not any(
            value is not None and value.casefold() in invented_names for value in (change.thing, change.by, change.to)
        )
    )


def _commit_without_discovery_context(context: DraftContext, review_raw: str) -> DraftLineResult:
    owned = _discovery_owned_moves(context)
    fields = [
        f"changes.{i}"
        for i, record in enumerate(context.change_result.records)
        if _change_field(record, "op") == "place" and _change_field(record, "thing") in owned
    ]
    if fields:
        record = finish_refusal(
            context.base,
            stop="piece_failure",
            refusals=[refusal(12, "discovery_denied", ["discovery"]), refusal(12, "find_owns_move", fields)],
            raw_replies=[context.raw, review_raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            model_calls=context.draft_calls,
            discovery=context.discovery,
            review=context.review,
            usable=True,
        )
        return DraftLineResult("", (record,))
    denied = refusal(12, "discovery_denied", ["discovery"])
    context.reveal_id = None
    context.delivery_text = None
    try:
        context.proposal, _ = _validated_proposal(
            context.starting,
            context.reply,
            context.engine,
            None,
            None,
            listed_names=listed_text_in(context.prepared.request.payload),
        )
    except ProposalValidationError as error:
        record = finish_refusal(
            context.base,
            stop="piece_failure",
            refusals=[denied, _narration_refusal(error)],
            raw_replies=[context.raw, review_raw],
            parsed=context.parsed,
            prose=context.reply.prose,
            model_calls=context.draft_calls,
            discovery=context.discovery,
            review=context.review,
        )
        return DraftLineResult("", (record,))
    context.base["_draft_prose_published"] = True
    result = _commit(context)
    record = record_update(result.records[-1], {"refusals": [denied], "discovery": context.discovery})
    return DraftLineResult(record.text, (record,))


def _build_context(prepared, raw, earlier, draft_calls, fixed_told, answered_entity_id=None):
    starting = deepcopy(prepared.state)
    base = deepcopy(prepared.base)
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = prepared.projection
    calls = draft_calls if draft_calls is not None else [model_call(True)]
    try:
        reply = parse_draft_reply(
            raw,
            opportunity_handles=prepared.request.handles,
        )
    except ReplyRefused as error:
        return _parse_failure(base, raw, error)
    forced_discovery = prepared.forced_discovery
    claimed_discovery = reply.discovery is not None
    if forced_discovery is not None:
        forced_handle = next(
            handle for handle, reveal_id in prepared.request.handles.items() if reveal_id == forced_discovery
        )
        reply = replace(reply, discovery=forced_handle)
        reply = replace(reply, additions=_additions_the_changes_use(reply))
    authored_only_reveal_id = _authored_only_reveal_id(prepared, starting, reply, forced_discovery)
    if authored_only_reveal_id is not None:
        reply = replace(
            reply,
            additions=(),
            changes=_keep_authored_only_changes(starting, reply),
            commitments=(),
        )
    denied_refs = denied_addition_refs(
        reply.prose,
        reply.additions,
        reply.changes,
        reply.commitments,
        command=prepared.request.payload["command"],
    )
    denied_names = [addition.name for addition in reply.additions if addition.ref in denied_refs]
    dropped_addition_refusals = []
    dropped_addition_fallback = None
    parsed = _json_reply(reply, raw)
    if denied_refs:
        reply = replace(
            reply, additions=tuple(addition for addition in reply.additions if addition.ref not in denied_refs)
        )
    stopped = _early_stop(prepared, starting, base, raw, parsed, reply, fixed_told, answered_entity_id)
    if stopped is not None:
        return stopped
    addition_snapshot = starting.snapshot()
    additions = apply_additions(
        starting,
        reply.additions,
        reply.changes,
        handles=prepared.request.handles,
        command=prepared.request.payload["command"],
        makes=reply.attempt.makes,
        about=reply.attempt.about,
    )
    if additions.refusals:
        dropped = _drop_refused_additions(reply, additions.refusals)
        if dropped is None:
            record = finish_refusal(
                base,
                stop="piece_failure",
                refusals=additions.refusals,
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
            )
            return DraftLineResult("", (record,))
        starting.restore_snapshot(addition_snapshot)
        dropped_addition_refusals = list(additions.refusals)
        reply, dropped_names = dropped
        denied_names.extend(dropped_names)
        dropped_addition_fallback = _dropped_addition_fallback(base, parsed, additions.refusals)
        additions = apply_additions(
            starting,
            reply.additions,
            reply.changes,
            handles=prepared.request.handles,
            command=prepared.request.payload["command"],
            makes=reply.attempt.makes,
            about=reply.attempt.about,
        )
        if additions.made:
            dropped_addition_fallback = None
        if additions.refusals:
            record = finish_refusal(
                base,
                stop="piece_failure",
                refusals=additions.refusals,
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
            )
            return DraftLineResult("", (record,))
    changes = _apply_reply_changes(
        prepared, starting, base, raw, parsed, reply, additions, fixed_told, answered_entity_id
    )
    if isinstance(changes, DraftLineResult):
        return changes
    additions = validate_placements(starting, reply.additions, additions)
    if additions.refusals:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=additions.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    commitment_result = apply_commitments(starting, reply.commitments, addition_records=additions.records)
    if commitment_result.refusals:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=commitment_result.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    exact_handoff_claim = (
        reply.discovery is not None
        and starting.package.knowledge_indexes.by_id[prepared.request.handles[reply.discovery]].draft_exact_handoff
    )
    if exact_handoff_claim and dropped_addition_fallback is not None:
        reply = replace(reply, discovery=None)
        forced_discovery = None
    proposal = _build_proposal(prepared, starting, base, raw, parsed, reply, engine, changes)
    if isinstance(proposal, DraftLineResult):
        return proposal
    forced_handle = next(
        (handle for handle, reveal_id in prepared.request.handles.items() if reveal_id == forced_discovery), None
    )
    command = prepared.request.payload["command"].strip().casefold()
    if command.startswith("please "):
        command = command[7:].lstrip()
    game_owned_discovery = forced_discovery is not None or (
        claimed_discovery
        and not exact_handoff_claim
        and any(command.startswith(f"{verb} ") for verb in ("plug", "insert", "read", "view", "check"))
    )
    discovery = proposal[4]
    if game_owned_discovery:
        requested_handle = forced_handle if forced_handle is not None else reply.discovery
        discovery = {"requested": requested_handle, "verdict": None, "granted": True}
    return DraftContext(
        prepared=prepared,
        raw=raw,
        reply=reply,
        parsed=parsed,
        starting=starting,
        before=prepared.before,
        base=base,
        source_state=prepared.source_state,
        engine=engine,
        change_result=changes,
        addition_result=additions,
        commitment_result=commitment_result,
        proposal=proposal[0],
        reveal_id=proposal[1],
        delivery_text=proposal[2],
        resolver_projection=proposal[3],
        discovery=discovery,
        review_request=proposal[5] if not game_owned_discovery else None,
        review_reasons=proposal[6],
        review=None,
        draft_calls=calls,
        earlier=earlier,
        denied_additions=denied_names,
        dropped_addition_refusals=dropped_addition_refusals,
        dropped_addition_fallback=dropped_addition_fallback,
        forced_discovery=forced_discovery is not None,
    )


def _drop_refused_additions(reply, refusals):
    fields = [field for item in refusals for field in item.get("fields", ())]
    if not fields or any(not field.startswith("additions") for field in fields):
        return None
    indexes = {
        int(match.group(1))
        for field in fields
        if (match := re.fullmatch(r"additions\.(\d+)(?:\..*)?", field)) is not None
    }
    refused = tuple(addition for index, addition in enumerate(reply.additions) if not indexes or index in indexes)
    refused_sources = {
        source.casefold()
        for addition in refused
        for source in addition.made_from
        if any(source.casefold() == candidate.name.casefold() for candidate in reply.additions)
    }
    dropped = tuple(
        addition
        for index, addition in enumerate(reply.additions)
        if (not indexes or index in indexes) and addition.name.casefold() not in refused_sources
    )
    if refused_sources:
        dropped = tuple(addition for addition in reply.additions if addition.name.casefold() in refused_sources)
    if not dropped:
        return None
    names = {addition.name.casefold() for addition in dropped}
    refs = {addition.ref.casefold() for addition in dropped}

    def refers(value):
        return str(value).casefold() in names | refs

    changes = tuple(
        change for change in reply.changes if not any(refers(value) for value in (change.thing, change.by, change.to))
    )
    commitments = tuple(
        commitment
        for commitment in reply.commitments
        if not any(refers(value) for value in (commitment.by, commitment.to, *commitment.about) if value is not None)
    )
    kept = tuple(
        replace(
            addition,
            made_from=tuple(source for source in addition.made_from if source.casefold() not in names),
        )
        if addition.made_from
        else addition
        for addition in reply.additions
        if addition not in dropped
    )
    return (
        replace(reply, additions=kept, changes=changes, commitments=commitments),
        [addition.name for addition in dropped],
    )


def _dropped_addition_fallback(base, parsed, refusals):
    fallback_state = base.get("_fallback_state")
    command = base.get("command", "")
    missing_name = None
    for item in refusals:
        refusal_item = item.model_dump(mode="python") if hasattr(item, "model_dump") else item
        if refusal_item.get("code") not in {"player_named_creation", "name_not_available"}:
            continue
        name = missing_player_named_name(parsed, command, refusal_item, state=fallback_state)
        if name is None:
            name = missing_player_named_name(parsed, command, refusal_item)
        if name is not None and _name_words_in_command(name, _words(command)):
            missing_name = name
            break
    if missing_name is None:
        return None
    entity_id = extended_entity(fallback_state, missing_name)
    if entity_id is not None:
        addition_kind = "thing"
        for addition in parsed.get("additions", ()):
            if isinstance(addition, Mapping) and str(addition.get("name", "")).casefold() == missing_name.casefold():
                addition_kind = addition.get("kind", "thing")
                break
        world = world_for(fallback_state.package, fallback_state.facts)
        entity_is_person = world.is_a(entity_id, "character") or world.is_a(entity_id, "group")
        if (addition_kind == "character") == entity_is_person:
            return None
    return fallback_line(
        fallback_state, tuple(base.get("offered", {}).values()), missing_name=missing_name, command=command
    )


def _json_reply(reply, raw):
    value = json.loads(raw)
    assert isinstance(value, dict)
    return value


def _parse_failure(base, raw, error):
    step = 8 if error.code == "unknown_handle" and error.field == "discovery" else 4
    fields = [error.field] if error.field else []
    record = finish_refusal(
        base, stop="piece_failure", refusals=[refusal(step, error.code, fields)], raw_replies=[raw], usable=step == 8
    )
    return DraftLineResult("", (record,))


def _early_stop(prepared, starting, base, raw, parsed, reply, fixed_told=frozenset(), answered_entity_id=None):
    if reply.clarify:
        options, unavailable = [], []
        for index, name in enumerate(reply.clarify):
            binding = bind_name(starting, name)
            if binding.status != "bound":
                unavailable.append(f"clarify.{index}")
            else:
                world = world_for(starting.package, starting.facts)
                options.append((binding.entity_id, draft_name(starting, binding.entity_id, world)))
        if unavailable:
            return DraftLineResult(
                "", (clarify_failure(base, raw, parsed, reply.prose, "name_not_available", unavailable),)
            )
        if answered_entity_id in {item[0] for item in options}:
            return DraftLineResult(
                "", (clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),)
            )
        if len({item[0] for item in options}) != len(options) or len({item[1].casefold() for item in options}) != len(
            options
        ):
            return DraftLineResult(
                "", (clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),)
            )
        command = prepared.request.payload["command"]
        explicit_spans, _ = _explicit_names(starting, command)
        option_ids = {entity_id for entity_id, _name in options}
        span_owners: dict[str, set[str]] = {}
        for start, end, entity_id in explicit_spans:
            if entity_id in option_ids:
                span_owners.setdefault(command[start:end].casefold(), set()).add(entity_id)
        for entity_id, name in options:
            for match in re.finditer(rf"(?<!\w){re.escape(name)}(?!\w)", command, re.IGNORECASE):
                span_owners.setdefault(command[match.start() : match.end()].casefold(), set()).add(entity_id)
        named_options = {entity_id for owners in span_owners.values() if len(owners) == 1 for entity_id in owners}
        if named_options == option_ids:
            return DraftLineResult(
                "", (clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),)
            )
        record = clarification_stop(base, options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,), question=tuple(options))
    fixed_set = fixed_ids(starting)
    candidates = fixed_candidates(starting, reply, fixed_set, fixed_told)
    if candidates:
        fields = fixed_refusal_fields(starting, reply, set(candidates))
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=[refusal(6, "fixed_in_place", fields)],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    return None


def _apply_reply_changes(
    prepared, starting, base, raw, parsed, reply, additions, fixed_told=frozenset(), answered_entity_id=None
):
    fixed_set = fixed_ids(starting)
    before_changes = deepcopy(starting)
    auto_board = _automatic_boarding_change(starting, reply, prepared.request.payload["command"])
    boarded_vehicle = base.get("_route_walk_boarded")
    if boarded_vehicle is not None:
        world = world_for(starting.package, starting.facts)
        protagonist = starting.package.world.protagonist_id
        vehicle_places = {boarded_vehicle, *world.vehicle_seats(boarded_vehicle)}
        changes = tuple(
            change
            for change in reply.changes
            if not (
                change.op == "place"
                and bind_name(starting, change.thing).entity_id == protagonist
                and bind_name(starting, change.to).entity_id not in vehicle_places
            )
        )
    else:
        changes = reply.changes
    changes = (*changes, auto_board) if auto_board is not None else changes
    change_snapshot = starting.snapshot()

    def apply(applied):
        return apply_changes(
            starting,
            applied,
            attempt_about=reply.attempt.about,
            attempt_relocates=reply.attempt.relocates,
            fixed_ids=fixed_set,
            refs={record["ref"]: record["id"] for record in additions.records},
            answered_entity_id=answered_entity_id,
        )

    result = apply(changes)
    refused = _refused_change_indexes(result.refusals) if _forced_exact_find(prepared) else None
    if refused:
        # The authored find owns the world change, so an invention it makes redundant must not hide it.
        starting.restore_snapshot(change_snapshot)
        kept = tuple(change for index, change in enumerate(changes) if index not in refused)
        reply = replace(
            reply, changes=tuple(change for index, change in enumerate(reply.changes) if index not in refused)
        )
        result = apply(kept)
    if result.clarification_options:
        record = clarification_stop(base, result.clarification_options, raw, parsed, reply.prose)
        return DraftLineResult(record.text, (record,), question=result.clarification_options)
    if result.refusals:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=result.refusals,
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    if result.fixed_thing is not None:
        index = next(
            index
            for index, change in enumerate(reply.changes)
            if change.op == "place" and bind_name(before_changes, change.thing).entity_id == result.fixed_thing
        )
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=[refusal(6, "fixed_in_place", [f"changes.{index}"])],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    return result


def _additions_the_changes_use(reply):
    """Keep only the additions a change names, so a lead the authored find replaces leaves no unnarrated thing."""
    named = {name for change in reply.changes for name in (change.thing, change.to) if name}
    return tuple(addition for addition in reply.additions if addition.ref in named)


def _forced_exact_find(prepared) -> bool:
    forced = prepared.forced_discovery
    return forced is not None and prepared.state.package.knowledge_indexes.by_id[forced].draft_exact_handoff


def _refused_change_indexes(refusals) -> set[int]:
    """Return the change positions refused, or none when any refusal is about something other than a change."""
    indexes: set[int] = set()
    for item in refusals:
        for field in item["fields"] if isinstance(item, dict) else item.fields:
            head, _, tail = field.partition(".")
            if head != "changes" or not tail.split(".")[0].isdigit():
                return set()
            indexes.add(int(tail.split(".")[0]))
    return indexes


def _automatic_boarding_change(state, reply, command):
    """Add the implied move when the draft says the player walks to her vehicle."""
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    if world.vehicle_aboard(protagonist) is not None:
        return None
    command_vehicle_id = _command_vehicle(command, world, protagonist)
    if command_vehicle_id is None:
        return None
    vehicle_id = command_vehicle_id
    vehicle_places = {vehicle_id, *world.vehicle_seats(vehicle_id)}
    if any(
        change.op == "place"
        and bind_name(state, change.thing).entity_id == protagonist
        and bind_name(state, change.to).entity_id in vehicle_places
        for change in reply.changes
    ):
        return None
    reachable, _ = reachable_places(state, protagonist)
    if world.area(vehicle_id) not in reachable:
        return None
    return Change("place", world.name(protagonist), world.name(protagonist), world.name(vehicle_id), False, None)


def _build_proposal(prepared, starting, base, raw, parsed, reply, engine, changes):
    reveal_id = None
    delivery_text = None
    discovery = None
    use_authored_observation = False
    projection = engine.last_projection
    if reply.discovery is not None:
        reveal_id = prepared.request.handles[reply.discovery]
        item = starting.package.knowledge_indexes.by_id[reveal_id]
        eligible = explain_reveal(starting, PLAYER_AUDIENCE, item).eligible
        if eligible:
            delivery_text = resolve_delivery_text(item, true_fact_ids(starting.facts))
        if not eligible or not isinstance(delivery_text, str):
            discovery = {"requested": reply.discovery, "verdict": None, "granted": False}
            record = finish_refusal(
                base,
                stop="piece_failure",
                refusals=[refusal(8, "discovery_not_eligible", ["discovery"])],
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
                discovery=discovery,
            )
            return DraftLineResult("", (record,))
        use_authored_observation = item.authored_only or (
            prepared.forced_discovery == reveal_id
            and item.draft_exact_handoff
            and not (changes.records or reply.commitments)
        )
        passage = active_passage(prepared.state)
        tells = passage is not None and passage.tells == reveal_id
        missing = unconveyed_terms(item.must_convey, reply.prose) if tells else ()
        if missing and not prepared.repair_used and "repair" not in prepared.request.payload:
            record = finish_refusal(
                base,
                stop="piece_failure",
                refusals=[
                    refusal(10, "passage_tells_missing", ["prose"], term=" / ".join(missing)),
                ],
                raw_replies=[raw],
                parsed=parsed,
                prose=reply.prose,
                usable=True,
            )
            return DraftLineResult("", (record,))
    else:
        tells = False
        missing = ()
    include_draft_prose = not use_authored_observation and not (
        reveal_id is not None
        and ((not tells and _find_covers_reply(starting, reveal_id, reply, changes)) or (tells and missing))
    )
    initial_world = world_for(starting.package, RuntimeState.bootstrap(starting.package).facts)
    try:
        proposal, projection = _validated_proposal(
            starting,
            reply,
            engine,
            reveal_id,
            delivery_text,
            listed_names=listed_text_in(prepared.request.payload),
            include_draft_prose=include_draft_prose,
            tell_prose=tells and not missing,
            command=prepared.request.payload["command"],
            initial_world=initial_world,
            append_left_things=not include_draft_prose and reveal_id is not None,
        )
    except ProposalValidationError as error:
        record = finish_refusal(
            base,
            stop="piece_failure",
            refusals=[_narration_refusal(error)],
            raw_replies=[raw],
            parsed=parsed,
            prose=reply.prose,
            usable=True,
        )
        return DraftLineResult("", (record,))
    reasons = tuple(review_reasons(reply, starting, changes.records))
    review = _review_request(prepared, reply, parsed, reveal_id, projection) if reasons else None
    base["_draft_prose_published"] = include_draft_prose
    return proposal, reveal_id, delivery_text, projection, discovery, review, reasons, include_draft_prose


def _narration_refusal(error):
    return refusal(10, error.code or "narration_safety", ["prose"], term=error.term)


def _validated_proposal(
    starting,
    reply,
    engine,
    reveal_id,
    delivery_text,
    *,
    listed_names=(),
    include_draft_prose=True,
    tell_prose=False,
    command="",
    initial_world=None,
    append_left_things=False,
):
    segments = [NarrationSegment(kind="narration", text=reply.prose)] if include_draft_prose else []
    projection = engine.last_projection
    if reveal_id is not None:
        projection = projection.model_copy(update={"candidates": projection.reveal_universe})
        provider = TurnProposal(
            segments=(
                *(() if tell_prose else segments),
                NarrationSegment(
                    kind="narration",
                    text=reply.prose if tell_prose else delivery_text,
                    grounding_ids=(reveal_id,),
                ),
            ),
            selected_knowledge_ids=(reveal_id,),
        )
        proposal, _ = engine.reveal_resolver.resolve(starting, projection, provider, engine.projector, "")
    else:
        proposal = ResolvedTurnProposal(segments=tuple(segments))
    if starting.last_turn_delivery.complication_verbatim and starting.last_turn_delivery.complication_text:
        segments.append(NarrationSegment(kind="narration", text=starting.last_turn_delivery.complication_text))
        proposal = proposal.model_copy(update={"segments": (*proposal.segments, segments[-1])})
    if append_left_things and initial_world is not None:
        published_text = " ".join(segment.text for segment in proposal.segments)
        lines = world_for(starting.package, starting.facts).left_things_on_named_places(
            command,
            initial_world,
            starting.package.world.protagonist_id,
            published_text,
        )
        if lines:
            reminders = tuple(
                NarrationSegment(kind="narration", text=f"{thing[:1].upper()}{thing[1:]} is still at the {place}.")
                for thing, place in lines
            )
            proposal = proposal.model_copy(update={"segments": (*proposal.segments, *reminders)})
    engine.validator.validate_effects(starting, proposal)
    candidate = deepcopy(starting)
    candidate.apply_proposal(proposal, apply_world=False)
    engine.narration_validator.validate(
        starting,
        candidate,
        proposal,
        engine.projector,
        "",
        listed_names=listed_names,
    )
    return proposal, projection


def listed_names_in(payload):
    scene = payload.get("scene", {})
    return tuple(
        row["name"]
        for group in (scene.get("things", ()), scene.get("people", ()))
        for row in group
        if isinstance(row, dict) and isinstance(row.get("name"), str)
    )


def listed_text_in(payload):
    values = list(listed_names_in(payload))

    def collect(value):
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, dict):
            for child in value.values():
                collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    collect(payload.get("scene", {}).get("things", ()))
    collect(payload.get("PLACES", {}))
    return tuple(values)


def _review_request(prepared, reply, parsed, reveal_id, projection):
    return DraftRequest(
        "review",
        prepared.request.piece,
        review_payload(
            command=prepared.piece,
            draft=reply.prose,
            discovery=next(item.earn_when for item in projection.reveal_universe if item.id == reveal_id),
            scene=prepared.request.payload["scene"],
        ),
        {},
    )


def _pending_review(context):
    pending_record = finish_refusal(
        deepcopy(context.base),
        stop="infrastructure",
        raw_replies=[context.raw],
        usable=True,
        line_restored=True,
        model_calls=[*context.draft_calls, model_call(False, "review")],
        discovery=(
            {"requested": context.reply.discovery, "verdict": None, "granted": False}
            if context.reply.discovery is not None
            else None
        ),
        review={
            "requested": True,
            "required_because": list(context.review_reasons),
            "answers_command": None,
            "changes_match": None,
            "conflicts": [],
        },
    )
    return PendingReview(context=context, request=context.review_request, transport_result=pending_record)


def _copy_pending_context(pending: PendingReview) -> DraftContext:
    source = pending.context
    starting = deepcopy(source.starting)
    engine = RuntimeEngine(starting, lambda _request: (_ for _ in ()).throw(AssertionError("provider called")))
    engine.last_projection = deepcopy(source.resolver_projection)
    return DraftContext(
        prepared=source.prepared,
        raw=source.raw,
        reply=deepcopy(source.reply),
        parsed=deepcopy(source.parsed),
        starting=starting,
        before=deepcopy(source.before),
        base=deepcopy(source.base),
        source_state=source.source_state,
        engine=engine,
        change_result=deepcopy(source.change_result),
        addition_result=deepcopy(source.addition_result),
        commitment_result=deepcopy(source.commitment_result),
        proposal=deepcopy(source.proposal),
        reveal_id=source.reveal_id,
        delivery_text=source.delivery_text,
        resolver_projection=deepcopy(source.resolver_projection),
        discovery=deepcopy(source.discovery),
        review_request=source.review_request,
        review_reasons=source.review_reasons,
        review=deepcopy(source.review),
        draft_calls=[*source.draft_calls, model_call(True, "review")],
        earlier=source.earlier,
        denied_additions=list(source.denied_additions),
        dropped_addition_refusals=deepcopy(source.dropped_addition_refusals),
        dropped_addition_fallback=source.dropped_addition_fallback,
        forced_discovery=source.forced_discovery,
        review_raw=None,
    )


def _review_outcome(context, raw):
    try:
        review = parse_review_reply(raw)
    except ReplyRefused:
        context.review_raw = raw
        context.discovery = {"requested": context.reply.discovery, "verdict": "uncertain", "granted": False}
        context.review = {
            "requested": True,
            "required_because": list(context.review_reasons),
            "answers_command": None,
            "changes_match": None,
            "conflicts": [],
        }
        return _commit_without_discovery_context(context, raw)
    discovery = (
        {"requested": context.reply.discovery, "verdict": review.discovery_met, "granted": False}
        if context.reply.discovery is not None
        else None
    )
    review_record = {
        "requested": True,
        "required_because": list(context.review_reasons),
        "answers_command": None,
        "changes_match": None,
        "conflicts": [],
    }
    return discovery, review_record


def _commit(context):
    starting = context.starting
    engine = context.engine
    proposal = deepcopy(context.proposal)
    granted_find = (
        context.reveal_id is not None and bool(context.delivery_text) and bool((context.discovery or {}).get("granted"))
    )
    if context.dropped_addition_fallback is not None:
        segments = proposal.segments
        if segments and segments[0].text == context.reply.prose and not segments[0].grounding_ids:
            segments = segments[1:]
        if granted_find:
            proposal = proposal.model_copy(update={"segments": segments})
        else:
            fallback = NarrationSegment(kind="narration", text=context.dropped_addition_fallback)
            proposal = proposal.model_copy(update={"segments": (fallback, *segments)})
    staged_cue_fact_id, staged_cue_stage = starting.staged_cue_fact_id, starting.staged_cue_stage
    canonical_event_id = None
    candidate_facts = starting.facts.clone()
    for operation in proposal.operations:
        starting._apply_operation(candidate_facts, operation)
    for event in proposal.events:
        for operation in event.operations:
            starting._apply_operation(candidate_facts, operation)
    deliveries = nudge_deliveries(starting, candidate_facts, proposal.narration)
    if deliveries is not None:
        proposal = apply_nudges(proposal, starting, deliveries)
    elif starting.staged_handoff_fact_ids:
        proposal, canonical_event_id = engine._prepare_handoff(proposal)
    world = world_for(starting.package, starting.facts)
    reply_sentences = re.split(r"(?<=[.!?])\s+", context.reply.prose)

    def _world_names(change):
        thing_id = change["thing"]
        return (*world.names(thing_id), *world.scoped_aliases(thing_id))

    opening_segments = tuple(
        NarrationSegment(
            kind="narration",
            text=(
                f"{protagonist_name(starting.package)} opens "
                f"{fixed_article_name(world_for(starting.package, starting.facts).name(change['thing']))}."
            ),
        )
        for change in context.change_result.records
        if change.get("engine_added")
        and change["op"] == "state"
        and not any(
            re.search(r"\b(?:opens|opening)\b", sentence, re.IGNORECASE)
            and any(
                re.search(rf"(?<!\w){re.escape(name)}(?!\w)", sentence, re.IGNORECASE) for name in _world_names(change)
            )
            for sentence in reply_sentences
        )
    )
    if opening_segments:
        proposal = proposal.model_copy(update={"segments": opening_segments + proposal.segments})
    boarding_lines = _new_boarding_lines(starting, context.before)
    if boarding_lines:
        boarding_segments = tuple(NarrationSegment(kind="narration", text=line) for line in boarding_lines)
        segments = (*proposal.segments, *boarding_segments)
        proposal = proposal.model_copy(update={"segments": segments})
    starting.apply_proposal(proposal, canonical_event_ids=(canonical_event_id,) if canonical_event_id else ())
    story_break = story_break_for(context.before, starting, context.change_result.records)
    if story_break is not None:
        starting.facts.assert_fact(Fact(predicate=story_break.fact, subject="story", value="true"))
        for fact_id, value in story_break.also_sets.items():
            starting.facts.assert_fact(Fact(predicate=fact_id, subject="story", value=str(value).lower()))
        apply_world_effects(starting.package, starting.facts)
    finished = engine._complete_accepted_turn(
        proposal,
        before=context.before,
        canonical_event_id=canonical_event_id,
        staged_cue_fact_id=staged_cue_fact_id,
        staged_cue_stage=staged_cue_stage,
        compose_staged_cue=True,
    )
    if (
        context.dropped_addition_fallback is not None
        and starting.current_scene_id != context.before.current_scene_id
        and finished.segments
        and finished.segments[0].text == context.dropped_addition_fallback
    ):
        finished = finished.model_copy(update={"segments": finished.segments[1:]})
    return _record_commit(context, starting, finished)


def _new_boarding_lines(state, before):
    world = world_for(state.package, state.facts)
    previous = world_for(state.package, before.facts)
    protagonist = state.package.world.protagonist_id
    vehicle = world.vehicle_aboard(protagonist)
    if vehicle is None or previous.vehicle_aboard(protagonist) is not None:
        return ()
    seat = world.current_seat(protagonist)
    if seat is None:
        return ()
    items = {item.id: item for item in state.package.world.items}
    lines = []
    if items.get(seat) is not None and items[seat].enter_text:
        lines.append(items[seat].enter_text)
    for item_id in sorted(items):
        item = items[item_id]
        if (
            item_id != protagonist
            and item.notice_text
            and world.is_visible(item_id)
            and world.holder(item_id) != protagonist
            and vehicle in world.chain(item_id)
        ):
            lines.append(item.notice_text)
    return tuple(lines)


def _record_commit(context, starting, finished):
    state = context.prepared.source_state
    baseline = context.base["_baseline"]
    values = {key: value for key, value in context.base.items() if not key.startswith("_")}
    values.update(
        **committed_reply_fields(context, state),
        **committed_state_fields(context.before, starting, finished),
    )
    route_result = return_to_route(starting, context.before, values["text"])
    values.update(route_result["record"])
    final_text = route_result["text"]
    values.update(committed_state_fields(context.before, starting, finished))
    values["text"] = final_text
    record = PieceRecord(**values)
    record = with_closing_line(
        starting, apply_thread_effects(starting, record, set(sent_closing_thread_ids(context.earlier)))
    )
    record = with_pressure_moment(starting, record, context.earlier)
    values["thread_events"] = record.thread_events
    values["text"] = record.text
    values.update(pacing_fields(record, context.earlier, baseline))
    passage = active_passage(context.prepared.state)
    if (
        passage is not None
        and passage.sets is not None
        and all(word.casefold() in record.text.casefold() for word in passage.words)
    ):
        starting.facts.assert_fact(Fact(predicate=passage.sets, subject="story", value="true"))
        values.update(committed_state_fields(context.before, starting, finished))
    record = PieceRecord(**values)
    state.restore_snapshot(starting.snapshot())
    return DraftLineResult(record.text, (record,))
