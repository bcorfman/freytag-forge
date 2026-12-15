"""Build a blinded owner-grading sheet for the 1C trial."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any


def _index(rows: list[dict[str, Any]], arm: str) -> dict[tuple[str, int], dict[str, Any]]:
    result = {}
    for row in rows:
        case = row.get("case", "")
        if "-" in case:
            case = case.rsplit("-", 1)[-1]
        result[(case, int(row["sample"]))] = row
    return result


def build_sheet(rows_a, rows_b, cases_a, cases_b, *, seed: int) -> tuple[str, dict]:
    entries = []
    for arm, rows, cases in (("a", rows_a, cases_a), ("b", rows_b, cases_b)):
        indexed = _index(rows, arm)
        for group in cases.get("groups", []):
            case = group["id"].rsplit("-", 1)[-1]
            for sample in (1, 2):
                row = indexed.get((case, sample))
                if row is None:
                    raise ValueError(f"missing {arm} {case} sample {sample}")
                group_command = group.get("commands", [{"text": ""}])[0]["text"]
                entries.append((arm, case, sample, row, group_command))
    random.Random(seed).shuffle(entries)
    parts = [
        "# Blind sheet: 1C, 36 texts",
        "Grade each text from 0 to 8 for which makes the scene more tense and more fun to play.",
    ]
    key = {"seed": seed, "items": {}}
    for number, (arm, case, sample, row, group_command) in enumerate(entries, 1):
        command = row.get("command")
        if command is None:
            command = group_command
        parts.extend([f"## Text {number}", f"Command: {command}", row.get("published", ""), "Grade (0 to 8):"])
        key["items"][str(number)] = {"arm": arm, "case": case, "sample": sample}
    sheet = "\n".join(parts) + "\n"
    labels = "\n".join(part for part in parts if part.startswith(("#", "Grade", "Command:")))
    for forbidden in ("m7-sf", "sfa", "sfb", "arm", "screenplay"):
        if forbidden in labels:
            raise ValueError(f"blind sheet contains {forbidden}")
    return sheet, key


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--a", type=Path, required=True)
    parser.add_argument("--b", type=Path, required=True)
    parser.add_argument("--cases-a", type=Path, required=True)
    parser.add_argument("--cases-b", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--sheet", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    args = parser.parse_args(argv)

    def read(path: Path) -> list[dict[str, Any]]:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def cases(path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    sheet, key = build_sheet(read(args.a), read(args.b), cases(args.cases_a), cases(args.cases_b), seed=args.seed)
    args.sheet.write_text(sheet, encoding="utf-8")
    args.key.write_text(json.dumps(key, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("blind sheet written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
