from __future__ import annotations

import re
import shutil
from pathlib import Path

from storygame.story_cli import main
from storygame.story_source.reader import read_source_tree


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    root.mkdir()
    (root / "catalog.yaml").write_text(
        """schema: 1
places: {}
characters:
  friend:
    name: Dr. Josephine Castillo
    aliases:
    - Josephine
    nickname: Josie
groups: {}
items: {}
kinds: {}
connections: {}
protected_knowledge: []
disclosure_guards: {}
unplaced_facts: {}
""",
        encoding="utf-8",
    )
    (root / "story.yaml").write_text("schema: 1\nstory: demo\n", encoding="utf-8")
    return root


def test_every_variable_form_resolves(tmp_path: Path):
    root = _tree(tmp_path)
    (root / "scene.yaml").write_text(
        "text: '$friend|$friend.full|$friend.first|$friend.last|$friend.nickname|$friend.first.lower|$friend.'\n",
        encoding="utf-8",
    )
    tree, diagnostics = read_source_tree(root)
    assert not diagnostics
    assert tree.files["scene.yaml"]["text"] == (
        "Josephine|Dr. Josephine Castillo|Josephine|Castillo|Josie|josephine|Josephine."
    )


def test_unknown_variable_reports_file_and_variable(tmp_path: Path):
    root = _tree(tmp_path)
    (root / "scene.yaml").write_text("text: '$missing.first'\n", encoding="utf-8")
    _, diagnostics = read_source_tree(root)
    assert diagnostics and diagnostics[0].file == "scene.yaml"
    assert "$missing.first" in diagnostics[0].message


def test_names_check_fails_for_typed_name_and_real_story_passes(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    (root / "scene.yaml").write_text("text: Josephine\n", encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["names", "--check"]) == 1
    monkeypatch.chdir(Path(__file__).parents[1])
    assert main(["names", "--check"]) == 0


def test_names_convert_is_idempotent(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    scene = root / "scene.yaml"
    scene.write_text("text: Josephine Castillo\n", encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["names", "--convert"]) == 0
    first = scene.read_text(encoding="utf-8")
    assert "$friend.first $friend.last" in first
    assert main(["names", "--convert"]) == 0
    assert scene.read_text(encoding="utf-8") == first


def test_known_noncharacter_variable_is_a_build_error(tmp_path: Path):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace("places: {}", "places:\n  memory_card:\n    name: Drawer")
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.yaml").write_text("text: '$memory_card'\n", encoding="utf-8")

    _, diagnostics = read_source_tree(root)

    assert diagnostics and diagnostics[0].file == "scene.yaml"
    assert "$memory_card" in diagnostics[0].message


def test_names_convert_leaves_match_from_references_untouched(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    match = root / "scene.match.yaml"
    match.write_text("claims:\n  clue:\n    action_evidence:\n      - from:\n          - Josephine\n", encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["names", "--convert"]) == 0
    converted = match.read_text(encoding="utf-8")
    assert "Josephine" in converted
    assert "$friend" not in converted


def test_rename_rewrites_all_entity_variables(tmp_path: Path, monkeypatch):
    source = Path(__file__).parents[1] / "data/stories/continuity-initiative"
    copy = tmp_path / "story"
    shutil.copytree(source, copy)
    monkeypatch.chdir(copy / "source")
    assert main(["rename", "entity:neighbor", "neighbor_two"]) == 0
    text = "\n".join(path.read_text(encoding="utf-8") for path in (copy / "source").rglob("*.yaml"))
    assert not re.search(r"\$neighbor(?:\.|$|[^_a-z0-9])", text)
