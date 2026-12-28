"""On the turn the story leaves 1A, a refused made-up place is not printed in front of the way out."""

from __future__ import annotations

import json

import pytest

from storygame.runtime.draft_turn import run_draft_line
from tests.story_words import sw
from tests.test_1a_five_run_fixes import REVIEW, _state

READY = {
    "friend_lead_actionable": True,
    "patrol_return_pressure": True,
    "patrol_departed": True,
    "key_evidence_recovered": True,
    "card_read_1a": True,
}
REFUSAL_PHRASES = ("finds no park", "no park anywhere", "looks for the park")


def _model_inventing_a_park(request):
    if request.kind == "review":
        return REVIEW
    return json.dumps(
        {
            "prose": sw("$player.first drives toward the park."),
            "attempt": {"about": [], "relocates": ["park"]},
            "clarify": [],
            "additions": [
                {
                    "ref": "new1",
                    "name": "park",
                    "kind": "thing",
                    "parent": "truck_driver_seat",
                    "description": "A park.",
                    "role": "scenery",
                }
            ],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )


def _play(turn: int):
    state = _state(turn, "truck_driver_seat", **READY)
    result = run_draft_line(state, "Drive to the park.", _model_inventing_a_park, earlier=[])
    return state, result


@pytest.mark.parametrize("turn", [12, 13])
def test_the_exit_turn_has_no_missing_place_line(turn: int) -> None:
    state, result = _play(turn)

    assert state.current_scene_id != "1A"
    assert "heads for the park" in result.published
    assert not any(phrase in result.published for phrase in REFUSAL_PHRASES)


def test_a_turn_that_does_not_leave_the_scene_still_prints_the_missing_place_line() -> None:
    state, result = _play(11)

    assert state.current_scene_id == "1A"
    assert any(phrase in result.published for phrase in REFUSAL_PHRASES)
