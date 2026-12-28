"""The treatment-wing door that 3A narration mentions is a real thing the player can address.

Replay 14 (3A): the narration put $friend.first's runner "at the treatment-wing door" for five turns, then "Knock on the
treatment-wing door." was answered "$player.first looks for the treatment-wing door and comes up empty."
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_names import bind_name
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
NAMES = ["treatment-wing door", "treatment wing door", "door to the treatment wing", "the treatment-wing door"]


@pytest.mark.parametrize("turn", [0, 3, 9, 11])
@pytest.mark.parametrize("name", NAMES)
def test_the_door_resolves_in_3a(name: str, turn: int) -> None:
    state, _engine = scene_engine(PACKAGE, "3A", true_facts=("friend_reached",), turn_index=turn)
    binding = bind_name(state, name)
    assert binding.status == "bound"
    assert binding.entity_id == "treatment_wing_door"


def test_the_door_is_fixed_and_in_the_detention_level() -> None:
    state, _engine = scene_engine(PACKAGE, "3A", true_facts=(), turn_index=0)
    world = world_for(state.package, state.facts)
    item = next(item for item in PACKAGE.world.items if item.id == "treatment_wing_door")
    assert item.fixed
    assert world.parent("treatment_wing_door") == "detention_level"


@pytest.mark.parametrize("scene", ["1A", "2B", "3B", "3C"])
def test_the_door_name_stays_out_of_other_scenes(scene: str) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=(), turn_index=3)
    assert bind_name(state, "treatment-wing door").status != "bound"
