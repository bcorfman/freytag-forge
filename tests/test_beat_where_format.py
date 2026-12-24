from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_cli import main
from storygame.story_package.loader import load_story_package
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.yamlio import dumps_document, load_document

SOURCE = Path(__file__).resolve().parents[1] / "data/stories/continuity-initiative/source"


def copy_story(tmp_path: Path) -> Path:
    root = tmp_path / "continuity-initiative"
    shutil.copytree(SOURCE.parent, root)
    return root


def test_story_tool_writes_where_and_elsewhere(tmp_path, monkeypatch) -> None:
    root = copy_story(tmp_path)
    monkeypatch.chdir(root / "source")

    assert main(["set", "beat:player_steadies_1a.say[0].elsewhere", "kitchen"]) == 0
    assert main(["set", "beat:player_steadies_1a.where", "kitchen"]) == 0
    assert main(["fmt"]) == 0

    scene = load_document(root / "source/scenes/1A.yaml")
    beat = next(item for item in scene["beats"] if item["id"] == "player_steadies_1a")
    assert beat["where"] == "kitchen"
    assert beat["say"][0]["elsewhere"] == "kitchen"


@pytest.mark.parametrize(
    ("field", "value", "needle"),
    [
        ("where", "not_a_location", "where"),
        ("say", [{"text": "not verbatim", "verbatim": False}], "verbatim"),
        (
            "say",
            [
                {"text": "one", "verbatim": True},
                {"text": "two", "verbatim": True, "elsewhere": "kitchen"},
            ],
            "elsewhere",
        ),
    ],
)
def test_load_refuses_bad_where_beats(tmp_path, field, value, needle) -> None:
    root = copy_story(tmp_path)
    scene_path = root / "source/scenes/1A.yaml"
    scene = load_document(scene_path)
    beat = next(item for item in scene["beats"] if item["id"] == "player_steadies_1a")
    beat["where"] = value if field == "where" else "kitchen"
    beat[field] = value
    scene_path.write_text(dumps_document(scene), encoding="utf-8")

    with pytest.raises(SourceError, match=needle):
        load_story_package(root)


def test_only_1a_3a_and_3c_beats_carry_where_fields(tmp_path) -> None:
    root = copy_story(tmp_path)
    package = load_story_package(root)

    beats_with_where = {
        event.id for event in package.pacing.events if event.scene_id in ("1A", "3A", "3C") and event.where is not None
    }
    assert beats_with_where
    assert all(event.where is not None for event in package.pacing.events if event.id in beats_with_where)
    assert all(
        event.where is None and all(realization.elsewhere is None for realization in event.realizations)
        for event in package.pacing.events
        if event.id not in beats_with_where
    )
