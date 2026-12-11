"""Tests for removing authored YAML mappings from a story source tree."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from storygame.story_cli import main
from storygame.story_source.yamlio import dumps_document, load_document

SOURCE = Path(__file__).resolve().parents[2] / "data/stories/continuity-initiative/source"


def copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def test_drop_new_scene_fact_restores_the_file(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    scene_path = root / "scenes/1A.yaml"
    before = scene_path.read_bytes()
    monkeypatch.chdir(root)

    assert main(["new", "fact", "1A", "drop_fact", "--purpose", "throwaway fact"]) == 0
    after_add = scene_path.read_bytes()
    assert b"drop_fact:" in after_add

    assert main(["drop", "fact:drop_fact"]) == 0
    assert scene_path.read_bytes() == before
    assert "drop_fact" not in load_document(scene_path)["facts"]


def test_drop_match_file_delivery_entry(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    scene_path = root / "scenes/1B.yaml"
    match_path = root / "scenes/1B.match.yaml"
    monkeypatch.chdir(root)

    assert main(["new", "fact", "1B", "drop_delivery", "--purpose", "throwaway delivery"]) == 0
    scene = load_document(scene_path)
    scene["facts"].pop("drop_delivery")
    scene_path.write_text(dumps_document(scene), encoding="utf-8")
    before_match = match_path.read_bytes()
    match = load_document(match_path)
    match["deliveries"]["drop_delivery"] = {"must_convey": [["throwaway delivery"]]}
    match_path.write_text(dumps_document(match), encoding="utf-8")

    assert main(["drop", "delivery:drop_delivery"]) == 0
    assert match_path.read_bytes() == before_match
    assert "drop_delivery" not in load_document(match_path)["deliveries"]


def test_drop_new_delivery_scene_key(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    scene_path = root / "scenes/1C.yaml"
    source_match_path = root / "scenes/1C.match.yaml"
    match_path = root / "scenes/2A.match.yaml"
    monkeypatch.chdir(root)

    assert main(["new", "fact", "1C", "drop_delivery_scene", "--purpose", "throwaway delivery"]) == 0
    source_match = load_document(source_match_path)
    delivery_match = {"must_convey": [["throwaway", "delivery"], ["known", "recognized"]]}
    source_match["deliveries"]["drop_delivery_scene"] = delivery_match
    source_match_path.write_text(dumps_document(source_match), encoding="utf-8")
    match = load_document(match_path)
    match["deliveries"]["drop_delivery_scene"] = delivery_match
    match_path.write_text(dumps_document(match), encoding="utf-8")
    assert (
        main(
            [
                "set",
                "fact:drop_delivery_scene.delivery",
                '{"scene": "2A", "source_kind": "observation", "source_entity": "player", '
                '"fallback_text": "The throwaway delivery is known."}',
            ]
        )
        == 0
    )
    before_drop = load_document(scene_path)
    assert before_drop["facts"]["drop_delivery_scene"]["delivery"]["scene"] == "2A"

    assert main(["drop", "delivery:drop_delivery_scene.scene"]) == 0
    after_drop = load_document(scene_path)
    assert "scene" not in after_drop["facts"]["drop_delivery_scene"]["delivery"]
    before_drop["facts"]["drop_delivery_scene"]["delivery"].pop("scene")
    assert after_drop == before_drop


def test_drop_unknown_address_does_not_change_source(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    before = {path: path.read_bytes() for path in root.rglob("*.yaml")}
    monkeypatch.chdir(root)

    assert main(["drop", "fact:not_a_real_fact"]) == 2
    assert capsys.readouterr().err == "unknown address or missing field: fact:not_a_real_fact\n"
    assert {path: path.read_bytes() for path in root.rglob("*.yaml")} == before


def test_drop_list_item_is_refused_without_changing_source(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    scene_path = root / "scenes/1A.yaml"
    monkeypatch.chdir(root)

    assert main(["new", "beat", "1A", "drop_beat", "--say", "A throwaway beat."]) == 0
    before = scene_path.read_bytes()

    assert main(["drop", "beat:drop_beat"]) == 1
    assert "set --drop" in capsys.readouterr().err
    assert scene_path.read_bytes() == before


def test_drop_invalid_reference_rolls_back_byte_for_byte(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    scene_path = root / "scenes/1A.yaml"
    monkeypatch.chdir(root)

    assert main(["new", "fact", "1A", "drop_referenced", "--purpose", "throwaway fact"]) == 0
    assert main(["set", "beat:player_steadies_1a.when.drop_referenced", "true"]) == 0
    before = {path: path.read_bytes() for path in root.rglob("*.yaml")}

    assert main(["drop", "fact:drop_referenced"]) == 1
    assert capsys.readouterr().err
    assert {path: path.read_bytes() for path in root.rglob("*.yaml")} == before
    assert "drop_referenced" in load_document(scene_path)["facts"]


def test_drop_json_reports_changed_file_and_diff(tmp_path: Path, monkeypatch, capsys) -> None:
    root = copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["new", "fact", "1A", "drop_json", "--purpose", "throwaway fact"]) == 0
    assert main(["--json", "drop", "fact:drop_json"]) == 0
    result = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert result["changed"] == ["scenes/1A.yaml"]
    assert "drop_json" in result["diff"]
    assert "drop_json" not in load_document(root / "scenes/1A.yaml")["facts"]


def test_set_creates_missing_match_claim_key_but_keeps_scene_fallback(tmp_path: Path, monkeypatch) -> None:
    root = copy_source(tmp_path)
    match_path = root / "scenes/1A.match.yaml"
    scene_path = root / "scenes/1A.yaml"
    match = load_document(match_path)
    match["claims"]["k_sl_1a_a_r1"].pop("leak_terms")
    match_path.write_text(dumps_document(match), encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["set", "claim:k_sl_1a_a_r1.leak_terms", '["$friend.lower abduction suspicion"]']) == 0
    updated_match = load_document(match_path)
    assert updated_match["claims"]["k_sl_1a_a_r1"]["leak_terms"] == ["$friend.lower abduction suspicion"]
    assert "leak_terms" not in load_document(scene_path)["reveals"][0]["variants"]["r1"]

    match = load_document(match_path)
    match["claims"].pop("k_scene_1a_entry")
    match_path.write_text(dumps_document(match), encoding="utf-8")
    before = {path: path.read_bytes() for path in root.rglob("*.yaml")}
    assert main(["set", "claim:k_scene_1a_entry.aliases[0]", "scene-only alias"]) == 2
    assert {path: path.read_bytes() for path in root.rglob("*.yaml")} == before
