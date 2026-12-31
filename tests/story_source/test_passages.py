"""Tests for catalog-declared moment passages."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.story_source.helpers import copy_fixture, patch_source, require_story_source


def test_declared_passage_reaches_world_with_cast_names(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root,
        "catalog.yaml",
        "passages",
        [{"id": "arrival_moment", "scene_id": "1A", "notes": ["$friend.first waits by the door."]}],
    )

    package = story_source.compile_source_tree(root)

    assert package.world.passages[0].notes == ("Laura waits by the door.",)


def test_passage_misspelled_key_is_refused(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(root, "catalog.yaml", "passages", [{"id": "arrival_moment", "scene_id": "1A", "notez": ["Nope."]}])

    with pytest.raises(story_source.SourceError):
        story_source.compile_source_tree(root)


def test_story_without_passages_has_empty_tuple(tmp_path: Path) -> None:
    story_source = require_story_source()
    package = story_source.compile_source_tree(copy_fixture("mini_ok", tmp_path))

    assert package.world.passages == ()
