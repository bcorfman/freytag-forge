from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from storygame.story_source.cast import StoryCastError, apply_story_cast, parse_story_cast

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


def test_a_cast_without_the_brother_keeps_his_name_with_the_new_officer_name() -> None:
    package = load_story_package(STORY, cast=CAST)

    assert "Luis Harker" in _text(package)
    assert "Delgado" not in _text(package)


def test_a_cast_with_the_brother_renames_him_everywhere() -> None:
    package = load_story_package(STORY, cast={**CAST, "brother": {"name": "Ivan Harker"}})

    assert "Ivan Harker" in _text(package)
    assert "Luis" not in _text(package)


def test_a_cast_that_still_names_the_retired_role_loads_without_it() -> None:
    package = load_story_package(STORY, cast={**CAST, "sister": {"name": "Nadia Harker"}})

    assert "Luis Harker" in _text(package)
    assert "Nadia" not in _text(package)
    assert "sister" not in (parse_story_cast(json.dumps({**CAST, "sister": {"name": "Nadia Harker"}})) or {})


def test_an_unknown_character_is_still_refused() -> None:
    with pytest.raises(StoryCastError, match="unknown character"):
        apply_story_cast({"characters": {}}, {**CAST, "cousin": {"name": "Ida Vale"}}, STORY / "source")
