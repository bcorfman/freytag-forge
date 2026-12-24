"""The line that places a person in another room ends in a whole sentence, never a stub."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_fallback import people_elsewhere_line
from storygame.runtime.world_model import apply_world_effects
from tests.test_1a_five_run_fixes import PACKAGE, _state


@pytest.mark.parametrize("turn", [3, 4, 5])
def test_no_ending_is_a_stub(turn: int) -> None:
    state = _state(turn, "back_hall", patrol_on_scene=True, patrol_in_house=True)
    apply_world_effects(PACKAGE, state.facts)

    line = people_elsewhere_line(state, ("officer",))

    assert "Not from here" not in line
    assert line.endswith(".")


def test_the_replacement_ending_names_the_first_step() -> None:
    state = _state(4, "back_hall", patrol_on_scene=True, patrol_in_house=True)
    apply_world_effects(PACKAGE, state.facts)

    assert "would have to go over there first." in people_elsewhere_line(state, ("officer",))
