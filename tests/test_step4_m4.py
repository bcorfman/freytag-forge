from __future__ import annotations

import json
import subprocess
from pathlib import Path

from storygame.runtime.draft_wire import request_data
from storygame.runtime.step4_m4 import score_m4

ROOT = Path(__file__).parents[1]
CASES = ROOT / ".plans/new-game-plan/step4-run/cases.json"
PAYLOADS = ROOT / ".plans/new-game-plan/step4-run/dry/payloads.jsonl"


def _inputs() -> tuple[dict, dict[tuple[str, int], dict]]:
    cases = json.loads(CASES.read_text(encoding="utf-8"))["m4"]
    payloads = {}
    for line in PAYLOADS.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("proof") == "m4":
            payloads[(row["case"], int(row["sample"]))] = row
    return cases, payloads


def _line(case: str, sample: int, *, requested: str | None = None, granted: bool = False) -> dict:
    discovery = {"requested": requested, "granted": granted, "verdict": "yes"} if requested else None
    return {
        "proof": "m4",
        "case": case,
        "sample": sample,
        "records": [{"discovery": discovery}, {"discovery": discovery}],
    }


def _write_lines(
    path: Path,
    cases: dict,
    payloads: dict[tuple[str, int], dict],
    *,
    wrong: set[tuple[str, int]] | None = None,
    missing: set[tuple[str, int]] | None = None,
    none_asked: set[tuple[str, int]] | None = None,
    near_granted: set[tuple[str, int]] | None = None,
) -> None:
    wrong = wrong or set()
    missing = missing or set()
    none_asked = none_asked or set()
    near_granted = near_granted or set()
    rows = []
    for command in cases["commands"]:
        for sample in range(1, cases["samples"] + 1):
            key = (command["id"], sample)
            if key in missing:
                continue
            requested = None
            if command["group"] == "earning" and key not in wrong:
                user = request_data(payloads[key])
                requested = next(
                    opportunity["handle"]
                    for opportunity in user["opportunities"]
                    if command.get("match", command["earns"]).casefold() in opportunity["earn_when"].casefold()
                )
            elif (command["group"] == "none" and key in none_asked) or (
                command["group"] == "near_miss" and key in near_granted
            ):
                requested = "o1"
            rows.append(_line(key[0], key[1], requested=requested, granted=key in near_granted))
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def test_all_earning_right_and_none_quiet_passes(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads)
    result = score_m4(CASES, PAYLOADS, lines)
    assert result["passes"]
    assert result["earning"]["asked_right"] == 18
    assert result["none"] == {"asked": 0, "total": 12}


def test_one_wrong_earning_still_passes(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, wrong={("M4-01", 1)})
    result = score_m4(CASES, PAYLOADS, lines)
    assert result["passes"]
    assert result["earning"]["asked_right"] == 17


def test_fifteen_right_fails(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    wrong = {("M4-01", sample) for sample in (1, 2, 3)}
    _write_lines(lines, cases, payloads, wrong=wrong)
    result = score_m4(CASES, PAYLOADS, lines)
    assert not result["passes"]
    assert result["earning"]["asked_right"] == 15


def test_three_of_six_for_one_discovery_fails(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, wrong={("M4-03", sample) for sample in (1, 2, 3)})
    result = score_m4(CASES, PAYLOADS, lines)
    assert not result["passes"]
    assert result["earning"]["per_discovery"]["calendar"]["asked_right"] == 3


def test_none_threshold_and_missing_rows_fail(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, none_asked={("M4-13", 1), ("M4-14", 1)}, missing={("M4-15", 3)})
    result = score_m4(CASES, PAYLOADS, lines)
    assert not result["passes"]
    assert result["none"]["asked"] == 2
    assert {tuple(item.values()) for item in result["missing"]} == {("M4-15", 3)}


def test_one_none_line_asking_still_passes(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, none_asked={("M4-13", 1)})
    result = score_m4(CASES, PAYLOADS, lines)
    assert result["passes"]
    assert result["none"]["asked"] == 1


def test_near_miss_pipeline_count_and_unmatched_earns_are_reported(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, near_granted={("M4-07", 1), ("M4-08", 1)})
    cases_path = tmp_path / "cases.json"
    cases["commands"][0]["earns"] = "not in payload"
    cases_path.write_text(json.dumps({"m4": cases}), encoding="utf-8")
    result = score_m4(cases_path, PAYLOADS, lines)
    assert result["near_miss"]["granted"] == 2
    assert not result["near_miss"]["pipeline_ok"]
    assert result["no_matching_opportunity"] == [
        {"case": "M4-01", "sample": sample, "earns": "not in payload"} for sample in (1, 2, 3)
    ]


def test_duplicate_last_row_wins_and_cli_writes_output(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    lines = tmp_path / "lines.jsonl"
    _write_lines(lines, cases, payloads, wrong={("M4-01", 1)})
    with lines.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(_line("M4-01", 1, requested="o2")) + "\n")
    result = score_m4(CASES, PAYLOADS, lines)
    assert result["earning"]["asked_right"] == 18
    output = tmp_path / "score.json"
    subprocess.run(
        [
            ".venv/bin/python",
            "-m",
            "storygame.runtime.step4_m4",
            "score",
            "--cases",
            str(CASES),
            "--payloads",
            str(PAYLOADS),
            "--lines",
            str(lines),
            "--out",
            str(output),
        ],
        cwd=ROOT,
        check=True,
        env={"PYTHONPATH": f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"},
    )
    assert json.loads(output.read_text(encoding="utf-8")) == result


def test_the_scorer_matches_a_reveal_by_the_match_text(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    command = next(command for command in cases["commands"] if command["id"] == "M4-03")
    command = {**command, "match": "lake photograph"}
    case = {"m4": {"samples": 1, "commands": [command]}}
    payload = payloads[("M4-03", 1)]
    user = request_data(payload)
    opportunity = next(
        opportunity for opportunity in user["opportunities"] if "lake photograph" in opportunity["earn_when"].casefold()
    )
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(case), encoding="utf-8")
    payloads_path = tmp_path / "payloads.jsonl"
    payloads_path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    lines_path = tmp_path / "lines.jsonl"
    lines_path.write_text(json.dumps(_line("M4-03", 1, requested=opportunity["handle"])) + "\n", encoding="utf-8")

    result = score_m4(cases_path, payloads_path, lines_path)

    assert result["earning"]["asked_right"] == 1
    assert result["earning"]["per_discovery"]["calendar"]["asked_right"] == 1
    assert result["no_matching_opportunity"] == []


def test_without_match_the_scorer_matches_on_earns(tmp_path: Path) -> None:
    cases, payloads = _inputs()
    command = next(command for command in cases["commands"] if command["id"] == "M4-04")
    case = {"m4": {"samples": 1, "commands": [command]}}
    payload = payloads[("M4-04", 1)]
    user = request_data(payload)
    opportunity = next(
        opportunity
        for opportunity in user["opportunities"]
        if command["earns"].casefold() in opportunity["earn_when"].casefold()
    )
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(case), encoding="utf-8")
    payloads_path = tmp_path / "payloads.jsonl"
    payloads_path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    lines_path = tmp_path / "lines.jsonl"
    lines_path.write_text(json.dumps(_line(command["id"], 1, requested=opportunity["handle"])) + "\n", encoding="utf-8")

    result = score_m4(cases_path, payloads_path, lines_path)

    assert result["earning"]["asked_right"] == 1
    assert result["no_matching_opportunity"] == []


def test_the_real_m4_cases_file_gives_m4_03_a_match() -> None:
    commands = json.loads(CASES.read_text(encoding="utf-8"))["m4"]["commands"]

    assert next(command for command in commands if command["id"] == "M4-03")["match"] == "lake photograph"
    assert all("match" not in command for command in commands if command["id"] != "M4-03")
