"""Tests for the optional hosted character cast."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from storygame.story_source.cast import StoryCastError, parse_story_cast
from storygame.story_source.reader import read_source_tree
from storygame.web_demo import create_demo_app

ROOT = Path(__file__).parents[1] / "data/stories/continuity-initiative"
CAST = {
    "player": {"name": "Dana Whitfield", "initials": "DQW"},
    "friend": {"name": "Dr. Laura Benton", "nickname": "Lolly"},
    "theorist": {"name": "Victor Hale"},
    "antagonist": {"name": "Martin Ashby"},
    "executive": {"name": "Helen Ashby"},
    "officer": {"name": "Officer Moreno"},
}


def test_no_cast_is_unchanged_and_cast_replaces_catalog_names() -> None:
    original = load_story_package(ROOT)
    assert load_story_package(ROOT, cast=None).model_dump_json() == original.model_dump_json()
    package = load_story_package(ROOT, cast=CAST)
    dumped = package.model_dump_json().casefold()
    forbidden = (
        "claire",
        "josephine",
        "daniel",
        "preston",
        "diana",
        "josie",
        "donovan",
        "castillo",
        "voss",
        "whitlock",
        "delgado",
        "cjd",
    )
    for value in forbidden:
        assert value not in dumped
    assert "Dana" in package.model_dump_json()
    assert "DQW" in package.model_dump_json()


def test_cast_cache_is_scoped_to_cast() -> None:
    assert load_story_package(ROOT) is not load_story_package(ROOT, cast=CAST)


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ([], "JSON object"),
        ({**CAST, "unknown": {"name": "Other Name"}}, "unknown character"),
        ({key: value for key, value in CAST.items() if key != "officer"}, "missing character"),
        ({**CAST, "player": {**CAST["player"], "extra": "x"}}, "unknown field"),
        ({**CAST, "friend": {"name": "Laura Benton", "nickname": "Lolly"}}, "3 words"),
        ({**CAST, "friend": {"name": "Prof. Laura Benton", "nickname": "Lolly"}}, "title"),
        ({**CAST, "theorist": {"name": "Victor H4le"}}, "invalid"),
        ({**CAST, "executive": {"name": "Victor Ashby"}}, "first names"),
        ({**CAST, "friend": {"name": "Dr. Laura Benton", "nickname": "Dana"}}, "nickname"),
        ({**CAST, "player": {"name": "Dana Whitfield", "initials": "dQW"}}, "initials"),
        ({**CAST, "player": {"name": "Dana Whitfield", "initials": "DW"}}, "exactly 3"),
        ({**CAST, "player": {"name": "Dana Whitfield", "initials": "XQW"}}, "start"),
        ({**CAST, "player": {"name": "Army Whitfield", "initials": "AQW"}}, "source text"),
        ({**CAST, "player": {"name": "Tara Emerson", "initials": "THE"}}, "already occurs"),
    ],
)
def test_each_cast_validation_rule_rejects_bad_values(bad: object, message: str) -> None:
    if isinstance(bad, list):
        with pytest.raises(StoryCastError, match=message):
            parse_story_cast(json.dumps(bad))
    else:
        with pytest.raises(StoryCastError, match=message):
            load_story_package(ROOT, cast=bad)  # type: ignore[arg-type]


def test_cast_is_applied_before_variable_resolution() -> None:
    tree, diagnostics = read_source_tree(ROOT / "source", cast=CAST)
    assert not diagnostics
    assert tree.files["catalog.yaml"]["characters"]["friend"]["name"] == "Dr. Laura Benton"
    assert "Dana" in tree.files["catalog.yaml"]["characters"]["friend"]["narrator_bio"]


def test_create_app_rejects_invalid_cast(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("STORY_CAST", "not-json")
    with pytest.raises(RuntimeError, match="valid JSON"):
        create_demo_app(package_roots=(ROOT,), store_path=tmp_path / "sessions.sqlite")


def test_loader_does_not_read_environment_cast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORY_CAST", json.dumps(CAST))
    assert load_story_package(ROOT).characters[0].name == "Claire Donovan"
