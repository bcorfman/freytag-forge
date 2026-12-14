from __future__ import annotations

import shutil
from pathlib import Path

from storygame.story_cli import main
from storygame.story_source import check_source_tree
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.yamlio import load_document

SOURCE = Path(__file__).resolve().parents[2] / "data" / "stories" / "continuity-initiative" / "source"


def copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def clue_args(item: str = "dock_ledger", fact: str = "dock_ledger_read", reveal: str = "sl_1c_j") -> list[str]:
    return [
        "new",
        "clue",
        "1C",
        item,
        "--name",
        "dock ledger",
        "--parent",
        "loading_docks",
        "--placement-text",
        "on a clipboard hooked to the dock wall",
        "--fact",
        fact,
        "--purpose",
        "$player has read the dock ledger.",
        "--reveal",
        reveal,
        "--title",
        "The Dock Ledger",
        "--pressure-role",
        "Show the terminal's own record of the transfers.",
        "--from-outline",
        "1C.1",
        "--window",
        "0/2/4",
        "--intent",
        "Read the dock ledger.",
        "--says",
        "The dock ledger lists tonight's transfer.",
        "--text",
        "The ledger lists tonight's transfer in neat block capitals.",
        "--earn-when",
        "reads the dock ledger",
        "--evidence",
        "read,check,examine",
        "--evidence",
        "ledger,clipboard",
        "--must-convey",
        "ledger",
        "--must-convey",
        "transfer",
        "--available-while",
        "transfer_window_missed=false",
    ]


def source_bytes(root: Path) -> dict[Path, bytes]:
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_new_clue_writes_every_record_in_one_call(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(clue_args()) == 0

    catalog = load_document(root / "catalog.yaml")
    scene = load_document(root / "scenes" / "1C.yaml")
    match = load_document(root / "scenes" / "1C.match.yaml")
    reveal = next(item for item in scene["reveals"] if item["id"] == "sl_1c_j")
    variant = reveal["variants"]["r1"]
    assert catalog["items"]["dock_ledger"]["name"] == "dock ledger"
    assert scene["items"][-1] == "dock_ledger"
    assert scene["items"].count("dock_ledger") == 1
    assert scene["placements"]["dock_ledger"] == {
        "parent": "loading_docks",
        "text": "on a clipboard hooked to the dock wall",
    }
    assert scene["facts"]["dock_ledger_read"]["purpose"] == "$player has read the dock ledger."
    assert reveal["storylet_id"] == "SL-1C-J"
    assert reveal["title"] == "The Dock Ledger"
    assert reveal["guidance"]["window"] == {"earliest_turn": 0, "target_turn": 2, "latest_turn": 4}
    assert reveal["guidance"]["available_while"] == {"transfer_window_missed": False}
    boundaries = next(item for item in scene["reveals"] if item["id"] == "sl_1c_a")["guidance"]["boundaries"]
    assert reveal["guidance"]["boundaries"] == boundaries
    assert variant["realization_id"] == "SL-1C-J-R1"
    assert variant["commits"] == {"dock_ledger_read": True}
    assert variant["claim_id"] == "k_sl_1c_j_r1"
    assert variant["says"] == "The dock ledger lists tonight's transfer."
    assert variant["text"] == "The ledger lists tonight's transfer in neat block capitals."
    assert variant["earn_when"] == "reads the dock ledger"
    assert variant["when"] == {"transfer_window_missed": False}
    assert variant["entities"] == ["player", "dock_ledger"]
    assert variant["reach"] == ["dock_ledger"]
    assert match["claims"]["k_sl_1c_j_r1"] == {
        "aliases": ["The dock ledger lists tonight's transfer."],
        "action_evidence": [["read", "check", "examine"], ["ledger", "clipboard"]],
        "must_convey": [["ledger"], ["transfer"]],
    }
    assert scene["order"]["knowledge"][-1] == "k_sl_1c_j_r1"
    monkeypatch.chdir(root)
    assert main(["fmt", "--check"]) == 0
    assert check_source_tree(root) == []


def test_new_clue_compiles_and_is_offered_on_its_condition(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    before = compile_source_tree(root)
    old_ids = [item.id for item in before.knowledge.knowledge if item.available_in_scenes == ("1C",)]
    monkeypatch.chdir(root)
    assert main(clue_args()) == 0
    after = compile_source_tree(root)
    knowledge = [item for item in after.knowledge.knowledge if item.available_in_scenes == ("1C",)]
    assert [item.id for item in knowledge] == [*old_ids, "k_sl_1c_j_r1"]
    added = knowledge[-1]
    assert added.earn_when == "reads the dock ledger"
    assert "1C" in added.available_in_scenes


def test_new_clue_refuses_an_existing_item_id_and_changes_nothing(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    before = source_bytes(root)
    monkeypatch.chdir(root)
    assert main(clue_args("water_pallets")) == 1
    assert source_bytes(root) == before


def test_new_clue_refuses_an_existing_fact_or_reveal_id_and_changes_nothing(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    before = source_bytes(root)
    monkeypatch.chdir(root)
    assert main(clue_args(fact="dock_water_matched")) == 1
    assert source_bytes(root) == before
    assert main(clue_args("fresh_ledger", reveal="sl_1c_e")) == 1
    assert source_bytes(root) == before


def test_new_clue_refuses_a_bad_window(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    before = source_bytes(root)
    monkeypatch.chdir(root)
    args = clue_args()
    args[args.index("0/2/4")] = "4/2/1"
    assert main(args) == 2
    assert source_bytes(root) == before


def test_new_clue_refuses_a_reveal_id_outside_the_scene_pattern(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    before = source_bytes(root)
    monkeypatch.chdir(root)
    assert main(clue_args(reveal="sl_2a_j")) == 2
    assert source_bytes(root) == before


def test_new_clue_without_aliases_uses_the_says_text_as_its_alias(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)
    assert main(clue_args("dock_board", "dock_board_read", "sl_1c_k")) == 0
    match = load_document(root / "scenes" / "1C.match.yaml")
    assert match["claims"]["k_sl_1c_k_r1"]["aliases"] == ["The dock ledger lists tonight's transfer."]

    args = clue_args("dock_board_alias", "dock_board_alias_read", "sl_1c_l")
    args.extend(["--alias", "the clipboard"])
    assert main(args) == 0
    match = load_document(root / "scenes" / "1C.match.yaml")
    assert match["claims"]["k_sl_1c_l_r1"]["aliases"] == ["the clipboard"]
