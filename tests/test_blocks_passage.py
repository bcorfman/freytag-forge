"""A character or group may be marked as one who stops a walk through the place where they stand."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.runtime.world_model import passage_blockers
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
MARK = "    blocks_passage: true\n"


def _package_replacing(tmp_path: Path, new: str, count: int):
    story = tmp_path / "story"
    shutil.copytree(ROOT, story)
    catalog = story / "source" / "catalog.yaml"
    text = catalog.read_text()
    assert text.count(MARK) == 2
    catalog.write_text(text.replace(MARK, new, count))
    return load_story_package(story)


def test_the_officer_and_the_guards_are_the_passage_blockers() -> None:
    assert passage_blockers(load_story_package(ROOT)) == frozenset({"officer", "corridor_guards"})


def test_nobody_blocks_passage_unless_marked(tmp_path: Path) -> None:
    assert passage_blockers(_package_replacing(tmp_path, "", 2)) == frozenset()


def test_a_blocks_passage_mark_must_be_a_real_boolean(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="blocks_passage"):
        _package_replacing(tmp_path, "    blocks_passage: sometimes\n", 1)
