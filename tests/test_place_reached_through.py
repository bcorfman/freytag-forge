"""A place may name the place she must pass through to reach it; the loader checks the name."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
ANCHOR = "  side_yard:\n    name: side yard\n"


def _package_with(tmp_path: Path, line: str):
    story = tmp_path / "story"
    shutil.copytree(ROOT, story)
    catalog = story / "source" / "catalog.yaml"
    text = catalog.read_text()
    assert text.count(ANCHOR) == 1
    catalog.write_text(text.replace(ANCHOR, ANCHOR + f"    {line}\n"))
    return load_story_package(story)


def test_a_place_can_name_the_place_it_is_reached_through(tmp_path: Path) -> None:
    from storygame.runtime.world_model import reached_through_map

    package = _package_with(tmp_path, "reached_through: back_hall")

    assert reached_through_map(package) == {"side_yard": "back_hall"}


def test_a_place_that_names_nothing_has_no_entry() -> None:
    from storygame.runtime.world_model import reached_through_map

    assert reached_through_map(load_story_package(ROOT)).get("kitchen") is None


def test_a_reached_through_place_that_does_not_exist_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="reached_through names unknown place"):
        _package_with(tmp_path, "reached_through: no_such_place")
