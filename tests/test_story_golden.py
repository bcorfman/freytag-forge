from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path("data/stories/continuity-initiative")
GOLDEN = Path("tests/golden/continuity_universe.json")


def _story_golden():
    return importlib.import_module("scripts.story_golden")


def test_the_golden_file_matches_the_real_story() -> None:
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    actual = _story_golden().compute(ROOT)

    assert _story_golden().diff(expected, actual) == [], "\n".join(
        [*_story_golden().diff(expected, actual), "refresh with: python scripts/story_golden.py --write"]
    )


def test_the_diff_names_each_changed_key_with_the_golden_and_actual_values() -> None:
    expected = {"changed": 1, "only_golden": "old"}
    actual = {"changed": 2, "only_actual": "new"}

    assert _story_golden().diff(expected, actual) == [
        "changed: golden 1 but the story now has 2",
        "only_actual: golden <missing> but the story now has new",
        "only_golden: golden old but the story now has <missing>",
    ]


def test_check_exits_one_and_prints_the_diff_when_the_golden_is_stale(tmp_path: Path, capsys) -> None:
    golden = tmp_path / "golden.json"
    golden.write_text(
        json.dumps({**_story_golden().compute(ROOT), "story_id": "old", "storylet_count": 70}), encoding="utf-8"
    )

    assert _story_golden().main(["--check", "--golden", str(golden)]) == 1
    assert capsys.readouterr().out == (
        "story_id: golden old but the story now has continuity_initiative\n"
        "storylet_count: golden 70 but the story now has 78\n"
    )


def test_write_then_check_round_trips_and_the_file_ends_with_a_newline(tmp_path: Path, capsys) -> None:
    golden = tmp_path / "golden.json"

    assert _story_golden().main(["--write", "--golden", str(golden)]) == 0
    assert golden.read_bytes().endswith(b"\n")
    expected_text = json.dumps(_story_golden().compute(ROOT), indent=2, sort_keys=True) + "\n"
    assert golden.read_text(encoding="utf-8") == expected_text
    assert capsys.readouterr().out == f"story golden: written {golden}\n"
    assert _story_golden().main(["--check", "--golden", str(golden)]) == 0
    assert capsys.readouterr().out == "story golden: unchanged\n"


def test_the_unique_ids_flag_is_false_when_two_knowledge_entries_share_an_id() -> None:
    package = SimpleNamespace(
        story_id="stub",
        storylets=(),
        knowledge=SimpleNamespace(knowledge=[SimpleNamespace(id="same"), SimpleNamespace(id="same")]),
        knowledge_indexes=SimpleNamespace(scene_to_candidates={"1A": ()}),
    )

    assert _story_golden().compute_from_package(package)["knowledge_entry_ids_unique"] is False


def test_neither_flag_or_both_flags_is_an_argument_error() -> None:
    for arguments in ([], ["--check", "--write"]):
        with pytest.raises(SystemExit) as error:
            _story_golden().main(arguments)
        assert error.value.code == 2


def test_write_creates_the_missing_parent_directory_and_works_when_it_exists(tmp_path: Path, capsys) -> None:
    golden = tmp_path / "new" / "parent" / "golden.json"

    assert _story_golden().main(["--write", "--golden", str(golden)]) == 0
    capsys.readouterr()
    assert _story_golden().main(["--write", "--golden", str(golden)]) == 0
    assert golden.exists()


def test_the_script_entrypoint_runs_the_check() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/story_golden.py", "--check"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout == "story golden: unchanged\n"
