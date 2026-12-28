"""A repeatable find can be granted again after its storylet fired; a one-time find cannot."""

from __future__ import annotations

from tests.story_words import sw
from tests.test_1a_five_run_fixes import _model, _play, _state


def test_a_repeatable_hold_is_granted_again_on_the_next_try() -> None:
    state = _state(8, "truck_driver_seat", friend_lead_actionable=True, patrol_on_scene=True, patrol_in_house=True)
    assert "does not pull away" in _play(state, "Drive to the park.", _model)

    state.turn_index += 1
    second = _play(state, "Drive to the park.", _model)

    assert "does not pull away" in second
    assert "still in view" not in second


def test_a_one_time_find_is_not_granted_twice() -> None:
    state = _state(8, "truck_driver_seat", friend_warning_known=True, patrol_on_scene=True, patrol_in_house=True)
    assert "Near 3:40" in _play(state, sw("Talk to $neighbor.first."), _model)

    state.turn_index += 1

    assert "Near 3:40" not in _play(state, sw("Talk to $neighbor.first."), _model)
