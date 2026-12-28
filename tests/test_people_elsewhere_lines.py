"""A person named from another reachable place is placed there, never reported as missing."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_fallback import fallback_line, people_elsewhere_line
from storygame.runtime.world_model import apply_world_effects
from tests.story_words import sw
from tests.test_1a_five_run_fixes import PACKAGE, _state

MISSING_PHRASES = ("finds no", "comes up empty", sw("anywhere $player.first looks"))


@pytest.mark.parametrize("turn", [3, 4, 5])
def test_a_missing_name_that_is_a_person_next_door_is_placed_there(turn: int) -> None:
    state = _state(turn, "back_hall")

    line = fallback_line(state, [], missing_name=sw("$neighbor.first"))

    assert "outside the house" in line
    assert not any(phrase in line for phrase in MISSING_PHRASES)


@pytest.mark.parametrize("turn", [3, 4, 5])
def test_a_missing_name_that_is_nobody_is_still_reported_missing(turn: int) -> None:
    state = _state(turn, "back_hall")

    line = fallback_line(state, [], missing_name="unicorn")

    assert any(phrase in line for phrase in (*MISSING_PHRASES, "no unicorn"))


def test_an_area_name_with_no_preposition_gets_one() -> None:
    state = _state(5, "back_hall", patrol_on_scene=True, patrol_in_house=True)
    apply_world_effects(PACKAGE, state.facts)

    line = people_elsewhere_line(state, ("officer",))

    assert sw("is in $friend.first's kitchen") in line
    assert sw("is $friend.first's kitchen") not in line


def test_an_area_name_that_already_has_a_preposition_gets_no_second_one() -> None:
    state = _state(5, "back_hall")

    line = people_elsewhere_line(state, ("neighbor",))

    assert "is outside the house" in line
    assert "in outside" not in line
