from __future__ import annotations

from pathlib import Path

import pytest

from storygame.personas import _ScriptedProvider
from storygame.runtime.contracts import join_narration
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."
DOOR_COMMAND = "Use the route token on the transfer stair door."


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start(scene_id: str, facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    snapshot = load_entry_snapshot(STORY, scene_id)
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


def test_2b_missed_window_recovery_is_narrated() -> None:
    """The missed archive window tells the player they may leave with the retained case and a route to $friend.first."""
    state, engine, provider = _start("2B", ("audit_window_missed", "audit_reaches_stacks"))
    assert _fact(state, "audit_window_missed")
    assert _fact(state, "audit_reaches_stacks")
    assert not _fact(state, "theorist_name_kept")
    assert not _fact(state, "theorist_name_erased")
    narration: list[str] = []
    recovery_narration = ""

    for _ in range(14):
        provider.selected = ()
        result = engine.turn(STALL_COMMAND)
        turn_text = join_narration(result.segments)
        narration.append(turn_text)
        if "audit_recovery_2b" in state.fired_event_ids:
            recovery_narration = turn_text
            break
        if state.current_scene_id != "2B" or state.story_complete:
            break

    text = (recovery_narration or " ".join(narration)).casefold()
    assert "let the woman walk" in text
    assert "retained" in text
    assert "get word to them" in text
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "player"


def test_2c_undecided_purge_path_commits_what_it_narrates() -> None:
    """The undecided purge recovery narrates the carts, ticket, and forced lock while committing those world changes."""
    state, engine, provider = _start("2C")
    assert not any(_fact(state, fact_id) for fact_id in ("case_kept", "case_handed_over", "case_swapped"))
    narration: list[str] = []

    for _ in range(16):
        provider.selected = ()
        result = engine.turn(STALL_COMMAND)
        narration.append(join_narration(result.segments))
        if state.current_scene_id != "2C" or state.story_complete:
            break

    text = " ".join(narration).casefold()
    assert "carts roll" in text
    assert "folded ticket" in text
    assert "lock cracks open" in text
    assert _fact(state, "carts_gone")
    assert _fact(state, "transfer_door_forced")
    assert not _fact(state, "transfer_door_opened")
    world = world_for(PACKAGE, state.facts)
    assert world.exists("route_ticket") and world.parent("route_ticket") == "player"


def test_2c_notched_door_storylet_is_closed_once_the_door_was_forced() -> None:
    """The notched-door opening cannot be credited after the transfer door was forced.

    It works before either door fact.
    """
    state, engine, provider = _start("2C", ("combined_broadcast_rescue_plan_known", "transfer_door_forced"))
    provider.selected = ("k_sl_2c_i_r1",)
    with pytest.raises(ProposalValidationError, match="not eligible"):
        engine.turn(DOOR_COMMAND)
    assert not _fact(state, "transfer_door_opened")

    control, control_engine, control_provider = _start("2C", ("combined_broadcast_rescue_plan_known",))
    assert world_for(PACKAGE, control.facts).parent("route_clue") == "player"
    control_provider.selected = ("k_sl_2c_i_r1",)
    control_engine.turn(DOOR_COMMAND)
    assert _fact(control, "transfer_door_opened")


def test_2b_recovery_does_not_retake_a_case_the_player_already_holds() -> None:
    """When the player already took the case, the recovery does not narrate lifting it a second time."""
    state, engine, provider = _start("2B", ("audit_window_missed", "audit_reaches_stacks", "case_taken"))
    recovery_narration = ""

    for _ in range(14):
        provider.selected = ()
        result = engine.turn(STALL_COMMAND)
        if "audit_recovery_2b" in state.fired_event_ids:
            recovery_narration = join_narration(result.segments)
            break
        if state.current_scene_id != "2B" or state.story_complete:
            break

    text = recovery_narration.casefold()
    assert "let the woman walk" in text
    assert "still has the case under her arm" in text
    assert "chain drops" not in text
    assert "lifts the case" not in text
