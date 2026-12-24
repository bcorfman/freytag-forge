"""The 1A departure hold answers every drive attempt until the patrol's return, then gets out of the exit's way."""

from __future__ import annotations

from storygame.runtime.draft_turn import run_draft_line
from tests.test_1a_five_run_fixes import _model, _state

HOLD = "does not pull away yet"


def _truck_state():
    return _state(
        8,
        "truck_driver_seat",
        friend_lead_actionable=True,
        patrol_on_scene=True,
        patrol_in_house=True,
        friend_warning_known=True,
        key_evidence_recovered=True,
    )


def _attempt(state, command: str):
    before = state.turn_index
    result = run_draft_line(state, command, _model, earlier=[])
    return result.published, state.turn_index - before


def test_every_drive_attempt_inside_the_window_gets_the_hold_and_advances_the_clock() -> None:
    state = _truck_state()
    for _ in range(3):
        text, advanced = _attempt(state, "Drive to the park.")
        assert HOLD in text
        assert advanced == 1
        text, advanced = _attempt(state, "Watch the street.")
        assert advanced == 1
        if state.turn_index >= 12:
            break

    assert state.current_scene_id == "1A"


def test_the_exit_turn_prints_the_exit_without_the_hold() -> None:
    state = _truck_state()
    for command in ("Drive to the park.", "Watch the street.", "Drive to the park.", "Watch the street."):
        _attempt(state, command)
    assert state.turn_index == 12
    assert state.current_scene_id == "1A"

    text, _ = _attempt(state, "Drive to the park.")

    assert state.current_scene_id == "1B"
    assert "heads for the park" in text
    assert HOLD not in text
