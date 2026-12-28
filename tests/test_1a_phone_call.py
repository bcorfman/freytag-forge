"""Calling $friend.first from $player.first's own phone rings $friend.first's phone, which she left behind."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_1a_five_run_fixes import PACKAGE, _model, _play, _state

CALLS = [
    sw("Call $friend.first on my phone."),
    sw("Call $friend.first."),
    sw("Call $friend.nickname on my phone."),
    sw("Dial $friend.first."),
]


@pytest.mark.parametrize("command", CALLS)
def test_calling_friend_rings_her_phone(command: str) -> None:
    state = _state(1, "kitchen")

    text = _play(state, command)

    assert "phone starts to buzz" in text
    assert "doesn't have her phone" not in text
    assert "Do you mean" not in text


def test_the_officer_turns_toward_the_sound_when_he_is_in_the_house() -> None:
    state = _state(8, "kitchen", patrol_on_scene=True, patrol_in_house=True)

    text = _play(state, sw("Call $friend.first on my phone."))

    assert "The officer turns toward the sound" in text


def test_the_call_can_be_made_again() -> None:
    state = _state(1, "kitchen")

    first = _play(state, sw("Call $friend.first on my phone."))
    second = _play(state, sw("Call $friend.first on my phone."))

    assert "phone starts to buzz" in first
    assert "phone starts to buzz" in second


def test_the_call_works_from_the_truck_with_the_phone_in_her_hand() -> None:
    state = _state(3, "kitchen")
    _play(state, sw("Read the text on $friend.first's phone."))
    assert world_for(PACKAGE, state.facts).move("player", "truck_driver_seat").ok

    assert "phone starts to buzz" in _play(state, sw("Call $friend.first on my phone."))


def _offered(state, command: str) -> set[str]:
    result = run_draft_line(state, command, _model, earlier=[])
    return {claim for record in result.records for claim in (record.offered or {}).values()}


def test_calling_first_does_not_lock_out_the_text_or_the_call_log() -> None:
    state = _state(1, "kitchen")
    assert "phone starts to buzz" in _play(state, sw("Call $friend.first on my phone."))

    offered = _offered(state, sw("Read the text on $friend.first's phone."))
    assert "k_sl_1a_j_r1" in offered

    state.facts.assert_fact(Fact(predicate="friend_text_read", subject="story", value="true"))
    assert "k_sl_1a_j_r3" in _offered(state, sw("Check the call log on $friend.first's phone."))


def test_reading_first_then_calling_still_rings_the_phone() -> None:
    state = _state(1, "kitchen")
    _offered(state, sw("Read the text on $friend.first's phone."))

    assert "phone starts to buzz" in _play(state, sw("Call $friend.first on my phone."))
