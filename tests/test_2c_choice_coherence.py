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
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start(scene_id: str, facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    snapshot = load_entry_snapshot(STORY, scene_id)
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


@pytest.mark.parametrize(
    ("knowledge_id", "fact_id", "command"),
    [
        ("k_sl_2c_d_r3", "case_kept", "Refuse to hand over the data case."),
        ("k_sl_2c_d_r4", "case_handed_over", sw("Hand the data case to $executive.first.")),
        ("k_sl_2c_d_r5", "case_swapped", sw("Have $theorist.first give $executive.first the empty twin.")),
    ],
)
def test_each_case_choice_is_credited_on_the_first_turn_without_the_offer_scene(
    knowledge_id: str, fact_id: str, command: str
) -> None:
    """Each case choice is credited immediately even when the offer scene was skipped."""
    state, engine, provider = _start("2C")
    assert not _fact(state, "executive_offer_heard")
    provider.selected = (knowledge_id,)
    try:
        engine.turn(command)
    except ProposalValidationError:
        raise AssertionError("the case choice was rejected before its fact could be credited") from None
    assert _fact(state, fact_id)


def test_a_credited_swap_moves_the_twin_to_executive_and_keeps_the_case() -> None:
    """A credited swap gives $executive.first the empty twin while the player keeps the real case."""
    state, engine, provider = _start("2C")
    provider.selected = ("k_sl_2c_d_r5",)
    try:
        engine.turn(sw("Have $theorist.first give $executive.first the empty twin."))
    except ProposalValidationError:
        raise AssertionError("the swap was rejected before its world placement could be checked") from None
    world = world_for(PACKAGE, state.facts)
    assert world.parent("decoy_case") == "executive"
    assert world.parent("evidence_case") == "player"


def test_the_decision_beat_is_quiet_once_a_choice_was_made() -> None:
    """The decision beat appears on an undecided path but not after a case choice is recorded."""
    decided, decided_engine, decided_provider = _start("2C", ("case_kept",))
    decided_narration: list[str] = []
    for _ in range(3):
        decided_provider.selected = ()
        decided_narration.append(join_narration(decided_engine.turn(STALL_COMMAND).segments))
    assert "holds the data case against her chest" not in " ".join(decided_narration).casefold()

    control, control_engine, control_provider = _start("2C")
    control_narration: list[str] = []
    for _ in range(3):
        control_provider.selected = ()
        control_narration.append(join_narration(control_engine.turn(STALL_COMMAND).segments))
    assert "holds the data case against her chest" in " ".join(control_narration).casefold()
    assert not _fact(control, "case_kept")


def test_the_offer_scene_closes_once_a_case_choice_was_made() -> None:
    """The offer scene cannot be credited after a case choice, but it can be credited on a fresh path."""
    state, engine, provider = _start("2C", ("case_handed_over",))
    provider.selected = ("k_sl_2c_c_r1",)
    try:
        with pytest.raises(ProposalValidationError, match="not eligible"):
            engine.turn(sw("Demand that $executive.first release $friend.first."))
    except pytest.fail.Exception:
        raise AssertionError("the offer storylet remained eligible after a case choice") from None

    control, control_engine, control_provider = _start("2C")
    control_provider.selected = ("k_sl_2c_c_r1",)
    control_engine.turn(sw("Demand that $executive.first release $friend.first."))
    assert _fact(control, "executive_offer_heard")


def test_the_camera_storylet_works_on_a_decided_path() -> None:
    """The camera storylet remains available after a case choice without the offer fact."""
    state, engine, provider = _start("2C", ("case_kept",))
    assert not _fact(state, "executive_offer_heard")
    provider.selected = ("k_sl_2c_f_r1",)
    try:
        engine.turn("Look up at the corridor camera.")
    except ProposalValidationError:
        raise AssertionError("the camera storylet was rejected on a decided path") from None
    assert _fact(state, "corridor_watch_lifted")


def test_the_theorist_pressure_line_does_not_mention_the_twin() -> None:
    """The theorist pressure moment does not mention the empty twin."""
    scene = next(item.metadata for item in PACKAGE.scenes if item.metadata.scene_id == "2C")
    assert all("twin" not in line.casefold() for line in scene.pressure_moments["theorist"])


def test_the_cart_captives_stay_silent_once_the_carts_have_rolled() -> None:
    """The captives cannot be questioned after the carts are gone, but can before."""
    state, engine, provider = _start("2C", ("case_kept", "case_decided", "carts_gone"))
    provider.selected = ("k_sl_2c_g_r1",)
    with pytest.raises(ProposalValidationError, match="not eligible"):
        engine.turn("Ask the captives in the carts what they were told.")

    control, control_engine, control_provider = _start("2C")
    control_provider.selected = ("k_sl_2c_g_r1",)
    control_engine.turn("Ask the captives in the carts what they were told.")
    assert _fact(control, "held_carts_known")


def test_a_decided_path_never_records_a_missed_purge_window() -> None:
    """After a choice the alarm still sounds, but the purge window is not marked missed."""
    state, engine, provider = _start("2C")
    provider.selected = ("k_sl_2c_d_r4",)
    engine.turn(sw("Hand the data case to $executive.first."))
    provider.selected = ()
    narration: list[str] = []
    for _ in range(5):
        if state.current_scene_id != "2C":
            break
        narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
    assert not _fact(state, "purge_window_missed")
    assert "purge alarm starts up" in " ".join(narration).casefold()


def test_a_decided_passive_player_leaves_2c_before_the_handoff_turn() -> None:
    """A player who chose early and then waits is shown the notched door and leaves near turn 8."""
    state, engine, provider = _start("2C")
    provider.selected = ("k_sl_2c_d_r3",)
    engine.turn("Refuse to hand over the data case.")
    provider.selected = ()
    narration: list[str] = []
    for _ in range(14):
        if state.current_scene_id != "2C":
            break
        narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
    text = " ".join(narration).casefold()
    assert "three square notches" in text
    assert state.current_scene_id == "3A"
    assert len(narration) < 12
