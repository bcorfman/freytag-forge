from __future__ import annotations

import hashlib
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
        "frozen_requests",
        "frozen_hashes",
        "proof_records",
        "schema_hash",
        "story_golden",
        "coverage_ledger",
        "shard_durations",
    )


def test_sync_never_touches_the_matcher_hash(tmp_path):
    frozen = tmp_path / "frozen-sha256.json"
    original = {
        ".plans/new-game-plan/step4-run/dry/c/payloads.jsonl": "matcher",
        ".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl": "old-m6",
        ".plans/new-game-plan/step4-run/dry/m7/payloads.jsonl": "old-m7",
        ".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl": "record",
        ".plans/new-game-plan/step4-run/dry/payloads.jsonl": "old-s",
    }
    frozen.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
    outputs = {
        tmp_path / "dry" / "payloads.jsonl": b"s",
        tmp_path / "dry" / "m6" / "payloads.jsonl": b"m6",
        tmp_path / "dry" / "m7" / "payloads.jsonl": b"m7",
    }

    sync_derived.write_frozen_hashes(frozen, outputs)

    value = json.loads(frozen.read_text(encoding="utf-8"))
    assert value[".plans/new-game-plan/step4-run/dry/c/payloads.jsonl"] == "matcher"
    assert value[".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl"] == "record"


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


def test_proof_records_step_passes_when_every_record_matches_its_pinned_hash(tmp_path, monkeypatch, capsys):
    path = ".plans/x/payloads.jsonl"
    record = tmp_path / path
    record.parent.mkdir(parents=True)
    record.write_bytes(b"record")
    frozen = tmp_path / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    frozen.parent.mkdir(parents=True)
    frozen.write_text(json.dumps({path: hashlib.sha256(b"record").hexdigest()}), encoding="utf-8")
    monkeypatch.setattr(sync_derived, "PROOF_RECORDS", (path,))

    proof_records_step = next(step for step in sync_derived.STEPS if step.name == "proof_records")
    assert sync_derived.run(tmp_path, check=True, steps=(proof_records_step,)) == 0
    assert capsys.readouterr().out == "proof_records: unchanged\n"


def test_proof_records_step_fails_and_names_the_changed_record(tmp_path, monkeypatch, capsys):
    path = ".plans/x/payloads.jsonl"
    record = tmp_path / path
    record.parent.mkdir(parents=True)
    record.write_bytes(b"record")
    frozen = tmp_path / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    frozen.parent.mkdir(parents=True)
    frozen.write_text(json.dumps({path: hashlib.sha256(b"other").hexdigest()}), encoding="utf-8")
    monkeypatch.setattr(sync_derived, "PROOF_RECORDS", (path,))

    proof_records_step = next(step for step in sync_derived.STEPS if step.name == "proof_records")
    assert sync_derived.run(tmp_path, check=True, steps=(proof_records_step,)) == 2
    assert capsys.readouterr().out == (
        "proof_records: error: proof record changed: .plans/x/payloads.jsonl; proof records are never rebuilt\n"
    )
    assert record.read_bytes() == b"record"


def test_proof_records_step_fails_when_a_record_is_not_pinned(tmp_path, monkeypatch, capsys):
    path = ".plans/x/payloads.jsonl"
    record = tmp_path / path
    record.parent.mkdir(parents=True)
    record.write_bytes(b"record")
    frozen = tmp_path / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    frozen.parent.mkdir(parents=True)
    frozen.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sync_derived, "PROOF_RECORDS", (path,))

    proof_records_step = next(step for step in sync_derived.STEPS if step.name == "proof_records")
    assert sync_derived.run(tmp_path, check=True, steps=(proof_records_step,)) == 2
    assert "proof record is not pinned: .plans/x/payloads.jsonl" in capsys.readouterr().out


def test_every_proof_record_is_pinned_in_frozen_sha256():
    expected = (
        ".plans/new-game-plan/step4-run/dry/m6-cuemove/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-1c/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-1cb/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-1cc/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-lighthouse/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-nudge/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfa/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfb/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfc/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfd/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfg/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfh/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfi/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfj/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfk/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfl/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfm/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfn/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfo/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfp/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfq/payloads.jsonl",
        ".plans/new-game-plan/step4-run/dry/m7-sfr/payloads.jsonl",
    )
    frozen = json.loads(Path(".plans/new-game-plan/step4-run/frozen-sha256.json").read_text(encoding="utf-8"))

    assert expected == sync_derived.PROOF_RECORDS
    for path in expected:
        assert frozen[path] == hashlib.sha256(Path(path).read_bytes()).hexdigest()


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
