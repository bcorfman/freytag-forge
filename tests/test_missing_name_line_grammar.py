"""The line for a thing that is not here reads correctly for singular and plural names."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_fallback import fallback_line
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _state


@pytest.mark.parametrize("turn", [3, 4, 5])
@pytest.mark.parametrize("name", ["umbrella", "reading glasses", "manuscript pages"])
def test_no_missing_name_line_needs_verb_agreement(turn: int, name: str) -> None:
    line = fallback_line(_state(turn, "side_yard"), (), missing_name=name, command=f"Pick up the {name}.")

    assert name in line
    assert "There is no" not in line


def test_the_middle_form_names_the_search() -> None:
    line = fallback_line(_state(4, "side_yard"), (), missing_name="reading glasses", command="Pick up the glasses.")

    assert line.startswith(sw("$player.first searches, but finds no reading glasses."))


@pytest.mark.parametrize("turn", [3, 4, 5])
@pytest.mark.parametrize("name", [sw("$executive.first"), sw("$antagonist.first")])
def test_a_person_who_has_not_appeared_is_not_searched_for(turn: int, name: str) -> None:
    line = fallback_line(
        _state(turn, "side_yard"), (), missing_name=name, command=sw(f"Ask {name} about $friend.first.")
    )

    assert line == f"{name} is not here."
