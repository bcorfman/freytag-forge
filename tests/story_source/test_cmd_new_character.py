from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_cli import _build_parser
from storygame.story_cmds import cmd_new
from storygame.story_source.diagnostics import Diagnostic, SourceError
from storygame.story_source.yamlio import load_document
from tests.story_source.helpers import copy_fixture, require_story_source


def _parse(arguments: list[str]):
    return _build_parser().parse_args(["new", "character", *arguments])


def _source_bytes(root: Path) -> dict[Path, bytes]:
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_new_character_adds_catalog_entry_and_placement(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    args = _parse(
        [
            "new_character",
            "--name",
            "New Character",
            "--bio",
            "A new narrator bio.",
            "--alias",
            "New",
            "--alias",
            "the newcomer",
            "--scene",
            "1A",
            "--parent",
            "kitchen",
            "--text",
            "by the workstation",
        ]
    )

    assert cmd_new.run(args, root) == 0

    catalog = load_document(root / "catalog.yaml")
    assert catalog["characters"]["new_character"] == {
        "name": "New Character",
        "aliases": ["New", "the newcomer"],
        "narrator_bio": "A new narrator bio.",
    }
    scene = load_document(root / "scenes" / "1A.yaml")
    assert scene["placements"]["new_character"] == {
        "parent": "kitchen",
        "text": "by the workstation",
    }
    story_source = require_story_source()
    assert story_source.check_source_tree(root) == []
    package = story_source.compile_source_tree(root)
    scene_metadata = next(scene.metadata for scene in package.scenes if scene.scene_id == "1A")
    assert scene_metadata.character_placements["new_character"].parent == "kitchen"


def test_new_character_refuses_a_used_id_and_changes_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    before = _source_bytes(root)

    assert (
        cmd_new.run(
            _parse(
                [
                    "friend",
                    "--name",
                    "Another Friend",
                    "--bio",
                    "A duplicate.",
                    "--scene",
                    "1A",
                    "--parent",
                    "kitchen",
                ]
            ),
            root,
        )
        != 0
    )
    assert _source_bytes(root) == before
    assert "id already used: friend" in capsys.readouterr().err


def test_new_character_refuses_an_unknown_scene_or_place(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    before = _source_bytes(root)
    base = ["new_character", "--name", "New Character", "--bio", "A bio."]

    assert cmd_new.run(_parse([*base, "--scene", "9Z", "--parent", "kitchen"]), root) == 2
    assert cmd_new.run(_parse([*base, "--scene", "1A", "--parent", "unknown_place"]), root) == 2

    assert _source_bytes(root) == before
    error = capsys.readouterr().err
    assert "unknown scene id: 9Z" in error
    assert "unknown place id: unknown_place" in error


def test_new_character_rolls_back_when_checks_fail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    before = _source_bytes(root)

    def fail_checks(_root: Path) -> None:
        raise SourceError([Diagnostic("TEST", "catalog.yaml", "characters.new_character", "record", "failed")])

    monkeypatch.setattr(cmd_new, "compile_source_tree", fail_checks)

    assert (
        cmd_new.run(
            _parse(
                [
                    "new_character",
                    "--name",
                    "New Character",
                    "--bio",
                    "A bio.",
                    "--scene",
                    "1A",
                    "--parent",
                    "kitchen",
                ]
            ),
            root,
        )
        == 1
    )
    assert _source_bytes(root) == before
