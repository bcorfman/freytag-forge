from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source.c_scene import _metadata
from storygame.story_source.reader import read_source_tree

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def test_token_and_effect_mentions_count_for_the_scene():
    assert "copied_secret_system_files" in _scene("2B").metadata.mentioned_item_ids
    assert "author_record" in _scene("3C").metadata.mentioned_item_ids
    assert "park_bench" in _scene("1A").metadata.mentioned_item_ids


def test_mapping_keys_are_scanned_for_item_mentions():
    tree, diagnostics = read_source_tree(Path("data/stories/continuity-initiative/source"))
    assert diagnostics == []
    source_scene = tree.files["scenes/1A.yaml"]
    item_ids = {item.id for item in PACKAGE.world.items}
    entity_kinds = {entity.id: "item" for entity in PACKAGE.world.items}
    entity_kinds.update({entity.id: "character" for entity in PACKAGE.world.npcs})
    entity_kinds.update({entity.id: "place" for entity in PACKAGE.world.locations})

    metadata = _metadata(source_scene, entity_kinds, raw_scene={"park_bench": {}})

    assert set(metadata.mentioned_item_ids) == {"park_bench"} & item_ids


def test_raw_scene_mapping_is_retained_before_variable_expansion():
    tree, diagnostics = read_source_tree(Path("data/stories/continuity-initiative/source"))
    assert diagnostics == []
    raw = tree.raw_files["scenes/2B.yaml"]
    resolved = tree.files["scenes/2B.yaml"]

    raw_beat = next(beat for beat in raw["outline"] if beat["id"] == "2B.2")
    resolved_beat = next(beat for beat in resolved["outline"] if beat["id"] == "2B.2")
    assert "$author_record.noun" in raw_beat["prose"]
    assert "$author_record.noun" not in resolved_beat["prose"]
    assert "raw_files" not in repr(tree)


def test_mentions_are_sorted_unique_and_only_catalog_items():
    item_ids = {item.id for item in PACKAGE.world.items}
    for scene in PACKAGE.scenes:
        mentions = scene.metadata.mentioned_item_ids
        assert mentions == tuple(sorted(set(mentions)))
        assert set(mentions) <= item_ids


def test_a_scene_does_not_list_items_it_never_names():
    assert "transfer_van" not in _scene("1A").metadata.mentioned_item_ids
    assert "kitchen_calendar" not in _scene("3C").metadata.mentioned_item_ids


def test_every_scene_lists_at_least_its_own_item_ids():
    for scene in PACKAGE.scenes:
        assert set(scene.metadata.item_ids) <= set(scene.metadata.mentioned_item_ids)
