"""The water the 3C entry text names must be a declared thing a reply can resolve."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_names import bind_name
from tests.scene_harness import scene_engine
from tests.test_draft_turn import state_for


def _state_3c():
    return scene_engine(state_for().package, "3C")[0]


@pytest.mark.parametrize("name", ["water", "floodwater", "the water"])
def test_a_reply_can_name_the_water_in_3c(name):
    binding = bind_name(_state_3c(), name)

    assert binding.status == "bound"


def test_the_water_is_not_a_thing_in_other_scenes():
    state = state_for()

    assert bind_name(state, "floodwater").status == "unavailable"
