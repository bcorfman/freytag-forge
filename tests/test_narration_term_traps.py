from __future__ import annotations

import shutil
from pathlib import Path

import pytest

import storygame.story_package.loader as loader
from storygame.story_package import StoryPackageError, load_story_package
from storygame.story_package.loader import _validate_narration_term_traps

PACKAGE = Path("data/stories/continuity-initiative")


def test_continuity_package_has_no_authored_narration_term_traps() -> None:
    package = load_story_package(PACKAGE)

    assert package.story_id == "continuity_initiative"
    _validate_narration_term_traps(package)


def test_loader_rejects_an_uncommitted_guarded_term_in_scene_prose(tmp_path: Path) -> None:
    root = tmp_path / "package"
    shutil.copytree(PACKAGE, root)
    plot = root / "plot.md"
    contents = plot.read_text(encoding="utf-8")
    contents = contents.replace(
        "entry_text: \"Josephine's text came in",
        "entry_text: \"A restricted infrastructure corridor appeared. Josephine's text came in",
        1,
    )
    plot.write_text(contents, encoding="utf-8")

    with pytest.raises(
        StoryPackageError,
        match="scene 1A.*infrastructure corridor.*k_sl_2a_c_r2",
    ):
        load_story_package(root)


def test_loader_rejects_an_uncommitted_guarded_term_in_scene_frame_situation(tmp_path: Path) -> None:
    root = tmp_path / "package"
    shutil.copytree(PACKAGE, root)
    knowledge = root / "knowledge.yaml"
    contents = knowledge.read_text(encoding="utf-8")
    contents = contents.replace(
        "situation: A supposedly abandoned freight terminal whose fresh tire tracks, humming air vents, and heavy "
        "electrical service show that it is active. Claire and Daniel are in its lower service level, looking for "
        "a way to confirm what lies deeper below.",
        "situation: A supposedly abandoned freight terminal above a dead drop.",
        1,
    )
    knowledge.write_text(contents, encoding="utf-8")

    with pytest.raises(
        StoryPackageError,
        match="scene 1C.*dead drop.*k_sl_1a_b_r1",
    ):
        load_story_package(root)


def test_loader_runs_narration_term_trap_lint_without_authored_handoff_validator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "package"
    shutil.copytree(PACKAGE, root)
    plot = root / "plot.md"
    contents = plot.read_text(encoding="utf-8")
    contents = contents.replace(
        "entry_text: \"Josephine's text came in",
        "entry_text: \"A restricted infrastructure corridor appeared. Josephine's text came in",
        1,
    )
    plot.write_text(contents, encoding="utf-8")
    monkeypatch.setattr(loader, "_validate_authored_handoffs", lambda package: None)

    with pytest.raises(
        StoryPackageError,
        match="scene 1A.*infrastructure corridor.*k_sl_2a_c_r2",
    ):
        load_story_package(root)
