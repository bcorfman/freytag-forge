"""Focused layer-one checks for declarative scene files."""

# NOTE: The contract leaves the exact source-kind enum open; tests use the four kinds present in the source fixtures.

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from storygame.story_source.yamlio import load_document
from tests.story_source.helpers import DELETE, copy_fixture, patch_source, require_story_source


def _only_layer_one(root: Path, name: str) -> None:
    """Assert a mutation produced one located diagnostic of the requested kind."""

    story_source = require_story_source()
    diagnostics = story_source.check_source_tree(root)
    matching = [diagnostic for diagnostic in diagnostics if diagnostic.name == name]
    assert matching
    for diagnostic in matching:
        assert diagnostic.file
        assert diagnostic.address
        assert diagnostic.field
    assert require_story_source().check_source_tree(copy_fixture("mini_ok", root.parent / "clean")) == []


@pytest.mark.parametrize(
    ("address", "replacement", "expected_name"),
    [
        pytest.param(
            "reveals[find_card].done_when",
            "the card is found",
            "L1.unknown_key",
            id="unknown_scene_key",
        ),
        pytest.param("pressure", DELETE, "L1.missing_key", id="missing_scene_key"),
        pytest.param("turns.min", "soon", "L1.type", id="wrong_scene_value_type"),
        pytest.param("freytag_phase", "sideways", "L1.enum", id="wrong_scene_enum"),
        pytest.param(
            "reveals[find_card].storylet_id",
            "storylet-one",
            "L1.id_pattern",
            id="scene_id_pattern",
        ),
    ],
)
def test_scene_address_mutations_produce_one_layer_one_diagnostic(
    tmp_path: Path, address: str, replacement: object, expected_name: str
) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(root, "scenes/1A.yaml", address, replacement)

    _only_layer_one(root, expected_name)


def test_all_true_condition_rejects_false(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root, "scenes/1A.yaml", "entry_additions", [{"when": {"memory_card_recovered": False}, "text": "extra"}]
    )

    _only_layer_one(root, "L1.condition_value")


def test_say_passage_requires_unguarded_default_last(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(
        root,
        "scenes/1A.yaml",
        "beats[patrol_leaves_1a].say",
        [{"when": {"card_challenged": True}, "text": "guarded"}],
    )

    _only_layer_one(root, "L1.passage_list")


def test_claim_keys_require_claim_id(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(root, "scenes/1A.yaml", "reveals[find_card].variants.quiet.claim_id", DELETE)

    _only_layer_one(root, "L1.claim_keys_without_claim")


def test_entry_claim_accepts_shown_once_and_recalled_by(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(root, "scenes/1A.yaml", "entry_claims[k_scene_1a_entry].shown_once", True)
    patch_source(root, "scenes/1A.yaml", "entry_claims[k_scene_1a_entry].recalled_by", ["player"])

    assert require_story_source().check_source_tree(root) == []

    patch_source(root, "scenes/1A.yaml", "entry_claims[k_scene_1a_entry].recalled_by", ["player", 3])
    diagnostics = require_story_source().check_source_tree(root)
    assert len(diagnostics) == 1
    assert diagnostics[0].name == "L1.type"


def test_reveal_claim_rejects_shown_once(tmp_path: Path) -> None:
    root = copy_fixture("mini_ok", tmp_path)
    patch_source(root, "scenes/2C.yaml", "reveals[friend_changes_the_choice].variants.transmit.shown_once", True)

    diagnostics = require_story_source().check_source_tree(root)
    assert len(diagnostics) == 1
    assert diagnostics[0].field == "shown_once"
    assert "k_sl_2c_d_r3" in diagnostics[0].message

    extra_root = copy_fixture("mini_ok", tmp_path / "extra")
    patch_source(
        extra_root,
        "scenes/2C.yaml",
        "reveals[friends_route_arrives].variants.forced_route.extra_claims[k_purge_recovery_ready].recalled_by",
        ["player"],
    )
    extra_diagnostics = require_story_source().check_source_tree(extra_root)
    assert len(extra_diagnostics) == 1
    assert extra_diagnostics[0].field == "recalled_by"
    assert "k_purge_recovery_ready" in extra_diagnostics[0].message


def test_story_cli_sets_shown_once_and_recalled_by(tmp_path: Path) -> None:
    source = Path("data/stories/continuity-initiative/source").resolve()
    root = tmp_path / "source"
    shutil.copytree(source, root)
    command = [
        str(Path.cwd() / ".venv/bin/python"),
        "-m",
        "storygame.story_cli",
        "--story",
        "continuity-initiative",
        "set",
    ]

    first = subprocess.run(
        [*command, "claim:k_scene_1a_entry.shown_once", "true"], cwd=root, check=False, capture_output=True, text=True
    )
    second = subprocess.run(
        [*command, "claim:k_scene_1a_entry.recalled_by", "[lake_photograph]"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )

    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    claim = load_document(root / "scenes/1A.yaml")["entry_claims"][0]
    assert claim["shown_once"] is True
    assert claim["recalled_by"] == ["lake_photograph"]
