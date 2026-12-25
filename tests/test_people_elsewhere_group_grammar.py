"""The located-person line agrees with groups and names its place with an article."""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fallback import people_elsewhere_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _line(scene_id: str, entity_id: str) -> str:
    state, _engine = scene_engine(PACKAGE, scene_id, turn_index=3)
    return people_elsewhere_line(state, (entity_id,))


def test_a_group_takes_a_plural_verb() -> None:
    line = _line("3C", "corridor_guards")

    assert "The guards are in" in line
    assert "guards is" not in line


def test_a_group_in_3a_takes_a_plural_verb() -> None:
    assert " are in " in _line("3A", "captives")


def test_a_place_name_without_a_determiner_gets_the() -> None:
    line = _line("3C", "executive")

    assert "is in the executive office" in line
    assert "in executive office" not in line
