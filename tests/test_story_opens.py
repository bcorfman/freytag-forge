from pathlib import Path

import pytest

from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package import StoryPackageError, load_story_package
from storygame.story_package.models import Item
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, patch_source


def _changed_package(tmp_path: Path, address: str, value: object) -> Path:
    root = compiled_story_copy(tmp_path)
    patch_source(root / "source", "catalog.yaml", address, value)
    return root


def test_item_accepts_opens():
    item = Item(id="key", name="key", opens=["door"])

    assert item.opens == ["door"]


def test_loader_rejects_unknown_opens_item(tmp_path: Path):
    root = _changed_package(tmp_path, "items.key_evidence.opens", ["missing_item"])

    with pytest.raises((StoryPackageError, SourceError), match="opens"):
        load_story_package(root)


def test_loader_rejects_opens_target_without_lock_axis(tmp_path: Path):
    root = _changed_package(tmp_path, "items.key_evidence.opens", ["workstation_chair"])

    with pytest.raises((StoryPackageError, SourceError), match="opens"):
        load_story_package(root)


def test_story_opens_reaches_world_from_loaded_package(tmp_path: Path):
    root = _changed_package(tmp_path, "items.key_evidence.opens", ["friend_drawer"])
    patch_source(root / "source", "catalog.yaml", "items.friend_drawer.axes", [{"locked": [], "unlocked": []}])

    package = load_story_package(root)
    world = world_for(package, RuntimeState.bootstrap(package).facts)

    assert world.opens("key_evidence") == ("friend_drawer",)
