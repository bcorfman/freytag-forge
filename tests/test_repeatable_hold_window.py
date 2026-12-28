"""The 1A departure hold answers every drive attempt until the patrol's return, then gets out of the exit's way."""

from __future__ import annotations

import re

from storygame.runtime.draft_turn import run_draft_line
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _model, _state

HOLD = "does not pull away yet"
HOLD_SENTENCES = re.compile(
    sw(
        r"$player.first (?:does not pull away yet|keeps her hands on the wheel and does not pull away)\."
        r".*?(?:what the \w+ does|what happens on the street|She waits)\."
    )
)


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


def test_repeated_drive_attempts_do_not_reprint_the_same_hold() -> None:
    state = _truck_state()
    holds = []
    for _ in range(8):
        text, _advanced = _attempt(state, "Drive to the park.")
        match = HOLD_SENTENCES.search(text)
        if match:
            holds.append(match.group(0))
        if state.current_scene_id != "1A":
            break

    assert len(holds) >= 4
    assert len(set(holds[:3])) == 3
    assert len(set(holds)) >= 3
