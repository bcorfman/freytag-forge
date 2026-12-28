"""$executive.first\'s guards are a real group in 3C, so naming them never gets "fi\
nds no guards here".\n\nReplay 16 (3C turn 3): "Confront $executive.first and he\
r guards." was answered "$player.first finds no guards here." although the\nscen\
e text itself says $executive.first arrives with two guards.\n\
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IDLE = reply("Nothing happens.", attempt={"about": [], "relocates": []})


def _with_executive_at_the_case(turn: int):
    state, engine = scene_engine(PACKAGE, "3C", true_facts=("truth_no_longer_containable",), turn_index=turn)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 6)
    world = world_for(state.package, state.facts)
    for _ in range(4):
        if world.parent("executive") == "broadcast_chamber":
            break
        run_draft_line(state, "Wait.", model, earlier=[], line_index=1)
        world = world_for(state.package, state.facts)
    assert world.parent("executive") == "broadcast_chamber"
    return state


@pytest.mark.parametrize("name", ["guards", "guard", "her guards"])
def test_the_guards_resolve_once_executive_reaches_the_case(name: str) -> None:
    state = _with_executive_at_the_case(2)
    binding = bind_name(state, name)
    assert binding.status == "bound"
    assert binding.entity_id == "corridor_guards"


def test_the_guards_stand_with_executive() -> None:
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=(), turn_index=0)
    world = world_for(state.package, state.facts)
    assert world.parent("corridor_guards") == world.parent("executive")
    state = _with_executive_at_the_case(2)
    world = world_for(state.package, state.facts)
    assert world.parent("corridor_guards") == world.parent("executive") == "broadcast_chamber"


@pytest.mark.parametrize("scene", ["2C"])
def test_the_same_group_serves_2c_too(scene: str) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=(), turn_index=3)
    binding = bind_name(state, "guards")
    assert binding.entity_id == "corridor_guards"


@pytest.mark.parametrize(
    ("scene", "name", "turn"),
    [
        ("1C", "guards", 2),
        ("1C", "guard", 2),
        ("3A", "guards", 3),
        ("3A", "armored team", 3),
        ("3A", "armored guards", 3),
    ],
)
def test_the_people_the_scene_text_narrates_are_things_the_player_can_name(scene: str, name: str, turn: int) -> None:
    state, _engine = scene_engine(PACKAGE, scene, true_facts=(), turn_index=turn)
    assert bind_name(state, name).status in {"bound", "ambiguous"}
