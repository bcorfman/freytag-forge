"""'My' means a thing the player owns; a plain 'the' prefers the thing that is not hers."""

from __future__ import annotations

from pathlib import Path

import pytest

from bench.core import advance_state_to_scene
from storygame.runtime.reference_resolution import resolve_references
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, scene_id)
    return state


@pytest.mark.parametrize("command", ["Turn on the phone.", "Unlock the phone.", "Look at the phone."])
def test_the_phone_is_the_one_in_the_room_not_the_one_in_her_pocket(command: str) -> None:
    result = resolve_references(_state("1A"), command)

    assert result.question is None
    assert ("phone", "friend_phone") in result.resolutions


@pytest.mark.parametrize("command", ["Use my phone.", sw("Call $friend.first on my phone.")])
def test_my_phone_is_the_one_she_owns(command: str) -> None:
    result = resolve_references(_state("1A"), command)

    assert result.question is None
    assert ("phone", "player_phone") in result.resolutions


def test_the_phone_stays_josephines_even_while_player_holds_it() -> None:
    state = _state("1A")
    assert world_for(PACKAGE, state.facts).move("friend_phone", "player").ok

    result = resolve_references(state, "Unlock the phone.")

    assert result.question is None
    assert ("phone", "friend_phone") in result.resolutions


def test_my_truck_with_one_truck_is_unchanged() -> None:
    result = resolve_references(_state("1A"), "Start my truck.")

    assert result.question is None
    assert ("truck", "player_truck") in result.resolutions
