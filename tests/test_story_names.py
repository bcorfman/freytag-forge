from __future__ import annotations

import re
import shutil
from pathlib import Path

from storygame.story_cli import main
from storygame.story_package.loader import _compile_knowledge_indexes
from storygame.story_package.models import KnowledgeCatalog, Npc, WorldSource
from storygame.story_source.reader import read_source_tree
from tests.story_words import sw


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    root.mkdir()
    (root / "catalog.yaml").write_text(
        sw("""schema: 1
places: {}
characters:
  friend:
    name: $friend.full
    aliases:
    - $friend.first
    nickname: $friend.nickname
groups: {}
items: {}
kinds: {}
connections: {}
protected_knowledge: []
disclosure_guards: {}
unplaced_facts: {}
"""),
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
        sw("$friend.first|$friend.full|$friend.first|$friend.last|$friend.nickname|$friend.first.lower|$friend.first.")
    )


def test_unknown_variable_reports_file_and_variable(tmp_path: Path):
    root = _tree(tmp_path)
    (root / "scene.yaml").write_text("text: '$missing.first'\n", encoding="utf-8")
    _, diagnostics = read_source_tree(root)
    assert diagnostics and diagnostics[0].file == "scene.yaml"
    assert "$missing.first" in diagnostics[0].message


def test_mistyped_capital_variables_are_build_errors(tmp_path: Path):
    root = _tree(tmp_path)
    scene = root / "scene.yaml"
    scene.write_text("text: '$Player'\n", encoding="utf-8")

    _, diagnostics = read_source_tree(root)

    assert diagnostics
    assert diagnostics[0].file == "scene.yaml"
    assert "$Player" in diagnostics[0].message

    scene.write_text("text: '$key_evidence.Noun'\n", encoding="utf-8")
    _, diagnostics = read_source_tree(root)
    assert "$key_evidence.Noun" in diagnostics[0].message


def test_names_convert_exact_item_and_program_spelling_without_case_suffix(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace(
            "items: {}",
            "items:\n  card:\n    name: $card.noun\n    noun: Memory Card\n    plural: Memory Cards\n"
            "names:\n  secret_system:\n    name: Argus",
        )
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    scene = root / "scene.yaml"
    scene.write_text("text: |\n  Memory Card\n  Memory Cards\n  Argus\n", encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["names", "--convert"]) == 0

    converted = scene.read_text(encoding="utf-8")
    assert "$card.noun\\n" in converted
    assert "$card.plural\\n" in converted
    assert "$secret_system\\n" in converted


def test_names_convert_case_variants_keep_case_suffixes(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace(
            "items: {}",
            "items:\n  card:\n    name: $card.noun\n    noun: Memory Card\nnames:\n  secret_system:\n    name: Argus",
        )
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    scene = root / "scene.yaml"
    scene.write_text("text: |\n  memory card\n  ARGUS\n", encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["names", "--convert"]) == 0

    converted = scene.read_text(encoding="utf-8")
    assert "$card.noun.lower\\n" in converted
    assert "$secret_system.upper\\n" in converted


def test_names_check_fails_for_typed_name_and_real_story_passes(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    (root / "scene.yaml").write_text(sw("text: $friend.first\n"), encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["names", "--check"]) == 1
    monkeypatch.chdir(Path(__file__).parents[1])
    assert main(["names", "--check"]) == 0


def test_names_convert_is_idempotent(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    scene = root / "scene.yaml"
    scene.write_text(sw("text: $friend.first $friend.last\n"), encoding="utf-8")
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
    match.write_text(
        sw("claims:\n  clue:\n    action_evidence:\n      - from:\n          - $friend.first\n"), encoding="utf-8"
    )
    monkeypatch.chdir(root)

    assert main(["names", "--convert"]) == 0
    converted = match.read_text(encoding="utf-8")
    assert sw("$friend.first") in converted
    assert "$friend" not in converted


def test_rename_rewrites_all_entity_variables(tmp_path: Path, monkeypatch):
    source = Path(__file__).parents[1] / "data/stories/continuity-initiative"
    copy = tmp_path / "story"
    shutil.copytree(source, copy)
    monkeypatch.chdir(copy / "source")
    assert main(["rename", "entity:neighbor", "neighbor_two"]) == 0
    text = "\n".join(path.read_text(encoding="utf-8") for path in (copy / "source").rglob("*.yaml"))
    assert not re.search(r"\$neighbor(?:\.|$|[^_a-z0-9])", text)


def test_item_forms_and_own_name_resolve(tmp_path: Path):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace(
            "items: {}",
            "items:\n  card:\n    name: $friend's $card.noun\n    noun: memory card\n    plural: memory cards",
        )
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.yaml").write_text(
        "text: '$card|$card.noun|$card.plural|$card.noun.a|$card.noun.a.cap|"
        "$card.plural.cap|$card.noun.title|$card.noun.upper'\n",
        encoding="utf-8",
    )
    tree, diagnostics = read_source_tree(root)
    assert not diagnostics
    assert tree.files["scene.yaml"]["text"] == (
        sw(
            "$friend.first's memory card|memory card|memory cards|a memory card|A memory card|"
            "Memory cards|Memory Card|MEMORY CARD"
        )
    )


def test_names_entry_forms_resolve(tmp_path: Path):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace("items: {}", "items: {}\nnames:\n  secret_channel:\n    name: JANUS")
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.yaml").write_text(
        "text: '$secret_channel|$secret_channel.lower|$secret_channel.cap|$secret_channel.title'\n", encoding="utf-8"
    )
    tree, diagnostics = read_source_tree(root)
    assert not diagnostics
    assert tree.files["scene.yaml"]["text"] == "JANUS|janus|JANUS|Janus"


def test_protected_terms_use_name_for_multiword_catalog_id() -> None:
    world = WorldSource(
        story_id="demo",
        protagonist_id="player",
        locations=(),
        npcs=(),
        items=(),
        names={"secret_system": "JANUS"},
        protected_knowledge=("secret_system_phase_two",),
    )
    indexes = _compile_knowledge_indexes(KnowledgeCatalog.model_construct(knowledge=()), world)

    assert "janus phase two" in indexes.protected_terms
    assert "secret system phase two" not in indexes.protected_terms


def test_protected_terms_still_use_entity_alias_prefix() -> None:
    world = WorldSource(
        story_id="demo",
        protagonist_id="player",
        locations=(),
        npcs=(Npc(id="theorist", name="The Theorist", aliases=("Dr. Vale",)),),
        items=(),
        protected_knowledge=("theorist_private_history",),
    )
    indexes = _compile_knowledge_indexes(KnowledgeCatalog.model_construct(knowledge=()), world)

    assert "dr. vale private history" in indexes.protected_terms


def test_variable_cycle_and_unknown_form_are_build_errors(tmp_path: Path):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace("items: {}", "items:\n  card:\n    name: $card.noun\n    noun: $card.plural\n    plural: $card.noun")
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.yaml").write_text("text: '$card.noun'\n", encoding="utf-8")
    _, diagnostics = read_source_tree(root)
    assert diagnostics
    assert diagnostics[0].file == "catalog.yaml"
    assert any(item in diagnostics[0].message for item in ("recursion", "$card.noun", "$card.plural"))


def test_unknown_item_form_is_a_build_error(tmp_path: Path):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace("items: {}", "items:\n  card:\n    name: memory card\n    noun: memory card")
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.yaml").write_text("text: '$card.unknown'\n", encoding="utf-8")
    _, diagnostics = read_source_tree(root)
    assert diagnostics and diagnostics[0].file == "scene.yaml"
    assert "$card.unknown" in diagnostics[0].message


def test_names_convert_items_articles_plural_and_hyphenated_prose(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace(
            "items: {}",
            "items:\n  card:\n    name: memory card\n    noun: memory card\n    plural: memory cards\n"
            "names:\n  secret_system:\n    name: JANUS",
        )
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    scene = root / "scene.yaml"
    scene.write_text("text: |\n  a memory card\n  memory cards\n  JANUS-developer\n  janus_known\n", encoding="utf-8")
    monkeypatch.chdir(root)
    assert main(["names", "--convert"]) == 0
    converted = scene.read_text(encoding="utf-8")
    assert "$card.noun.a" in converted
    assert "$card.plural" in converted
    assert "$secret_system-developer" in converted
    assert "janus_known" in converted


def test_rename_rewrites_item_variables_in_from_lists(tmp_path: Path, monkeypatch):
    root = _tree(tmp_path)
    catalog = (
        (root / "catalog.yaml")
        .read_text(encoding="utf-8")
        .replace("items: {}", "items:\n  card:\n    name: $card.noun\n    noun: memory card")
    )
    (root / "catalog.yaml").write_text(catalog, encoding="utf-8")
    (root / "scene.match.yaml").write_text(
        "schema: 1\nscene: 1A\nclaims:\n  clue:\n    aliases:\n    - $card.noun\n"
        "    action_evidence:\n    - from:\n      - $card.noun\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr("storygame.story_cmds.cmd_rename._diagnostics", lambda _root: [])
    assert main(["rename", "entity:card", "evidence_card"]) == 0
    text = "\n".join(path.read_text(encoding="utf-8") for path in root.glob("*.yaml"))
    assert "$card" not in text
    assert "$evidence_card.noun" in text
