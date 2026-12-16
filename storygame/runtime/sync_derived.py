"""Rebuild and check the repository's deterministic derived artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from scripts import story_golden

ROOT = Path(__file__).resolve().parents[2]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
RUN_ROOT = ROOT / ".plans/new-game-plan/step4-run"
FROZEN_HASHES = RUN_ROOT / "frozen-sha256.json"
SCHEMA_TEST = ROOT / "tests/test_package_view_scope.py"
PROOF_RECORDS = (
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


@dataclass(frozen=True)
class Step:
    name: str
    build: Callable[[Path], Mapping[Path, bytes]]


def _check_story_command(command: tuple[str, ...]) -> None:
    result = subprocess.run([sys.executable, *command], cwd=ROOT, check=False, capture_output=True, text=True)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"fix the story first ({' '.join(command)}): {detail}")


def _story_fmt(_root: Path) -> Mapping[Path, bytes]:
    _check_story_command(("-m", "storygame.story_cli", "--story", "continuity-initiative", "fmt", "--check"))
    return {}


def _story_names(_root: Path) -> Mapping[Path, bytes]:
    _check_story_command(("-m", "storygame.story_cli", "--story", "continuity-initiative", "names", "--check"))
    return {}


def _files(directory: Path) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in directory.rglob("*") if path.is_file()}


def _entry_snapshots(root: Path) -> Mapping[Path, bytes]:
    from storygame.runtime.entry_snapshots import write_entry_snapshots

    with tempfile.TemporaryDirectory(prefix="sync-entry-", dir="/tmp") as temporary:
        staged_story = Path(temporary) / "story"
        shutil.copytree(STORY_ROOT, staged_story)
        write_entry_snapshots(staged_story)
        return {
            root / "data/stories/continuity-initiative/entry" / path.relative_to(staged_story / "entry"): data
            for path, data in _files(staged_story / "entry").items()
        }


def _dry_run(root: Path, module: str, cases: str, *, destination: str) -> dict[Path, bytes]:
    from storygame.runtime import step4_cues, step4_proofs

    with tempfile.TemporaryDirectory(prefix="sync-dry-", dir="/tmp") as temporary:
        staged = Path(temporary) / "out"
        runner = step4_cues.run_dry if module.endswith("step4_cues") else step4_proofs.run_dry
        runner(RUN_ROOT / cases, staged)
        target = root / destination
        return {
            target / path.relative_to(staged): data
            for path, data in _files(staged).items()
            if path.name != "ledger.jsonl"
        }


def _frozen_requests(root: Path) -> Mapping[Path, bytes]:
    outputs: dict[Path, bytes] = {}
    outputs.update(
        _dry_run(
            root,
            "storygame.runtime.step4_proofs",
            "cases.json",
            destination=".plans/new-game-plan/step4-run/dry",
        )
    )
    outputs.update(
        _dry_run(
            root,
            "storygame.runtime.step4_cues",
            "cases-m6.json",
            destination=".plans/new-game-plan/step4-run/dry/m6",
        )
    )
    outputs.update(
        _dry_run(
            root,
            "storygame.runtime.step4_cues",
            "cases-m7.json",
            destination=".plans/new-game-plan/step4-run/dry/m7",
        )
    )
    return outputs


def write_frozen_hashes(path: Path, payloads: Mapping[Path, bytes]) -> bytes:
    value = json.loads(path.read_text(encoding="utf-8"))
    destinations = {
        "dry/payloads.jsonl": ".plans/new-game-plan/step4-run/dry/payloads.jsonl",
        "dry/m6/payloads.jsonl": ".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl",
        "dry/m7/payloads.jsonl": ".plans/new-game-plan/step4-run/dry/m7/payloads.jsonl",
    }
    for suffix, key in destinations.items():
        matching = next((data for target, data in payloads.items() if target.as_posix().endswith(suffix)), None)
        if matching is None:
            raise ValueError(f"missing frozen payload {suffix}")
        value[key] = hashlib.sha256(matching).hexdigest()
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _frozen_hashes(root: Path) -> Mapping[Path, bytes]:
    payloads = _frozen_requests(root)
    frozen_path = root / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    return {frozen_path: write_frozen_hashes(frozen_path, payloads)}


def _proof_records(root: Path) -> Mapping[Path, bytes]:
    frozen_path = root / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
    records = {}
    for path in PROOF_RECORDS:
        if path not in frozen:
            raise RuntimeError(f"proof record is not pinned: {path}")
        record_path = root / path
        record = record_path.read_bytes()
        if hashlib.sha256(record).hexdigest() != frozen[path]:
            raise RuntimeError(f"proof record changed: {path}; proof records are never rebuilt")
        records[record_path] = record
    return records


def _story_golden(root: Path) -> Mapping[Path, bytes]:
    return {root / "tests/golden/continuity_universe.json": story_golden.golden_bytes(STORY_ROOT)}


def _schema_hash(root: Path) -> Mapping[Path, bytes]:
    from copy import deepcopy

    from storygame.story_package.loader import load_story_package
    from storygame.story_package.world_schema import world_source_schema_data
    from tests.test_package_view_scope import _schema_hash as test_schema_hash

    package = load_story_package(STORY_ROOT)
    schema_data = deepcopy(world_source_schema_data(package.world))
    schema_data["entities"] = [item for item in schema_data["entities"] if item["id"] != "truck_center_console"]
    next(item for item in schema_data["entities"] if item["id"] == "truck_passenger_seat").pop("contents_complete")
    next(item for item in schema_data["entities"] if item["id"] == "park_bench").pop("positions")
    expected = test_schema_hash(package, schema_data)
    text = SCHEMA_TEST.read_text(encoding="utf-8")
    updated, count = re.subn(r'EXPECTED_SCHEMA_HASH = "[0-9a-f]+"', f'EXPECTED_SCHEMA_HASH = "{expected}"', text)
    if count != 1:
        raise ValueError("could not locate EXPECTED_SCHEMA_HASH")
    return {root / "tests/test_package_view_scope.py": updated.encode("utf-8")}


def _coverage_ledger(root: Path) -> Mapping[Path, bytes]:
    from scripts.qualification import coverage_ledger

    with tempfile.TemporaryDirectory(prefix="sync-ledger-", dir="/tmp") as temporary:
        staged = Path(temporary) / "coverage-ledger.md"
        if coverage_ledger.main(["--write", str(staged)]) != 0:
            raise RuntimeError("coverage ledger contains unaccounted items")
        return {root / ".plans/qualification/coverage-ledger.md": staged.read_bytes()}


def build_shard_durations(root: Path, report_seconds: Mapping[str, float] | None = None) -> Mapping[Path, bytes]:
    from scripts import regen_shard_durations as regen

    manifest = root / "tests/shard_durations.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    existing = {str(name): float(seconds) for name, seconds in payload["files"].items()}
    present = regen.test_files(root)
    reports = report_seconds or {}
    files = {name: seconds for name, seconds in existing.items() if name in present}
    files.update({name: round(float(reports[name]), 2) for name in sorted(present - set(existing)) if name in reports})
    output = {"version": payload["version"], "files": files}
    return {manifest: (json.dumps(output, indent=2) + "\n").encode("utf-8")}


def _shard_durations(root: Path) -> Mapping[Path, bytes]:
    from scripts import regen_shard_durations as regen

    with tempfile.TemporaryDirectory(prefix="sync-durations-", dir="/tmp") as temporary:
        staged = Path(temporary) / "shard_durations.json"
        shutil.copy2(root / "tests/shard_durations.json", staged)
        status = regen.main(["--missing-only"], durations_path=staged)
        if status:
            raise RuntimeError(f"shard duration regeneration exited with status {status}")
        existing = regen.load_payload(root / "tests/shard_durations.json")
        staged_values = regen.load_payload(staged)
        reports = {name: value for name, value in staged_values.items() if name not in existing}
        return build_shard_durations(root, reports)


STEPS = (
    Step("story_fmt", _story_fmt),
    Step("story_names", _story_names),
    Step("entry_snapshots", _entry_snapshots),
    Step("frozen_requests", _frozen_requests),
    Step("frozen_hashes", _frozen_hashes),
    Step("proof_records", _proof_records),
    Step("schema_hash", _schema_hash),
    Step("story_golden", _story_golden),
    Step("coverage_ledger", _coverage_ledger),
    Step("shard_durations", _shard_durations),
)


def run(root: Path = ROOT, *, check: bool = False, steps: tuple[Step, ...] = STEPS) -> int:
    stale_any = False
    for step in steps:
        try:
            expected = {path if path.is_absolute() else root / path: data for path, data in step.build(root).items()}
            stale = [path for path, data in expected.items() if not path.is_file() or path.read_bytes() != data]
            if not stale:
                print(f"{step.name}: unchanged")
                continue
            stale_any = True
            if check:
                print(f"{step.name}: STALE {len(stale)} file(s): {', '.join(str(path) for path in stale)}")
                continue
            for path in stale:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(expected[path])
            print(f"{step.name}: wrote {len(stale)} file(s)")
        except Exception as error:
            print(f"{step.name}: error: {error}")
            return 2
    return 1 if check and stale_any else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    return run(check=parser.parse_args(argv).check)


if __name__ == "__main__":
    raise SystemExit(main())
