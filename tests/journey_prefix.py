"""Shared default-policy prefixes for the whole-game journey tests."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from storygame.personas import (
    PERSONAS,
    _legacy_package,
    _resolution_complete,
    _ScriptedProvider,
    _select_thorough,
    _turn_cap,
)
from storygame.runtime.contracts import RuntimeContractError
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeSnapshot, RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
PLAYED = _legacy_package(PACKAGE)

BENCH_DISCOVERY_REQUIRED = frozenset({"k_sl_1b_a_r1", "k_sl_1b_a_r2", "k_sl_1b_b_r1"})
ACTION_COMMANDS = {
    "k_sl_1a_a_r1": "Inspect the back door.",
    "k_sl_1a_m_r1": "Inspect the drawer markings.",
    "k_sl_1b_g_r1": "Watch the stranger.",
    "k_sl_2a_g_r1": "Trace the return line.",
    "k_sl_2a_h_r1": "Look at the camera.",
    "k_sl_1c_h_r1": "Compare the number on the blanket with my sequence.",
    "k_sl_1a_j_r3": sw("Check the call log on $friend.first's phone."),
}


@dataclass(frozen=True)
class PrefixCheckpoint:
    snapshot: RuntimeSnapshot
    picked: tuple[str, ...]
    forced_exits: tuple[tuple[str, str], ...]
    scenes: tuple[str, ...]
    entry_texts: tuple[str, ...]
    provider_selected: tuple[str, ...]
    provider_handoff_ids: tuple[tuple[str, ...], ...]
    default_selection: str | None


@dataclass(frozen=True)
class DefaultWalk:
    checkpoints: tuple[PrefixCheckpoint, ...]
    final_snapshot: RuntimeSnapshot
    picked: tuple[str, ...]
    forced_exits: tuple[tuple[str, str], ...]
    scenes: tuple[str, ...]
    entry_texts: tuple[str, ...]


@dataclass
class JourneyRun:
    state: RuntimeState
    picked: list[str]
    forced_exits: list[tuple[str, str]]
    scenes: list[str]
    entry_texts: list[str]


def _siblings() -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for item in PLAYED.knowledge.knowledge:
        if item.source.storylet_id:
            result.setdefault(item.source.storylet_id, []).append(item.id)
    return result


def _blocked_for(preferred: tuple[str, ...]) -> set[str]:
    siblings = _siblings()
    blocked = {
        sibling
        for item_id in preferred
        for sibling in siblings[PLAYED.knowledge_indexes.by_id[item_id].source.storylet_id]
        if sibling not in preferred
    }
    for incident in PLAYED.incidents:
        if not incident.recovery_storylet_id:
            continue
        recovery_ids = {
            item.id for item in PLAYED.knowledge.knowledge if item.source.storylet_id == incident.recovery_storylet_id
        }
        if not set(preferred) & recovery_ids:
            continue
        blocked.update(
            item.id
            for item in PLAYED.knowledge.knowledge
            if item.source.storylet_id in {outcome.storylet_id for outcome in incident.outcomes}
        )
    return blocked


def _preferred_selection(preferred, offered, picked):
    return next(
        (item_id for item_id in preferred if item_id not in picked and any(c.id == item_id for c in offered)),
        None,
    )


def _preferred_command(preferred: tuple[str, ...], picked: list[str] | tuple[str, ...]) -> str:
    return next(
        (ACTION_COMMANDS[item_id] for item_id in preferred if item_id not in picked and item_id in ACTION_COMMANDS),
        "",
    )


def _move_to_truck(state: RuntimeState) -> None:
    world = world_for(PLAYED, state.facts)
    assert world.move("player", "outside_house").ok
    assert world.move("player", "truck_driver_seat").ok
    apply_world_effects(PLAYED, state.facts)
    assert world_for(PLAYED, state.facts).parent("player") == "truck_driver_seat"


def _fact_true(state: RuntimeState, predicate: str) -> bool:
    return any(fact.predicate == predicate and fact.value == "true" for fact in state.facts.asserted)


def _with_bench_discovery(preferred: tuple[str, ...]) -> tuple[str, ...]:
    if BENCH_DISCOVERY_REQUIRED.intersection(preferred) and "k_sl_1b_d_r1" not in preferred:
        return ("k_sl_1b_d_r1", *preferred)
    return preferred


def _offered(
    engine: RuntimeEngine,
    state: RuntimeState,
    blocked: set[str],
    player_input: str = "",
    preferred: tuple[str, ...] = (),
):
    engine._activate_pacing()
    projection = engine.projector.project(state, PLAYER_AUDIENCE, player_input)
    candidates = tuple(candidate for candidate in projection.candidates if candidate.id not in blocked)
    candidate_ids = {candidate.id for candidate in candidates}
    preferred_candidates = tuple(
        candidate
        for preferred_id in preferred
        for candidate in projection.reveal_universe
        if candidate.id == preferred_id and candidate.id not in blocked and candidate.id not in candidate_ids
    )
    return candidates + preferred_candidates


def _turn(
    engine: RuntimeEngine,
    provider: _ScriptedProvider,
    state: RuntimeState,
    picked: list[str],
    forced_exits: list[tuple[str, str]],
    scenes: list[str],
    entry_texts: list[str],
    preferred: tuple[str, ...],
    blocked: set[str],
    offered=None,
) -> None:
    action_input = _preferred_command(preferred, picked)
    if offered is None:
        offered = _offered(engine, state, blocked, action_input)
    wanted = _preferred_selection(preferred, offered, picked)
    selected = wanted or _select_thorough(PLAYED, state, offered)
    provider.selected = (selected,) if selected else ()
    scene_before = state.current_scene_id
    player_input = action_input or PERSONAS["thorough"]
    try:
        result = engine.turn(player_input)
    except (ProposalValidationError, RuntimeContractError):
        provider.selected = ()
        selected = None
        engine.turn(player_input)
    if selected and engine.last_attempt.outcome == "committed":
        picked.append(selected)
    if state.current_scene_id != scene_before:
        scenes.append(state.current_scene_id)
        if state.current_scene_id == "2A":
            entry_texts.extend(segment.text for segment in result.segments)
        if engine.last_attempt.transition_cause in ("forced", "timer"):
            forced_exits.append((scene_before, engine.last_attempt.transition_cause))


@lru_cache(maxsize=1)
def _default_walk() -> DefaultWalk:
    state = RuntimeState.bootstrap(PLAYED)
    assert world_for(PLAYED, state.facts).move("player_laptop", "player").ok
    provider = _ScriptedProvider(PLAYED, state)
    engine = RuntimeEngine(state, provider)
    picked: list[str] = []
    forced_exits: list[tuple[str, str]] = []
    scenes = [state.current_scene_id]
    entry_texts: list[str] = []
    checkpoints: list[PrefixCheckpoint] = []
    for _ in range(_turn_cap(PLAYED)):
        if _resolution_complete(state):
            break
        offered = _offered(engine, state, set())
        selected = _select_thorough(PLAYED, state, offered)
        checkpoints.append(
            PrefixCheckpoint(
                snapshot=state.snapshot(),
                picked=tuple(picked),
                forced_exits=tuple(forced_exits),
                scenes=tuple(scenes),
                entry_texts=tuple(entry_texts),
                provider_selected=provider.selected,
                provider_handoff_ids=tuple(provider.handoff_ids),
                default_selection=selected,
            )
        )
        _turn(
            engine,
            provider,
            state,
            picked,
            forced_exits,
            scenes,
            entry_texts,
            (),
            set(),
            offered,
        )
    return DefaultWalk(
        checkpoints=tuple(checkpoints),
        final_snapshot=state.snapshot(),
        picked=tuple(picked),
        forced_exits=tuple(forced_exits),
        scenes=tuple(scenes),
        entry_texts=tuple(entry_texts),
    )


def run(preferred: tuple[str, ...] = ()) -> JourneyRun:
    """Replay only the suffix after the first policy decision divergence."""

    preferred = _with_bench_discovery(preferred)
    blocked = _blocked_for(preferred)
    default = _default_walk()
    # The decision replay must use the checkpoint's restored state and engine,
    # rather than constructing a new state for each candidate projection.
    state = RuntimeState.bootstrap(PLAYED)
    provider = _ScriptedProvider(PLAYED, state)
    engine = RuntimeEngine(state, provider)
    checkpoint_index = None
    for index, checkpoint in enumerate(default.checkpoints):
        state.restore_snapshot(checkpoint.snapshot)
        needs_b_truck = "k_sl_1a_b_r1" in preferred and "k_sl_1a_b_r0" in checkpoint.picked
        needs_k_truck = "k_sl_1a_k_r1" in preferred and _fact_true(state, "friend_lead_actionable")
        if (needs_b_truck or needs_k_truck) and state.current_scene_id == "1A":
            _move_to_truck(state)
        offered = _offered(engine, state, blocked, _preferred_command(preferred, checkpoint.picked))
        wanted = _preferred_selection(preferred, offered, checkpoint.picked)
        desired_selection = wanted or _select_thorough(PLAYED, state, offered)
        if desired_selection != checkpoint.default_selection:
            checkpoint_index = index
            break

    if checkpoint_index is None:
        state.restore_snapshot(default.final_snapshot)
        return JourneyRun(
            state=state,
            picked=list(default.picked),
            forced_exits=list(default.forced_exits),
            scenes=list(default.scenes),
            entry_texts=list(default.entry_texts),
        )

    checkpoint = default.checkpoints[checkpoint_index]
    state.restore_snapshot(checkpoint.snapshot)
    needs_b_truck = "k_sl_1a_b_r1" in preferred and "k_sl_1a_b_r0" in checkpoint.picked
    needs_k_truck = "k_sl_1a_k_r1" in preferred and _fact_true(state, "friend_lead_actionable")
    if (needs_b_truck or needs_k_truck) and state.current_scene_id == "1A":
        _move_to_truck(state)
    provider.selected = checkpoint.provider_selected
    provider.handoff_ids = list(checkpoint.provider_handoff_ids)
    picked = list(checkpoint.picked)
    forced_exits = list(checkpoint.forced_exits)
    scenes = list(checkpoint.scenes)
    entry_texts = list(checkpoint.entry_texts)
    for _ in range(checkpoint_index, _turn_cap(PLAYED)):
        if _resolution_complete(state):
            break
        _turn(engine, provider, state, picked, forced_exits, scenes, entry_texts, preferred, blocked)
    return JourneyRun(state, picked, forced_exits, scenes, entry_texts)
