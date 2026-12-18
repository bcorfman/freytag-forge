from __future__ import annotations

import json
from pathlib import Path

from scripts import story_golden
from storygame.runtime import sync_derived


def _step(name: str, path: Path, content: bytes, calls: list[str] | None = None) -> sync_derived.Step:
    def build(_root: Path) -> dict[Path, bytes]:
        if calls is not None:
            calls.append(name)
        return {path: content}

    return sync_derived.Step(name, build)


def test_sync_writes_changed_outputs_and_reports_unchanged_ones(tmp_path, capsys):
    changed = tmp_path / "changed.txt"
    unchanged = tmp_path / "unchanged.txt"
    changed.write_bytes(b"old")
    unchanged.write_bytes(b"same")

    assert (
        sync_derived.run(
            tmp_path,
            steps=(
                _step("changed", changed, b"new"),
                _step("unchanged", unchanged, b"same"),
            ),
        )
        == 0
    )

    assert capsys.readouterr().out.splitlines() == [
        "changed: wrote 1 file(s)",
        "unchanged: unchanged",
    ]
    assert changed.read_bytes() == b"new"
    assert unchanged.read_bytes() == b"same"


def test_sync_check_mode_writes_nothing_and_exits_1_naming_stale_steps(tmp_path, capsys):
    path = tmp_path / "output.txt"
    path.write_bytes(b"old")

    assert sync_derived.run(tmp_path, check=True, steps=(_step("sample", path, b"new"),)) == 1

    assert capsys.readouterr().out.splitlines() == [f"sample: STALE 1 file(s): {path}"]
    assert path.read_bytes() == b"old"


def test_sync_check_mode_exits_0_when_everything_is_in_sync(tmp_path, capsys):
    path = tmp_path / "output.txt"
    path.write_bytes(b"same")

    assert sync_derived.run(tmp_path, check=True, steps=(_step("sample", path, b"same"),)) == 0
    assert capsys.readouterr().out == "sample: unchanged\n"


def test_sync_stops_at_a_failing_step_and_exits_2_naming_it(tmp_path, capsys):
    calls: list[str] = []

    def fail(_root: Path) -> dict[Path, bytes]:
        calls.append("broken")
        raise ValueError("bad output")

    assert (
        sync_derived.run(
            tmp_path,
            steps=(sync_derived.Step("broken", fail), _step("later", tmp_path / "later", b"never", calls)),
        )
        == 2
    )

    assert calls == ["broken"]
    assert capsys.readouterr().out.splitlines() == ["broken: error: bad output"]


def test_sync_steps_run_in_the_documented_order():
    assert tuple(step.name for step in sync_derived.STEPS) == (
        "story_fmt",
        "story_names",
        "entry_snapshots",
        "schema_hash",
        "story_golden",
        "coverage_ledger",
        "shard_durations",
    )


def test_story_golden_step_writes_the_same_bytes_as_story_golden_write(tmp_path):
    actual = story_golden.compute(Path("data/stories/continuity-initiative"))
    expected = (json.dumps(actual, indent=2, sort_keys=True) + "\n").encode("utf-8")

    output = sync_derived._story_golden(tmp_path)

    assert output == {tmp_path / "tests/golden/continuity_universe.json": expected}
    assert (
        output[tmp_path / "tests/golden/continuity_universe.json"]
        == Path("tests/golden/continuity_universe.json").read_bytes()
    )


def test_sync_check_reports_a_stale_golden_and_writes_nothing(tmp_path, capsys):
    golden = tmp_path / "tests/golden/continuity_universe.json"
    golden.parent.mkdir(parents=True)
    golden.write_text(json.dumps({"storylet_count": 70}), encoding="utf-8")

    story_golden_step = next(step for step in sync_derived.STEPS if step.name == "story_golden")
    assert sync_derived.run(tmp_path, check=True, steps=(story_golden_step,)) == 1

    assert capsys.readouterr().out.startswith("story_golden: STALE 1 file(s): ")
    assert json.loads(golden.read_text(encoding="utf-8"))["storylet_count"] == 70


def test_shard_durations_step_adds_new_files_and_removes_deleted_ones(tmp_path):
    tests_root = tmp_path / "tests"
    tests_root.mkdir()
    (tests_root / "test_new.py").write_text("", encoding="utf-8")
    manifest = tests_root / "shard_durations.json"
    manifest.write_text(
        json.dumps({"version": 1, "files": {"tests/test_deleted.py": 9.0}}),
        encoding="utf-8",
    )

    expected = sync_derived.build_shard_durations(
        tmp_path,
        report_seconds={"tests/test_new.py": 2.345},
    )

    assert json.loads(expected[manifest]) == {
        "version": 1,
        "files": {"tests/test_new.py": 2.35},
    }
