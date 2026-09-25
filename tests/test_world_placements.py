import re
import shutil
from pathlib import Path

import pytest
import yaml

from storygame.runtime.contracts import ResolvedTurnProposal, SceneTransitionProposal
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import ItemPlacement, placement_text

ROOT = Path(__file__).parents[1]


def placement_package(tmp_path: Path):
    root = tmp_path / "story"
    shutil.copytree(ROOT / "data/stories/continuity-initiative", root)
    world_path = root / "world.yaml"
    world = yaml.safe_load(world_path.read_text())
    world["kinds"] = [{"id": "desk", "is": ["furniture", "supporter"]}]
    world["locations"].extend(
        [
            {"id": "kitchen", "name": "kitchen", "parent": "castillo_home"},
            {"id": "outside_house", "name": "outside the house"},
        ]
    )
    world["items"].extend(
        [
            {"id": "claire_truck", "name": "Claire's truck", "kind": "vehicle", "owner": "claire"},
            {"id": "josephine_workstation", "name": "Josephine's workstation", "kind": "desk"},
        ]
    )
    for item in world["items"]:
        if item["id"] == "josephine_drawer":
            item.update(kind="container", openable=True, contents=["pens"])
        if item["id"] == "memory_card":
            item["hidden"] = True
    world_path.write_text(yaml.safe_dump(world, sort_keys=False))
    plot_path = root / "plot.md"
    plot = plot_path.read_text()
    plot = plot.replace(
        "item_ids: [memory_card, josephine_phone, claire_laptop, josephine_drawer, workstation_chair]",
        "item_ids: [memory_card, josephine_phone, claire_laptop, josephine_drawer, workstation_chair, "
        "claire_truck, josephine_workstation]",
        1,
    )
    replacement = """item_placements:
  memory_card: {parent: josephine_drawer, under: true}
  josephine_phone: {parent: kitchen, text: on the kitchen floor}
  claire_truck: {parent: outside_house}
  josephine_workstation: {parent: kitchen}
  josephine_drawer: {parent: josephine_workstation, part_of: true}
  workstation_chair: {parent: kitchen}
"""
    plot = re.sub(r"item_placements:\n(?:  .*\n)+setting_facts:", replacement + "setting_facts:", plot, count=1)
    plot = plot.replace(
        "item_ids: [memory_card, transit_card]\n",
        "item_ids: [memory_card, transit_card, josephine_phone]\n"
        "item_placements:\n"
        "  josephine_phone: {parent: los_angeles_park, text: beside the park bench}\n",
        1,
    )
    plot_path.write_text(plot)
    return load_story_package(root)


def test_bootstrap_applies_structural_scene_placements(tmp_path):
    package = placement_package(tmp_path)
    state = RuntimeState.bootstrap(package)
    world = world_for(package, state.facts)

    assert world.parent("josephine_phone") == "kitchen"
    assert world.place_label("josephine_phone") == "on the kitchen floor"
    assert world.parent("memory_card") == "josephine_drawer"
    assert world.relation("memory_card") == "under"
    assert world.parent("josephine_drawer") == "josephine_workstation"
    assert world.relation("josephine_drawer") == "part_of"
    assert world.owner("claire_truck") == "claire"
    assert not world.move("josephine_workstation", "castillo_home").ok


def test_scene_change_applies_new_scene_placements(tmp_path):
    package = placement_package(tmp_path)
    state = RuntimeState.bootstrap(package)

    state.apply_proposal(
        ResolvedTurnProposal(
            segments=({"kind": "narration", "text": "Claire heads for the park."},),
            transition=SceneTransitionProposal(transition_id="t_1a_1b"),
        )
    )

    world = world_for(package, state.facts)
    assert state.current_scene_id == "1B"
    assert world.parent("josephine_phone") == "los_angeles_park"
    assert world.place_label("josephine_phone") == "beside the park bench"


def test_item_placement_forms_and_text():
    assert placement_text("on the floor") == "on the floor"
    assert placement_text(ItemPlacement(placement="on the floor")) == "on the floor"
    assert placement_text(ItemPlacement(parent="kitchen")) is None
    with pytest.raises(ValueError):
        ItemPlacement.model_validate({})
    with pytest.raises(ValueError):
        ItemPlacement.model_validate({"placement": "on the floor", "under": True})
