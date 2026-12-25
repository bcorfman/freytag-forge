"""A place may name the place she must pass through to reach it; the loader checks the name."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.runtime.world_model import reached_through_map
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
MARK = "    reached_through: back_hall\n"


def _package_replacing(tmp_path: Path, new: str):
    story = tmp_path / "story"
    shutil.copytree(ROOT, story)
    catalog = story / "source" / "catalog.yaml"
    text = catalog.read_text()
    assert text.count(MARK) == 1
    catalog.write_text(text.replace(MARK, new))
    return load_story_package(story)


def test_the_side_yard_is_reached_through_the_back_hall() -> None:
    assert reached_through_map(load_story_package(ROOT)) == {"side_yard": "back_hall"}


def test_a_place_that_names_nothing_has_no_entry(tmp_path: Path) -> None:
    assert reached_through_map(_package_replacing(tmp_path, "")) == {}


def test_a_reached_through_place_that_does_not_exist_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="reached_through names unknown place"):
        _package_replacing(tmp_path, "    reached_through: no_such_place\n")
