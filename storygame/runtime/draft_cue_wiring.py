"""Runtime-state adapter for the story-agnostic draft cue rules."""

from __future__ import annotations

from storygame.runtime.draft_cues import choose_cue, cue_lines
from storygame.runtime.draft_detour import goal_off, pressure_sentence
from storygame.runtime.draft_fallback import bearing_name, bearing_thing
from storygame.runtime.draft_names import known_ids
from storygame.runtime.draft_nudge import nudge_delivery_for_turn
from storygame.runtime.draft_pacing import stall_count
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_request import offered_opportunities
from storygame.runtime.draft_threads import closing_points_to, pending_closing_cue
from storygame.runtime.validation import predicate_matches
from storygame.runtime.world_model import world_for


def tentpole_for(package, facts_added: tuple[dict, ...] | list[dict]) -> str | None:
    if package is None or not facts_added:
        return None
    narrated = {
        fact.get("subject")
        for fact in facts_added
        if fact.get("predicate") == "knowledge_narrated" and str(fact.get("value")).lower() == "true"
    }
    sources = {
        (item.source.storylet_id, item.source.realization_id)
        for item in package.knowledge.knowledge
        if item.id in narrated and item.source.kind == "storylet_realization"
    }
    return next(
        (
            outcome.id
            for incident in package.incidents
            for outcome in incident.outcomes
            if (outcome.storylet_id, outcome.realization_id) in sources
        ),
        None,
    )


def build_draft_cue(state, earlier: tuple[PieceRecord, ...], projection):
    scene = state.current_scene_id
    turn_in_scene = state.turn_index - state.scene_entered_at_turn
    metadata = next(item.metadata for item in state.package.scenes if item.metadata.scene_id == scene)
    world = world_for(state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    known = known_ids(state)
    scene_view = world.scene_view(protagonist)
    scene_view_ids = {entry.entity_id for entry in scene_view}
    subjects = tuple(
        npc.id
        for npc in state.package.world.npcs
        if npc.id != protagonist
        and npc.id in known
        and npc.id in scene_view_ids
        and world.area(npc.id) == world.area(protagonist)
        and world.status(npc.id) is None
    )
    events = [
        event
        for event in state.package.pacing.events
        if event.scene_id == scene
        and event.id not in state.fired_event_ids
        and event.realizations
        and all(predicate_matches(predicate, state.facts) for predicate in event.when)
        and (
            event.where is None
            or world.area(protagonist) == event.where
            or world.contains(event.where, protagonist)
            or event.realizations[0].elsewhere is not None
        )
    ]
    beat_now = state.last_turn_delivery.complication_text is not None or any(
        event.at_turn <= turn_in_scene for event in events
    )
    beat_next = any(event.at_turn == turn_in_scene + 1 for event in events)
    nudge_now = (bool(state.staged_handoff_fact_ids) and nudge_delivery_for_turn(state, state.facts) is not None) or (
        state.staged_cue_fact_id is not None and state.staged_cue_stage == 2
    )
    offered = offered_opportunities(projection)
    off_route = goal_off(state)
    closing = pending_closing_cue(state, earlier, off_route=off_route)
    cue = choose_cue(
        earlier,
        scene=scene,
        phase=metadata.freytag_phase,
        turn_in_scene=turn_in_scene,
        stall_count=0 if off_route else stall_count(earlier, scene),
        beat_now=beat_now,
        beat_next=beat_next,
        nudge_now=nudge_now,
        subjects=subjects,
        goal_pick=(lambda _exclude: None)
        if off_route
        else lambda exclude: bearing_thing(state, tuple(offered.values()), exclude=exclude),
        closing=closing,
    )
    if off_route and cue is not None and cue.get("kind") == "goal":
        cue = None
    if cue is None:
        return None, []
    name = None
    if cue.get("entity_id") is not None:
        name = bearing_name(state, cue["entity_id"])
    wants = metadata.wants.get(cue["entity_id"]) if cue.get("entity_id") is not None else None
    points_to = closing_points_to(state, cue["thread_id"]) if cue.get("kind") == "closing" else None
    pressure = pressure_sentence(state) or projection.pressure
    return cue, cue_lines(cue, name=name, pressure=pressure, points_to=points_to, wants=wants)
