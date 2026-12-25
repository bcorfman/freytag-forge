"""A character or group may stop a walk through the place where they stand, always or while a story fact is true."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.runtime.facts import Fact, FactStore
from storygame.runtime.world_model import passage_blockers
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
ALWAYS = "    blocks_passage: true\n"
WHEN = "    blocks_passage_when: patrol_in_house\n"


def _facts(*true_facts: str) -> FactStore:
    store = FactStore()
    for fact_id in true_facts:
        store.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return store


def _package_replacing(tmp_path: Path, old: str, new: str):
    story = tmp_path / "story"
    shutil.copytree(ROOT, story)
    catalog = story / "source" / "catalog.yaml"
    text = catalog.read_text()
    assert text.count(old) == 1
    catalog.write_text(text.replace(old, new))
    return load_story_package(story)


def test_the_guards_always_block_and_the_officer_blocks_only_while_the_patrol_is_in_the_house() -> None:
    package = load_story_package(ROOT)

    assert passage_blockers(package, _facts()) == frozenset({"corridor_guards"})
    assert passage_blockers(package, _facts("patrol_in_house")) == frozenset({"officer", "corridor_guards"})


def test_nobody_blocks_passage_unless_marked(tmp_path: Path) -> None:
    package = _package_replacing(tmp_path, ALWAYS, "")

    assert passage_blockers(package, _facts("patrol_in_house")) == frozenset({"officer"})


def test_a_blocks_passage_mark_must_be_a_real_boolean(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="blocks_passage"):
        _package_replacing(tmp_path, ALWAYS, "    blocks_passage: sometimes\n")


def test_a_blocking_fact_that_does_not_exist_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(Exception, match="blocks_passage_when names unknown fact"):
        _package_replacing(tmp_path, WHEN, "    blocks_passage_when: no_such_fact\n")
