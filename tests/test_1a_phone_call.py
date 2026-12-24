"""Calling Josephine from Claire's own phone rings Josephine's phone, which she left behind."""

from __future__ import annotations

import pytest

from storygame.runtime.world_model import world_for
from tests.test_1a_five_run_fixes import PACKAGE, _play, _state

CALLS = ["Call Josephine on my phone.", "Call Josephine.", "Call Josie on my phone.", "Dial Josephine."]


@pytest.mark.parametrize("command", CALLS)
def test_calling_josephine_rings_her_phone(command: str) -> None:
    state = _state(1, "kitchen")

    text = _play(state, command)

    assert "phone starts to buzz" in text
    assert "doesn't have her phone" not in text
    assert "Do you mean" not in text


def test_the_officer_turns_toward_the_sound_when_he_is_in_the_house() -> None:
    state = _state(8, "kitchen", patrol_on_scene=True, patrol_in_house=True)

    text = _play(state, "Call Josephine on my phone.")

    assert "The officer turns toward the sound" in text


def test_the_call_can_be_made_again() -> None:
    state = _state(1, "kitchen")

    first = _play(state, "Call Josephine on my phone.")
    second = _play(state, "Call Josephine on my phone.")

    assert "phone starts to buzz" in first
    assert "phone starts to buzz" in second


def test_the_call_works_from_the_truck_with_the_phone_in_her_hand() -> None:
    state = _state(3, "kitchen")
    _play(state, "Read the text on Josephine's phone.")
    assert world_for(PACKAGE, state.facts).move("player", "truck_driver_seat").ok

    assert "phone starts to buzz" in _play(state, "Call Josephine on my phone.")
