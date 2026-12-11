"""Focused coverage for the story CLI add-name command."""

from __future__ import annotations

import shutil
from pathlib import Path

from storygame.story_cli import main
from storygame.story_source.yamlio import load_document

SOURCE = Path(__file__).resolve().parents[2] / "data/stories/continuity-initiative/source"


def copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def test_add_name_writes_catalog_mapping(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["add-name", "sample_group", "C-999"]) == 0

    catalog = load_document(root / "catalog.yaml")
    assert catalog["names"]["sample_group"] == {"name": "C-999"}


def test_add_name_rejects_duplicate_identifier(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["add-name", "sample_group", "C-999"]) == 0
    assert main(["add-name", "sample_group", "C-1000"]) == 2

    assert "already exists" in capsys.readouterr().err


def test_add_name_rejects_invalid_identifier(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["add-name", "Bad-Id", "C-999"]) == 2

    assert "invalid name identifier" in capsys.readouterr().err


def test_add_name_keeps_names_and_format_checks_passing(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["add-name", "sample_group", "C-999"]) == 0
    assert main(["names", "--check"]) == 0
    assert main(["fmt", "--check"]) == 0


def test_unknown_command_returns_two(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["no-such-command"]) == 2
