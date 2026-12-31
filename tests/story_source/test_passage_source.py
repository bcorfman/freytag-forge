"""Tests for catalog passages across source validation and compilation."""

from __future__ import annotations

from pathlib import Path

from storygame.story_cli import main
from storygame.story_source import check_source_tree
from tests.story_source.helpers import copy_fixture, patch_source


def test_passage_with_when_words_and_cast_placeholders_is_valid_and_compiled(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root,
        "catalog.yaml",
        "passages",
        [
            {
                "id": "arrival_moment",
                "scene_id": "1A",
                "if_command": "reads the card beside $friend.last",
                "when": {"memory_card_recovered": True, "patrol_departed": False},
                "holding": "memory_card",
                "present": "friend",
                "tells": "k_sl_1a_b_r0",
                "sets": "patrol_departed",
                "words": ["$player.first", "$friend.last"],
                "notes": ["$friend.first waits for $player.last."],
            }
        ],
    )

    diagnostics = check_source_tree(root)
    assert not diagnostics

    from storygame.story_source import compile_source_tree

    package = compile_source_tree(root)
    passage = package.world.passages[0]
    assert passage.when == {"memory_card_recovered": True, "patrol_departed": False}
    assert passage.if_command == "reads the card beside Benton"
    assert passage.words == ("Dana", "Benton")
    assert passage.notes == ("Laura waits for Whitfield.",)

    monkeypatch.chdir(root)
    assert main(["names", "--check"]) == 1
    assert "root.passages" not in capsys.readouterr().out
    assert main(["fmt", "--check"]) == 1
    assert "catalog.yaml" not in capsys.readouterr().out
