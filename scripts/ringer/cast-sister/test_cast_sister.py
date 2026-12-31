from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from storygame.story_source.cast import StoryCastError, apply_story_cast

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data/stories/continuity-initiative"

CAST = {
    "player": {"name": "Ada Quill", "initials": "AXQ"},
    "friend": {"name": "Dr. Brenna Oakes", "nickname": "Bee"},
    "theorist": {"name": "Cyrus Penn"},
    "antagonist": {"name": "Edgar Loomis"},
    "executive": {"name": "Freya Loomis"},
    "officer": {"name": "Officer Harker"},
    "neighbor": {"name": "Gus Winslow"},
}


def _text(package) -> str:
    return package.model_dump_json()


def test_a_cast_without_the_sister_keeps_her_name_with_the_new_officer_name() -> None:
    package = load_story_package(STORY, cast=CAST)

    assert "Lucia Harker" in _text(package)
    assert "Delgado" not in _text(package)


def test_a_cast_with_the_sister_renames_her_everywhere() -> None:
    package = load_story_package(STORY, cast={**CAST, "sister": {"name": "Nadia Harker"}})

    assert "Nadia Harker" in _text(package)
    assert "Lucia" not in _text(package)


def test_an_unknown_character_is_still_refused() -> None:
    with pytest.raises(StoryCastError, match="unknown character"):
        apply_story_cast({"characters": {}}, {**CAST, "cousin": {"name": "Ida Vale"}}, STORY / "source")
