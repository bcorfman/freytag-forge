from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_cli import main
from storygame.story_source import check_source_tree
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.diagnostics import SourceError
from storygame.story_source.variables import resolve_text
from storygame.story_source.yamlio import dumps_document, load_document
from tests.story_words import sw

SOURCE = Path(__file__).resolve().parents[2] / "data" / "stories" / "continuity-initiative" / "source"
NUMBER_CARRIER_TERMS = {
    "one": "blanket",
    "many": "blankets",
    "marking": "marked across the upper back",
    "cover": "under the raised hood",
    "reveal": "the hood shifts, and the blanket shows",
    "shown_name": "stenciled numbers",
    "short_name": "stencils",
}


def copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def add_terms(root: Path) -> None:
    catalog = load_document(root / "catalog.yaml")
    catalog["terms"]["number_carrier"] = NUMBER_CARRIER_TERMS.copy()
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")


def set_text(root: Path, text: str) -> None:
    scene = load_document(root / "scenes" / "1C.yaml")
    scene["entry"] = text
    (root / "scenes" / "1C.yaml").write_text(dumps_document(scene), encoding="utf-8")


def set_claim_says(root: Path, text: str) -> None:
    scene = load_document(root / "scenes" / "1C.yaml")
    claim = next(item for item in scene["reveals"] if item["id"] == "sl_1c_b")["variants"]["r1"]
    claim["says"] = text
    (root / "scenes" / "1C.yaml").write_text(dumps_document(scene), encoding="utf-8")


def set_leak_term(root: Path, value: str) -> None:
    match = load_document(root / "scenes" / "1C.match.yaml")
    leak_terms = match["claims"]["k_sl_1c_b_r1"]["leak_terms"]
    leak_terms[-1] = value
    (root / "scenes" / "1C.match.yaml").write_text(dumps_document(match), encoding="utf-8")


def set_numbers_alias(root: Path, value: str) -> None:
    catalog = load_document(root / "catalog.yaml")
    item = catalog["items"]["captive_numbers"]
    alias_index = item["scoped_aliases"].index("numbers")
    item["scoped_aliases"][alias_index] = value
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")


def inline_number_carrier(root: Path) -> None:
    for path in root.rglob("*.yaml"):
        text = path.read_text(encoding="utf-8")
        for part, value in NUMBER_CARRIER_TERMS.items():
            text = text.replace(f"$number_carrier.{part}", value)
        path.write_text(text, encoding="utf-8")


def test_term_compiles_to_the_same_package_as_inline_text(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_claim_says(
        root,
        "Guards walk living, sedated captives down the dock ramp; one stumbling captive's "
        "$number_carrier.one reads $designation_group-06.",
    )
    expected_root = copy_source(tmp_path / "expected")
    add_terms(expected_root)
    set_claim_says(
        expected_root,
        "Guards walk living, sedated captives down the dock ramp; one stumbling captive's "
        "blanket reads $designation_group-06.",
    )
    expected = compile_source_tree(expected_root).model_dump_json()
    assert compile_source_tree(root).model_dump_json() == expected


def test_term_resolves_in_a_match_file_leak_term(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_leak_term(root, "$number_carrier.many in order")
    expected_root = copy_source(tmp_path / "expected")
    add_terms(expected_root)
    set_leak_term(expected_root, "blankets in order")
    expected = compile_source_tree(expected_root).model_dump_json()
    assert compile_source_tree(root).model_dump_json() == expected


def test_term_resolves_in_a_catalog_alias(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_numbers_alias(root, "$number_carrier.one numbers")
    expected_root = copy_source(tmp_path / "expected")
    add_terms(expected_root)
    set_numbers_alias(expected_root, "blanket numbers")
    expected = compile_source_tree(expected_root).model_dump_json()
    assert compile_source_tree(root).model_dump_json() == expected


def test_term_case_form_resolves(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier.one.cap")
    catalog = load_document(root / "catalog.yaml")
    assert resolve_text("$number_carrier.one.cap", catalog) == "Blanket"


def test_one_term_edit_changes_every_use(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_claim_says(root, "one $number_carrier.one")
    set_leak_term(root, "$number_carrier.many in order")
    set_numbers_alias(root, "$number_carrier.one numbers")
    monkeypatch.chdir(root)
    assert main(["set", "catalog:terms.number_carrier.one", "wristband"]) == 0
    assert main(["set", "catalog:terms.number_carrier.many", "wristbands"]) == 0
    compile_source_tree(root)
    scene = load_document(root / "scenes" / "1C.yaml")
    match = load_document(root / "scenes" / "1C.match.yaml")
    catalog = load_document(root / "catalog.yaml")
    assert resolve_text(scene["reveals"][1]["variants"]["r1"]["says"], catalog) == "one wristband"
    assert resolve_text(match["claims"]["k_sl_1c_b_r1"]["leak_terms"][-1], catalog) == "wristbands in order"
    aliases = catalog["items"]["captive_numbers"]["scoped_aliases"]
    assert any(resolve_text(alias, catalog) == "wristband numbers" for alias in aliases)


def test_bare_term_id_is_refused(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier")
    with pytest.raises(SourceError, match=r"unknown story variable \$number_carrier"):
        compile_source_tree(root)


def test_unknown_term_part_is_refused(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier.few")
    with pytest.raises(SourceError, match=r"unknown story variable \$number_carrier\.few"):
        compile_source_tree(root)


def test_term_id_may_not_repeat_another_variable_id(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    catalog = load_document(root / "catalog.yaml")
    catalog["terms"] = {"designation_group": {"one": "x"}}
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")
    assert any("designation_group" in str(item) and "terms" in str(item) for item in check_source_tree(root))


@pytest.mark.parametrize("part", ["cap", "noun"])
def test_term_part_may_not_use_a_reserved_word(tmp_path: Path, part: str) -> None:
    root = copy_source(tmp_path)
    catalog = load_document(root / "catalog.yaml")
    catalog["terms"] = {"number_carrier": {part: "x"}}
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")
    assert any(
        "reserved" in str(item)
        for item in __import__("storygame.story_source", fromlist=["check_source_tree"]).check_source_tree(root)
    )


def test_terms_are_not_compiled_into_the_package(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier.one")
    dumped = compile_source_tree(root).model_dump()
    assert "number_carrier" not in str(dumped)
    assert "terms" not in dumped


def test_guarded_term_inside_a_term_part_is_still_refused(tmp_path: Path) -> None:
    root = copy_source(tmp_path)
    set_text(root, "blankets in order")
    with pytest.raises(SourceError):
        compile_source_tree(root)
    add_terms(root)
    set_text(root, "$number_carrier.many in order")
    with pytest.raises(SourceError):
        compile_source_tree(root)


def test_names_check_flags_a_literal_name_inside_a_term_part(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copy_source(tmp_path)
    catalog = load_document(root / "catalog.yaml")
    catalog["terms"] = {"friend_label": {"one": sw("$friend.first")}}
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["names", "--check"]) != 0


def test_drop_refuses_a_term_part_in_use(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier.one")
    before = (root / "catalog.yaml").read_bytes()
    monkeypatch.chdir(root)
    assert main(["drop", "catalog:terms.number_carrier.one"]) == 2
    assert "scene:1C.entry" in capsys.readouterr().err
    assert (root / "catalog.yaml").read_bytes() == before


def test_impact_lists_every_record_that_uses_a_term_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy_source(tmp_path)
    add_terms(root)
    set_text(root, "$number_carrier.one")
    monkeypatch.chdir(root)
    assert main(["impact", "catalog:terms.number_carrier.one"]) == 0
    assert "scene:1C.entry" in capsys.readouterr().out


def test_set_creates_a_term_block_and_fmt_stays_clean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copy_source(tmp_path)
    inline_number_carrier(root)
    catalog = load_document(root / "catalog.yaml")
    catalog["terms"].pop("number_carrier")
    (root / "catalog.yaml").write_text(dumps_document(catalog), encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["set", "catalog:terms.number_carrier", "{one: blanket, many: blankets}"]) == 0
    assert main(["show", "catalog:terms.number_carrier.many"]) == 0
    assert "blankets" in capsys.readouterr().out
    assert main(["fmt", "--check"]) == 0
