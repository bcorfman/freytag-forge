from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_cli import main
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.convert_catalog import convert_catalog
from storygame.story_source.yamlio import dumps_document, load_document

SOURCE = Path("data/stories/continuity-initiative/source")


def _copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def _write_catalog(root: Path, value) -> None:
    path = root / "catalog.yaml"
    document = load_document(path)
    if value is None:
        document.pop("protected_entities", None)
    else:
        document["protected_entities"] = value
    path.write_text(dumps_document(document), encoding="utf-8")


def test_protected_entities_loads_as_tuple_and_is_optional(tmp_path: Path) -> None:
    root = _copy_source(tmp_path)
    _write_catalog(root, None)
    package = compile_source_tree(root)
    assert package.world.protected_entities == ()
    assert "protected_entities" not in convert_catalog(package, {})


def test_protected_entities_round_trip_is_preserved(tmp_path: Path) -> None:
    root = _copy_source(tmp_path)
    _write_catalog(root, ["josephine", "memory_card"])
    package = compile_source_tree(root)
    assert package.world.protected_entities == ("josephine", "memory_card")
    assert convert_catalog(package, {})["protected_entities"] == ["josephine", "memory_card"]


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("josephine", "must be list"),
        (["josephine", 7], "must be str"),
        (["josephine", "josephine"], "duplicate"),
        (["kitchen"], "unknown or disallowed"),
    ],
)
def test_invalid_protected_entities_refuse_loading(tmp_path: Path, value, message: str) -> None:
    root = _copy_source(tmp_path)
    _write_catalog(root, value)
    with pytest.raises(Exception, match=message):
        compile_source_tree(root)


def test_story_tool_replaces_adds_and_drops_only_the_protected_list(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    catalog = root / "catalog.yaml"
    assert main(["set", "catalog:story.protected_entities", "[josephine]"]) == 0
    assert main(["set", "catalog:story.protected_entities", "--add", "memory_card"]) == 0
    assert main(["set", "catalog:story.protected_entities", "--drop", "josephine"]) == 0
    assert load_document(catalog)["protected_entities"] == ["memory_card"]


def test_story_tool_add_creates_the_missing_protected_list(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    catalog = root / "catalog.yaml"
    document = load_document(catalog)
    document.pop("protected_entities", None)
    catalog.write_text(dumps_document(document), encoding="utf-8")

    assert main(["set", "catalog:story.protected_entities", "--add", "josephine"]) == 0
    assert load_document(catalog)["protected_entities"] == ["josephine"]


@pytest.mark.parametrize("address", ["catalog:story.protected_knowledge", "catalog:other.protected_entities"])
def test_story_tool_refuses_every_other_catalog_address_without_writing(
    tmp_path: Path, monkeypatch, capsys, address: str
):
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    catalog = root / "catalog.yaml"
    original = catalog.read_bytes()
    assert main(["set", address, "[josephine]"]) != 0
    assert catalog.read_bytes() == original
    assert "Traceback" not in capsys.readouterr().err


@pytest.mark.parametrize("value", ["[kitchen]", "[josephine, josephine]"])
def test_story_tool_refuses_invalid_result_and_restores_bytes(tmp_path: Path, monkeypatch, capsys, value: str):
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    catalog = root / "catalog.yaml"
    original = catalog.read_bytes()
    assert main(["set", "catalog:story.protected_entities", value]) != 0
    assert catalog.read_bytes() == original
    assert "Traceback" not in capsys.readouterr().err
