"""Tests for scene-local authored line templates."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from storygame.story_cli import main
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.lookup import story_text
from storygame.story_source.variables import VariableError
from storygame.story_source.yamlio import dumps_document, load_document
from tests.story_words import sw

SOURCE = Path(__file__).resolve().parents[2] / "data" / "stories" / "continuity-initiative" / "source"


def copy_source(tmp_path: Path, name: str = "source") -> Path:
    root = tmp_path / name
    shutil.copytree(SOURCE, root)
    return root


def write_scene(root: Path, scene_id: str, document: object) -> None:
    (root / "scenes" / f"{scene_id}.yaml").write_text(dumps_document(document), encoding="utf-8")


def add_line(root: Path, line_id: str = "warning_x", text: str = '$theorist says, "Wait."') -> None:
    path = root / "scenes" / "1C.yaml"
    scene = load_document(path)
    scene.setdefault("lines", {})[line_id] = text
    write_scene(root, "1C", scene)


def test_scene_line_compiles_to_the_same_package_as_inline_text(tmp_path: Path) -> None:
    line_root = copy_source(tmp_path, "line")
    add_line(line_root)
    scene = load_document(line_root / "scenes" / "1C.yaml")
    next(beat for beat in scene["beats"] if beat["id"] == "transfer_nudge_1c")["say"][0]["text"] = (
        "A siren. $lines.warning_x"
    )
    write_scene(line_root, "1C", scene)

    inline_root = copy_source(tmp_path, "inline")
    scene = load_document(inline_root / "scenes" / "1C.yaml")
    next(beat for beat in scene["beats"] if beat["id"] == "transfer_nudge_1c")["say"][0]["text"] = (
        'A siren. $theorist says, "Wait."'
    )
    write_scene(inline_root, "1C", scene)

    assert compile_source_tree(line_root).model_dump_json() == compile_source_tree(inline_root).model_dump_json()


def test_scene_line_resolves_inside_text_with_exact_spacing(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_line(root)
    scene = load_document(root / "scenes" / "1C.yaml")
    next(beat for beat in scene["beats"] if beat["id"] == "transfer_nudge_1c")["say"][0]["text"] = (
        "A siren. $lines.warning_x"
    )
    write_scene(root, "1C", scene)
    package = compile_source_tree(root)

    assert story_text("beat:transfer_nudge_1c.say[0].text", package=package) == sw(
        'A siren. $theorist.first says, "Wait."'
    )
    assert "$lines.warning_x" in story_text("beat:transfer_nudge_1c.say[0].text", package=package, source=True)


def test_scene_line_resolves_in_the_match_file(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_line(root, "term_x", "C-118-07")
    path = root / "scenes" / "1C.match.yaml"
    match = load_document(path)
    terms = match["claims"]["k_sl_1c_b_r1"]["leak_terms"]
    terms[0] = "C-118-07"
    terms[0] = "$lines.term_x"
    path.write_text(dumps_document(match), encoding="utf-8")
    untouched = compile_source_tree(copy_source(tmp_path, "untouched"))
    assert compile_source_tree(root).model_dump_json() == untouched.model_dump_json()


def test_scene_line_is_unknown_in_another_scene(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    scene = load_document(root / "scenes" / "2A.yaml")
    scene["entry"] = "$lines.warning_x"
    write_scene(root, "2A", scene)
    with pytest.raises(SourceError, match=r"unknown story variable \$lines\.warning_x"):
        compile_source_tree(root)


def test_unknown_scene_line_is_refused(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    scene = load_document(root / "scenes" / "1C.yaml")
    scene["entry"] = "$lines.missing"
    write_scene(root, "1C", scene)
    with pytest.raises(SourceError, match=r"unknown story variable \$lines\.missing"):
        compile_source_tree(root)


def test_scene_line_cycle_is_refused(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    scene = load_document(root / "scenes" / "1C.yaml")
    scene["lines"] = {"a": "$lines.b", "b": "$lines.a"}
    scene["entry"] = "$lines.a"
    write_scene(root, "1C", scene)
    with pytest.raises((VariableError, SourceError)):
        compile_source_tree(root)


def test_guarded_term_inside_a_scene_line_is_still_refused(tmp_path: Path) -> None:
    baseline = copy_source(tmp_path, "baseline")
    scene = load_document(baseline / "scenes" / "1C.yaml")
    scene["entry"] = "blankets in order"
    write_scene(baseline, "1C", scene)
    with pytest.raises(SourceError) as baseline_error:
        compile_source_tree(baseline)

    root = copy_source(tmp_path, "line")
    add_line(root, "guarded_x", "blankets in order")
    scene = load_document(root / "scenes" / "1C.yaml")
    scene["entry"] = "$lines.guarded_x"
    write_scene(root, "1C", scene)
    with pytest.raises(SourceError) as line_error:
        compile_source_tree(root)
    assert str(line_error.value) == str(baseline_error.value)


def test_names_check_flags_a_literal_name_inside_a_scene_line(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    catalog = load_document(root / "catalog.yaml")
    friend_name = catalog["characters"]["friend"]["name"].split()[-1]
    add_line(root, "name_x", friend_name)
    monkeypatch.chdir(root)
    assert main(["names", "--check"]) != 0
    output = capsys.readouterr().out
    assert "scene:1C.lines" in output or "1C.yaml" in output


def test_set_creates_and_show_reads_a_scene_line(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)
    assert main(["set", "scene:1C.lines.warning_x", '$theorist says, "Wait."']) == 0
    assert main(["show", "scene:1C.lines.warning_x"]) == 0
    assert sw('$theorist.first says, "Wait."') in capsys.readouterr().out
    assert main(["fmt", "--check"]) == 0


def test_drop_refuses_a_scene_line_that_is_in_use(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    add_line(root)
    scene = load_document(root / "scenes" / "1C.yaml")
    next(beat for beat in scene["beats"] if beat["id"] == "transfer_nudge_1c")["say"][0]["text"] = (
        "A siren. $lines.warning_x"
    )
    write_scene(root, "1C", scene)
    before = {path: hashlib.sha256(path.read_bytes()).digest() for path in root.rglob("*.yaml")}
    monkeypatch.chdir(root)
    assert main(["drop", "scene:1C.lines.warning_x"]) == 2
    assert "beat:transfer_nudge_1c.say[0].text" in capsys.readouterr().err
    assert before == {path: hashlib.sha256(path.read_bytes()).digest() for path in root.rglob("*.yaml")}


def test_impact_lists_every_record_that_uses_a_scene_line(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    add_line(root)
    scene = load_document(root / "scenes" / "1C.yaml")
    scene["entry"] = "$lines.warning_x"
    next(beat for beat in scene["beats"] if beat["id"] == "transfer_nudge_1c")["say"][0]["text"] = (
        "A siren. $lines.warning_x"
    )
    write_scene(root, "1C", scene)
    monkeypatch.chdir(root)
    assert main(["impact", "scene:1C.lines.warning_x"]) == 0
    output = capsys.readouterr().out
    assert "scene:1C.entry" in output
    assert "beat:transfer_nudge_1c.say[0].text" in output


def test_rename_refuses_a_scene_line_id(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    add_line(root)
    monkeypatch.chdir(root)
    assert main(["rename", "scene:1C.lines.warning_x", "warning_y"]) == 2
    assert capsys.readouterr().err.strip() == "scene lines cannot be renamed yet; set a new line and drop the old one"


def test_lines_is_a_reserved_catalog_id(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    catalog = load_document(root / "catalog.yaml")
    catalog.setdefault("names", {})["lines"] = {"name": "x"}
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")
    with pytest.raises(SourceError, match="lines"):
        compile_source_tree(root)
