from __future__ import annotations

from pathlib import Path

import pytest

from storygame import fast_yaml
from tests.story_source.helpers import copy_fixture, require_story_source


def test_mini_ok_reads_exactly_the_fixture_files(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)

    tree, diagnostics = story_source.read_source_tree(root)

    assert diagnostics == []
    assert list(tree.files) == [
        "catalog.yaml",
        "scenes/1A.match.yaml",
        "scenes/1A.yaml",
        "scenes/2C.match.yaml",
        "scenes/2C.yaml",
        "story.yaml",
    ]


def test_duplicate_key_is_reported_with_lines(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    scene = root / "scenes/1A.yaml"
    original = scene.read_text(encoding="utf-8")
    needle = (
        "        intent: Kristin searches beneath the KMS drawer, finds Michelle's hidden "
        "memory card, and keeps it with her."
    )
    scene.write_text(original.replace(needle, needle + "\n        intent: duplicate intent"), encoding="utf-8")
    duplicate_line = scene.read_text(encoding="utf-8").splitlines().index("        intent: duplicate intent") + 1

    _, diagnostics = story_source.read_source_tree(root)

    assert len(diagnostics) == 1
    diagnostic = diagnostics[0]
    assert diagnostic.name == "L1.duplicate_key"
    assert diagnostic.file and diagnostic.address and diagnostic.field
    assert "intent" in diagnostic.message
    assert "line" in diagnostic.message
    assert str(duplicate_line) in diagnostic.message


def test_broken_yaml_reports_libyaml_syntax_error_with_file_and_line(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "broken.yaml").write_text("a: b: c", encoding="utf-8")

    _, diagnostics = story_source.read_source_tree(root)

    assert len(diagnostics) == 1
    assert diagnostics[0].name == "L1.syntax"
    assert "mapping values are not allowed in this context" in diagnostics[0].message
    assert "broken.yaml" in diagnostics[0].message
    assert "line 1" in diagnostics[0].message


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("tab.yaml", 'value: "a\tb"\n'),
        ("bom.yaml", 'value: "a\ufeffb"\n'),
        ("tag.yaml", "value: !!str bar\n"),
        ("marker.yaml", "---\nvalue: one\n"),
        ("scalar.yaml", "value: |#comment\n  text\n"),
    ],
)
def test_forbidden_fast_yaml_constructs_are_syntax_diagnostics(tmp_path: Path, name: str, text: str) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / name).write_text(text, encoding="utf-8")

    _, diagnostics = story_source.read_source_tree(root)

    assert [diagnostic.name for diagnostic in diagnostics] == ["L1.syntax"]


def test_allowed_text_and_yaml_features_are_accepted(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    path = root / "allowed.yaml"
    path.write_text(
        'title: Café\nquestion: [Who?]\nshout: Stop!\npipe: "a|b"\n'
        "original: &answer yes\nalias: *answer\nprose: |\n  A normal block scalar.\n",
        encoding="utf-8",
    )

    tree, diagnostics = story_source.read_source_tree(root)

    assert diagnostics == []
    assert tree.files["allowed.yaml"]["alias"] is True


@pytest.mark.parametrize(
    "text",
    [
        "a: &x |\n  y\n",
        "a: &x\n  |\n    y\n",
        "a: &x # comment containing | and >\n  |\n    y\n",
        "a: &x >-\n  y\n",
        "a: &x |2\n    y\n",
    ],
)
def test_anchored_block_scalars_are_accepted(tmp_path: Path, text: str) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "anchored.yaml").write_text(text, encoding="utf-8")

    tree, diagnostics = story_source.read_source_tree(root)

    assert diagnostics == []
    assert tree.files["anchored.yaml"]["a"].strip() == "y"


@pytest.mark.parametrize(
    "text",
    [
        "a: &x |#\n  y\n",
        "a: &1 |#\n  y\n",
    ],
)
def test_anchored_run_on_block_scalar_headers_are_refused(tmp_path: Path, text: str) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "anchored.yaml").write_text(text, encoding="utf-8")

    _, diagnostics = story_source.read_source_tree(root)

    assert [diagnostic.name for diagnostic in diagnostics] == ["L1.syntax"]


def test_ruamel_writer_output_with_special_strings_round_trips(tmp_path: Path) -> None:
    from storygame.story_source.yamlio import dumps_document

    document = {"tab": "a\tb", "bom": "a\ufeffb", "bang": "!"}
    text = dumps_document(document)

    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "written.yaml").write_text(text, encoding="utf-8")

    tree, diagnostics = story_source.read_source_tree(root)

    assert diagnostics == []
    assert tree.files["written.yaml"] == document


def test_check_calls_module_level_problem_finder(monkeypatch) -> None:
    monkeypatch.setattr(fast_yaml, "find_problem", lambda text: (2, "independent test problem"))

    with pytest.raises(fast_yaml.StoryYamlError, match="independent test problem"):
        fast_yaml.check("valid: text\nvalid: text\nvalid: text\n", "test.yaml")


def test_tab_after_scalar_is_a_syntax_diagnostic(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "tab.yaml").write_text("- 3A\t\n", encoding="utf-8")

    _, diagnostics = story_source.read_source_tree(root)

    assert [diagnostic.name for diagnostic in diagnostics] == ["L1.syntax"]


def test_yaml_syntax_error_is_a_diagnostic(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = tmp_path / "source"
    root.mkdir()
    (root / "broken.yaml").write_text("schema: [\n", encoding="utf-8")

    tree, diagnostics = story_source.read_source_tree(root)

    assert tree.files == {"broken.yaml": None}
    assert [diagnostic.name for diagnostic in diagnostics] == ["L1.syntax"]


def test_line_of_returns_the_line_of_a_known_key(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)
    tree, diagnostics = story_source.read_source_tree(root)

    assert diagnostics == []
    assert tree.line_of("scenes/1A.yaml", ("scene",)) == 2


def test_reading_is_deterministic(tmp_path: Path) -> None:
    story_source = require_story_source()
    root = copy_fixture("mini_ok", tmp_path)

    first_tree, first_diagnostics = story_source.read_source_tree(root)
    second_tree, second_diagnostics = story_source.read_source_tree(root)

    assert first_tree.files == second_tree.files
    assert first_diagnostics == second_diagnostics
    assert first_tree.line_of("scenes/1A.yaml", ("scene",)) == second_tree.line_of("scenes/1A.yaml", ("scene",))
