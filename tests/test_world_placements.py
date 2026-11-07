import re
import shutil
from pathlib import Path

import pytest
import yaml
from worldkeeper import BASE_KINDS, WorldSchema

from storygame.runtime.contracts import ResolvedTurnProposal, SceneTransitionProposal
from storygame.runtime.item_facts import package_seed
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import StoryPackageError, load_story_package
from storygame.story_package.models import ItemPlacement, placement_text
from storygame.story_package.world_schema import world_source_schema_data

ROOT = Path(__file__).parents[1]


def placement_package(tmp_path: Path, *, phone_parent: str = "kitchen"):
    root = tmp_path / "story"
    shutil.copytree(ROOT / "data/stories/continuity-initiative", root)
    world_path = root / "world.yaml"
    world = yaml.safe_load(world_path.read_text())
    kind_overrides = [
        {"id": "desk", "is": ["furniture", "supporter"]},
        {"id": "seat", "is": ["supporter"], "enterable": True},
    ]
    kinds_by_id = {kind["id"]: kind for kind in world["kinds"]}
    kinds_by_id.update({kind["id"]: kind for kind in kind_overrides})
    world["kinds"] = list(kinds_by_id.values())
    location_ids = {location["id"] for location in world["locations"]}
    world["locations"].extend(
        location
        for location in [
            {"id": "kitchen", "name": "kitchen", "parent": "castillo_home"},
            {"id": "outside_house", "name": "outside the house"},
        ]
        if location["id"] not in location_ids
    )
    item_ids = {item["id"] for item in world["items"]}
    world["items"].extend(
        item
        for item in [
            {"id": "claire_truck", "name": "Claire's truck", "kind": "vehicle", "owner": "claire"},
            {"id": "josephine_workstation", "name": "Josephine's workstation", "kind": "desk"},
        ]
        if item["id"] not in item_ids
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
    replacement = f"""item_placements:
  memory_card: {{parent: josephine_drawer, under: true}}
  josephine_phone: {{parent: {phone_parent}}}
  claire_truck: {{parent: outside_house}}
  josephine_workstation: {{parent: kitchen}}
  josephine_drawer: {{parent: josephine_workstation, part_of: true}}
  workstation_chair: {{parent: kitchen}}
"""
    plot = re.sub(r"item_placements:\n.*?entry_text:", replacement + "entry_text:", plot, count=1, flags=re.DOTALL)
    scene_1b = (  # noqa: F841
        "item_ids: [memory_card, transit_card, number_sequence, josephine_photograph, "
        "park_bench, service_gate, storm_drain, claire_truck]\n"
        "item_placements:\n"
        "  park_bench: {parent: los_angeles_park}\n"
        "  service_gate: {parent: los_angeles_park}\n"
        "  storm_drain: {parent: los_angeles_park}\n"
        "  transit_card: {parent: park_bench, under: true}\n"
        "  number_sequence: {parent: park_bench, under: true}\n"
        "  josephine_photograph: {parent: park_bench, under: true}\n"
        "  claire_truck: {parent: los_angeles_park}\n"
    )
    assert "## Scene 1B" in plot
    scene_1b_replacement = (
        "item_ids: [memory_card, transit_card, number_sequence, josephine_photograph, "
        "park_bench, claire_truck, josephine_phone]\n"
        "item_placements:\n"
        "  park_bench: {parent: los_angeles_park}\n"
        "  josephine_phone: {parent: los_angeles_park, text: beside the park bench}\n",
    )
    scene_1b_start = plot.index("## Scene 1B")
    scene_1b_text = plot[scene_1b_start:]
    scene_1b_text = re.sub(
        r"item_ids: .*?entry_text:", scene_1b_replacement[0] + "entry_text:", scene_1b_text, count=1, flags=re.DOTALL
    )
    plot = plot[:scene_1b_start] + scene_1b_text
    plot_path.write_text(plot)
    return load_story_package(root)


def test_bootstrap_applies_structural_scene_placements(tmp_path):
    package = placement_package(tmp_path)
    state = RuntimeState.bootstrap(package)
    world = world_for(package, state.facts)

    assert world.parent("josephine_phone") == "kitchen"
    assert world.place_label("josephine_phone") == "Josephine's kitchen"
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


def test_scene_replacement_clears_stale_character_placement_text():
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    state = RuntimeState.bootstrap(package)

    apply_scene_placements(package, state.facts, "1C")
    world = world_for(package, state.facts)
    assert world.place_text("captives") == "moving through the processing line below"

    scene_2c = next(scene for scene in package.scenes if scene.metadata.scene_id == "2C").metadata
    if "captives" in scene_2c.character_placements:
        apply_scene_placements(package, state.facts, "2C")
    apply_scene_placements(package, state.facts, "3A")

    assert world.parent("captives") == "detention_level"
    assert world.place_text("captives") != "moving through the processing line below"
    assert world.place_label("captives") == "detention level"

    apply_scene_placements(package, state.facts, "1C")
    assert world.parent("captives") == "processing_line"
    assert world.place_text("captives") == "moving through the processing line below"
    assert world.place_label("captives") == "moving through the processing line below"
    apply_scene_placements(package, state.facts, "1C")
    assert world.place_text("captives") == "moving through the processing line below"


def test_item_placement_forms_and_text():
    assert placement_text("on the floor") == "on the floor"
    assert placement_text(ItemPlacement(placement="on the floor")) == "on the floor"
    assert placement_text(ItemPlacement(parent="kitchen")) is None
    with pytest.raises(ValueError):
        ItemPlacement.model_validate({})
    with pytest.raises(ValueError):
        ItemPlacement.model_validate({"placement": "on the floor", "under": True})


def test_bench_seed_uses_npc_parent_name(tmp_path):
    package = placement_package(tmp_path, phone_parent="claire")
    state = RuntimeState.bootstrap(package)

    things, _ = package_seed(package, state, "1A")

    assert things["Josephine's phone"]["place"] == "Claire"


def test_world_kinds_are_typed_and_schema_defaults_fixed_flags(tmp_path):
    package = placement_package(tmp_path)
    assert package.world.kinds[0].is_ == ("furniture", "supporter")
    schema = WorldSchema.from_data(world_source_schema_data(package.world))

    assert schema.kind_is("desk", "furniture")
    assert not schema.kind_is("vehicle", "furniture")
    assert schema.is_fixed("josephine_workstation")
    assert schema.is_fixed("josephine_drawer")
    assert not schema.is_fixed("claire_truck")


def test_cyclic_story_kinds_are_story_package_errors(tmp_path):
    root = tmp_path / "story"
    shutil.copytree(ROOT / "data/stories/continuity-initiative", root)
    world_path = root / "world.yaml"
    world = yaml.safe_load(world_path.read_text())
    world["kinds"] = [{"id": "a", "is": ["b"]}, {"id": "b", "is": ["a"]}]
    for item in world["items"]:
        if item.get("kind") not in BASE_KINDS:
            item.update(kind="thing", enter_pole=None, unavailable=None, seat_for=None, axes=[])
    world_path.write_text(yaml.safe_dump(world, sort_keys=False))
    with pytest.raises(StoryPackageError, match="cycle among kinds"):
        load_story_package(root)
