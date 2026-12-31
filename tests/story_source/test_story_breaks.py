"""Tests for catalog-declared story breaks."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.story_source.helpers import copy_fixture, patch_source, require_story_source


def test_declared_story_break_reaches_world_with_resolved_warning(tmp_path: Path) -> None:
    """Compile all story-break fields and resolve its catalog-backed warning."""

    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root,
        "catalog.yaml",
        "story_breaks",
        [
            {
                "id": "memory_card_break",
                "scene_id": "1A",
                "thing": "memory_card",
                "holder": "friend",
                "fact": "memory_card_recovered",
                "warning": "$friend.first still has the memory card.",
            }
        ],
    )

    package = story_source.compile_source_tree(root)

    assert [break_record.model_dump() for break_record in package.world.story_breaks] == [
        {
            "id": "memory_card_break",
            "scene_id": "1A",
            "thing": "memory_card",
            "holder": "friend",
            "fact": "memory_card_recovered",
            "warning": "Laura still has the memory card.",
            "also_sets": {},
        }
    ]
    assert "$" not in package.world.story_breaks[0].warning


def test_story_break_misspelled_key_is_refused(tmp_path: Path) -> None:
    """Reject a story-break record whose fields are not exactly spelled."""

    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root,
        "catalog.yaml",
        "story_breaks",
        [
            {
                "id": "memory_card_break",
                "scene_id": "1A",
                "thing": "memory_card",
                "holder": "friend",
                "fact": "memory_card_recovered",
                "warnng": "The break is imminent.",
            }
        ],
    )

    with pytest.raises(story_source.SourceError):
        story_source.compile_source_tree(root)


def test_story_without_story_breaks_has_empty_tuple(tmp_path: Path) -> None:
    """Keep the runtime default empty when the optional catalog key is absent."""

    story_source = require_story_source()
    package = story_source.compile_source_tree(copy_fixture("mini_ok", tmp_path))

    assert package.world.story_breaks == ()
