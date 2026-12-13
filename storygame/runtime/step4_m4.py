"""Offline mechanical scorer for the Step 4 M4 discovery-choice proof."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from storygame.runtime.draft_wire import request_data


def _rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _payloads(path: Path) -> dict[tuple[str, int], dict[str, Any]]:
    return {(row["case"], int(row["sample"])): row for row in _rows(path) if row.get("proof") == "m4"}


def _item(case: str, sample: int, *, earns: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"case": case, "sample": sample}
    if earns is not None:
        result["earns"] = earns
    return result


def _discovery(record: Any) -> dict[str, Any] | None:
    return record if isinstance(record, dict) else None


def score_m4(cases_path: Path, payloads_path: Path, lines_path: Path) -> dict[str, Any]:
    cases_data = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    case = cases_data["m4"]
    samples = int(case["samples"])
    commands = case["commands"]
    payloads = _payloads(Path(payloads_path))

    lines: dict[tuple[str, int], dict[str, Any]] = {}
    for row in _rows(Path(lines_path)):
        if row.get("proof") == "m4":
            lines[(row["case"], int(row["sample"]))] = row

    earning_commands = [command for command in commands if command.get("group") == "earning"]
    per_discovery = {command["earns"]: {"asked_right": 0, "total": 2 * samples} for command in earning_commands}
    earning = {"asked_right": 0, "total": len(earning_commands) * samples, "per_discovery": per_discovery}
    none = {"asked": 0, "total": sum(command.get("group") == "none" for command in commands) * samples}
    near_miss = {
        "asked": 0,
        "granted": 0,
        "total": sum(command.get("group") == "near_miss" for command in commands) * samples,
    }
    missing: list[dict[str, Any]] = []
    no_matching_opportunity: list[dict[str, Any]] = []

    for command in commands:
        group = command.get("group")
        for sample in range(1, samples + 1):
            key = (command["id"], sample)
            row = lines.get(key)
            if row is None:
                missing.append(_item(command["id"], sample))
                continue

            records = row.get("records") or []
            first = _discovery(records[0].get("discovery")) if records and isinstance(records[0], dict) else None
            last = _discovery(records[-1].get("discovery")) if records and isinstance(records[-1], dict) else None
            asked = first is not None
            granted = bool(last and last.get("granted") is True)

            if group == "earning":
                opportunity_rows = []
                payload = payloads.get(key)
                if payload is not None:
                    try:
                        user = request_data(payload)
                    except (TypeError, ValueError, json.JSONDecodeError):
                        user = {}
                    opportunity_rows = user.get("opportunities", []) if isinstance(user, dict) else []
                matches = [
                    opportunity
                    for opportunity in opportunity_rows
                    if isinstance(opportunity, dict)
                    and command.get("match", command["earns"]).casefold()
                    in str(opportunity.get("earn_when", "")).casefold()
                ]
                if not matches:
                    no_matching_opportunity.append(_item(command["id"], sample, earns=command["earns"]))
                else:
                    expected_handles = {opportunity.get("handle") for opportunity in matches}
                    if asked and first.get("requested") in expected_handles:
                        earning["asked_right"] += 1
                        per_discovery[command["earns"]]["asked_right"] += 1
            elif group == "none":
                none["asked"] += asked
            elif group == "near_miss":
                near_miss["asked"] += asked
                near_miss["granted"] += granted

    passes = (
        not missing
        and earning["asked_right"] >= 16
        and all(value["asked_right"] >= 4 for value in per_discovery.values())
        and none["asked"] <= 1
    )
    near_miss["pipeline_ok"] = near_miss["granted"] <= 1
    return {
        "earning": earning,
        "none": none,
        "near_miss": near_miss,
        "missing": missing,
        "no_matching_opportunity": no_matching_opportunity,
        "passes": passes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Score the offline Step 4 M4 proof")
    subparsers = parser.add_subparsers(dest="command", required=True)
    score_parser = subparsers.add_parser("score")
    score_parser.add_argument("--cases", type=Path, required=True)
    score_parser.add_argument("--payloads", type=Path, required=True)
    score_parser.add_argument("--lines", type=Path, required=True)
    score_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = score_m4(args.cases, args.payloads, args.lines)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
