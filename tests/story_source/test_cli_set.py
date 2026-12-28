"""Tests for the authored-source ``story set`` command."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from storygame.story_cli import main
from storygame.story_source.yamlio import load_document
from tests.story_words import sw

SOURCE = Path(__file__).resolve().parents[2] / "data/stories/continuity-initiative/source"


def _copy_source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(SOURCE, root)
    return root


def test_set_scene_situation_preserves_neighbour_comment(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    scene = root / "scenes/1A.yaml"
    text = scene.read_text(encoding="utf-8")
    scene.write_text(text.replace("\npressure:", "\n# keep this comment\npressure:", 1), encoding="utf-8")
    monkeypatch.chdir(root)

    assert main(["set", "scene:1A.situation", "A changed situation"]) == 0
    assert "# keep this comment" in scene.read_text(encoding="utf-8")
    assert "situation: A changed situation" in scene.read_text(encoding="utf-8")
    assert "--- scenes/1A.yaml" in capsys.readouterr().out
    assert main(["fmt", "--check"]) == 0


def test_set_claim_matcher_add_drop_restores_bytes(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    match = root / "scenes/1A.match.yaml"
    original = match.read_bytes()
    monkeypatch.chdir(root)

    assert main(["set", "claim:k_sl_1a_b_r0.action_evidence[0]", "--add", "probe"]) == 0
    assert main(["set", "claim:k_sl_1a_b_r0.action_evidence[0]", "--drop", "probe"]) == 0
    assert match.read_bytes() == original
    assert main(["fmt", "--check"]) == 0


def test_set_claim_text_and_refuse_frozen_id(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    value = sw("$player.first finds $friend.first's $key_evidence.noun taped beneath the drawer. ") + sw(
        sw("The $key_evidence.noun is taped beneath the $player.initials.upper drawer, $friend.first.")
    )
    assert main(["set", "claim:k_sl_1a_b_r0.text", repr(value)]) == 0
    assert main(["set", "claim:k_sl_1a_b_r0.claim_id", "other"]) == 1
    assert "frozen" in capsys.readouterr().err


def test_set_failed_check_restores_bytes(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    scene = root / "scenes/1A.yaml"
    original = scene.read_bytes()
    monkeypatch.chdir(root)

    assert main(["set", "scene:1A.turns.min", "0"]) == 1
    assert scene.read_bytes() == original
    assert capsys.readouterr().err


def test_set_unknown_address_returns_two(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["set", "claim:not_a_claim.text", "value"]) == 2
    assert "unknown address" in capsys.readouterr().err


def test_set_missing_beat_delivers_preserves_comment_and_formats(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    scene = root / "scenes/2A.yaml"
    text = scene.read_text(encoding="utf-8")
    scene.write_text(
        text.replace(
            "- id: supervisor_impatience_2a\n  at_turn:",
            "- id: supervisor_impatience_2a\n  # keep this comment\n  at_turn:",
            1,
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(root)

    assert main(["set", "beat:supervisor_impatience_2a.delivers", "[k_inspection_window_missed]"]) == 0
    beats = load_document(scene)["beats"]
    beat = next(beat for beat in beats if beat["id"] == "supervisor_impatience_2a")
    assert beat["delivers"] == ["k_inspection_window_missed"]
    assert "# keep this comment" in scene.read_text(encoding="utf-8")
    assert main(["fmt", "--check"]) == 0


def test_set_missing_beat_delivers_rejects_misspelled_key_and_restores_bytes(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    scene = root / "scenes/2A.yaml"
    original = scene.read_bytes()
    monkeypatch.chdir(root)

    assert main(["set", "beat:supervisor_impatience_2a.delivrs", "[k_x]"]) == 1
    assert scene.read_bytes() == original


def test_set_add_missing_beat_delivers_returns_two_and_restores_bytes(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    scene = root / "scenes/2A.yaml"
    original = scene.read_bytes()
    monkeypatch.chdir(root)

    assert main(["set", "beat:supervisor_impatience_2a.delivers", "--add", "k_x"]) == 2
    assert scene.read_bytes() == original
    assert "unknown address" in capsys.readouterr().err


def test_set_missing_field_under_unknown_beat_returns_two(tmp_path: Path, monkeypatch, capsys) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["set", "beat:no_such_beat.delivers", "[k_x]"]) == 2
    assert "unknown address" in capsys.readouterr().err


def test_set_existing_beat_delivers_replacement_still_works(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["set", "beat:inspection_window_2a.delivers", "[k_inspection_window_missed]"]) == 0
    assert main(["set", "beat:inspection_window_2a.delivers", "[k_inspection_window_missed]"]) == 0


def test_set_frozen_beat_id_is_still_refused(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert main(["set", "beat:inspection_window_2a.id", "x"]) == 1


def test_set_connection_field(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    arrival = sw("$player enters the house through the back door.")
    assert main(["set", "connection:house_to_outside.arrival", repr(arrival)]) == 0

    connections = load_document(root / "catalog.yaml")["connections"]
    assert connections["house_to_outside"]["arrival"] == arrival


def test_new_connection(tmp_path: Path, monkeypatch) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                "regional_facility",
                "--to",
                "facility_escape",
                "--arrival",
                sw("$player reaches the Los Angeles surface."),
                "--access-fact",
                "evacuation_route_open",
            ]
        )
        == 0
    )

    connection = load_document(root / "catalog.yaml")["connections"]["test_route"]
    assert connection["access_fact"] == "evacuation_route_open"


@pytest.mark.parametrize(
    ("missing", "expected"),
    [
        ("from", "--from"),
        ("to", "--to"),
        ("arrival", "--arrival"),
    ],
)
def test_new_connection_requires_route_fields(tmp_path: Path, monkeypatch, capsys, missing: str, expected: str) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    arguments = ["new", "connection", "test_route"]
    if missing != "from":
        arguments.extend(["--from", "regional_facility"])
    if missing != "to":
        arguments.extend(["--to", "facility_escape"])
    if missing != "arrival":
        arguments.extend(["--arrival", sw("$player reaches safety.")])

    assert main(arguments) == 2
    assert f"the following arguments are required: {expected}" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("from_place", "to_place"),
    [("unknown_from", "facility_escape"), ("regional_facility", "unknown_to")],
)
def test_new_connection_requires_known_endpoints(
    tmp_path: Path, monkeypatch, capsys, from_place: str, to_place: str
) -> None:
    root = _copy_source(tmp_path)
    monkeypatch.chdir(root)
    before = (root / "catalog.yaml").read_bytes()

    assert (
        main(
            [
                "new",
                "connection",
                "test_route",
                "--from",
                from_place,
                "--to",
                to_place,
                "--arrival",
                sw("$player reaches safety."),
            ]
        )
        == 2
    )
    assert capsys.readouterr().err.strip() == "connection endpoints must be known places"
    assert (root / "catalog.yaml").read_bytes() == before
