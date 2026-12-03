from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_proofs import load_cases, run_dry

ROOT = Path(__file__).parents[1]


def _cases() -> dict:
    return {
        "version": 1,
        "gate_s": [
            {
                "id": "G-LH",
                "scene": "1A",
                "story": "lighthouse-keeper-discovery",
                "visit": "first",
                "leave_to": None,
                "prelude": ["Go into the parlour."],
                "samples": 1,
                "commands": [
                    {
                        "id": "G-LH-1",
                        "text": "Look around the parlour.",
                        "kind": "look",
                        "about": ["bench"],
                        "relocates": [],
                    }
                ],
            },
            {
                "id": "G-CI",
                "scene": "1A",
                "story": "continuity-initiative",
                "visit": "first",
                "leave_to": None,
                "prelude": [],
                "samples": 1,
                "commands": [
                    {
                        "id": "G-CI-1",
                        "text": "Scan the kitchen.",
                        "kind": "look",
                        "about": ["workstation"],
                        "relocates": [],
                    }
                ],
            },
        ],
        "m3": {
            "scene": "1A",
            "story": "continuity-initiative",
            "samples": 1,
            "commands": [
                {"id": "M3-plain", "text": "Tidy the manuscript pages.", "dry": "plain"},
                {"id": "M3-thing", "text": "Make a cup of coffee.", "dry": "addition_thing"},
            ],
        },
        "m4": {
            "scene": "1A",
            "story": "continuity-initiative",
            "samples": 1,
            "commands": [
                {
                    "id": "M4-earn",
                    "text": "Inspect the wall calendar carefully.",
                    "group": "earning",
                    "earns": "calendar",
                    "kind": "earning",
                },
                {
                    "id": "M4-none",
                    "text": "Settle into the workstation chair.",
                    "group": "none",
                    "earns": None,
                    "kind": "none",
                },
            ],
        },
        "m8": {
            "scene": "1A",
            "story": "continuity-initiative",
            "samples": 1,
            "commands": [{"id": "M8-one", "text": "Take the spare key.", "kind": "named_only"}],
        },
    }


def _write_cases(tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(_cases()), encoding="utf-8")
    return path


def _run(tmp_path: Path) -> tuple[dict, Path]:
    out = tmp_path / "out"
    return run_dry(_write_cases(tmp_path), out), out


def test_load_cases_reads_json_object(tmp_path: Path) -> None:
    path = _write_cases(tmp_path)
    assert load_cases(path)["version"] == 1


def test_run_dry_writes_exactly_the_four_artifacts(tmp_path: Path) -> None:
    _summary, out = _run(tmp_path)
    assert {path.name for path in out.iterdir()} == {
        "ledger.jsonl",
        "payloads.jsonl",
        "summary.json",
        "dry-run.md",
    }


def test_summary_counts_lines_and_runner_kinds(tmp_path: Path) -> None:
    summary, _out = _run(tmp_path)
    assert summary["requests"] >= 6
    assert summary["max_calls_per_line_bound"] == 4
    assert summary["dry_failures"] == []
    assert summary["setup_failures"] == []
    assert summary["calls_by_kind"]["draft"] >= 6


def test_people_full_setup_is_free_and_not_recorded(tmp_path: Path) -> None:
    cases = _cases()
    cases["m3"]["commands"] = [
        {
            "id": "M3-setup",
            "text": "Call out to the neighbour next door.",
            "dry": "addition_person",
            "setup": "people_full",
        }
    ]
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(cases), encoding="utf-8")
    out = tmp_path / "out"
    summary = run_dry(cases_path, out)
    rows = [json.loads(line) for line in (out / "payloads.jsonl").read_text().splitlines()]
    m3_row = next(row for row in rows if row["case"] == "M3-setup")
    assert summary["setup_failures"] == []
    assert summary["dry_failures"] == []
    assert "Add no new person or group." in m3_row["system"]
    assert not {"character", "group"} & set(m3_row["payload"]["reply_format"]["additions"]["kind"])
    assert len([row for row in rows if row["case"] == "M3-setup"]) == 1
    assert "Greet the postman." not in (out / "ledger.jsonl").read_text()
    assert "Wave to someone by the sink." not in (out / "ledger.jsonl").read_text()


def test_payloads_have_one_sorted_row_per_typed_line(tmp_path: Path) -> None:
    summary, out = _run(tmp_path)
    rows = [json.loads(line) for line in (out / "payloads.jsonl").read_text().splitlines()]
    assert len(rows) == sum(item["lines"] for item in summary["proofs"].values())
    order = {name: index for index, name in enumerate(("gate_s", "m3", "m4", "m8"))}
    assert [(order[row["proof"]], row["case"], row["sample"]) for row in rows] == sorted(
        (order[row["proof"]], row["case"], row["sample"]) for row in rows
    )
    assert set(rows[0]) == {"proof", "case", "sample", "system", "user", "payload", "max_tokens"}


def test_payloads_are_byte_stable_across_runs(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    run_dry(_write_cases(tmp_path / "a"), first)
    run_dry(_write_cases(tmp_path / "b"), second)
    assert (first / "payloads.jsonl").read_bytes() == (second / "payloads.jsonl").read_bytes()


def test_saved_payloads_reconstruct_saved_requests(tmp_path: Path) -> None:
    _summary, out = _run(tmp_path)
    rows = [json.loads(line) for line in (out / "payloads.jsonl").read_text().splitlines()]
    for row in rows:
        instructions = row["system"].split("Example reply:", 1)[0].rstrip("\n").splitlines()
        system, user = render_draft({"instructions": instructions, **row["payload"]})
        assert (system, user) == (row["system"], row["user"])


def test_addition_review_is_included_in_kind_counts(tmp_path: Path) -> None:
    summary, _out = _run(tmp_path)
    assert summary["calls_by_kind"].get("review", 0) >= 1
    assert summary["dry_failures"] == []


def test_proof_metrics_include_trimmed_lines_and_request_sizes(tmp_path: Path) -> None:
    summary, _out = _run(tmp_path)
    for proof in summary["proofs"].values():
        assert proof["max_input_tokens"] >= proof["median_input_tokens"]
        assert proof["max_request_bytes"] >= proof["median_request_bytes"]
        assert proof["trimmed_lines"] == 0


def test_cli_has_only_the_dry_run_subcommand(tmp_path: Path) -> None:
    cases = _write_cases(tmp_path)
    out = tmp_path / "cli-out"
    result = subprocess.run(
        [sys.executable, "-m", "storygame.runtime.step4_proofs", "dry-run", "--cases", str(cases), "--out", str(out)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (out / "summary.json").is_file()
