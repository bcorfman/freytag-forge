"""A character or group may be marked as one who stops a walk through the place where they stand."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
OFFICER = "  officer:\n    name: Officer Delgado\n"
GUARDS = "  corridor_guards:\n    name: guards\n"


def _package_with(tmp_path: Path, *marks: tuple[str, str]):
    story = tmp_path / "story"
    shutil.copytree(ROOT, story)
    catalog = story / "source" / "catalog.yaml"
    text = catalog.read_text()
    for anchor, line in marks:
        assert text.count(anchor) == 1
        text = text.replace(anchor, anchor + f"    {line}\n")
    catalog.write_text(text)
    return load_story_package(story)


def test_marked_people_and_groups_are_the_passage_blockers(tmp_path: Path) -> None:
    from storygame.runtime.world_model import passage_blockers

    package = _package_with(tmp_path, (OFFICER, "blocks_passage: true"), (GUARDS, "blocks_passage: true"))

    assert passage_blockers(package) == frozenset({"officer", "corridor_guards"})


def test_nobody_blocks_passage_unless_marked() -> None:
    from storygame.runtime.world_model import passage_blockers

    assert passage_blockers(load_story_package(ROOT)) == frozenset()


def test_a_blocks_passage_mark_must_be_a_real_boolean(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="blocks_passage"):
        _package_with(tmp_path, (OFFICER, "blocks_passage: sometimes"))
