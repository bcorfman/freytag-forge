"""Replay recorded screenplay replies with and without the placement guard."""

from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from worldkeeper import World

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _prepare, line_settings
from storygame.runtime.step4_proofs import (
    _prepare_group,
    _prepare_people_full,
)

ROOT = Path(__file__).resolve().parents[1]
STEP4 = ROOT / ".plans/new-game-plan/step4-run"
LIVE = STEP4 / "live"
REPLAYABLE_PROOFS = {"gate_s", "m3", "m4", "m8"}


class ReplayExhausted(Exception):
    """The recorded replies did not cover all model calls made by a replay."""


def _cases_path(proof: str) -> Path:
    if proof in REPLAYABLE_PROOFS:
        return STEP4 / "cases.json"
    exact = STEP4 / f"cases-{proof}.json"
    if exact.exists():
        return exact
    base = proof.split("-1-", 1)[0].split("-before", 1)[0]
    return STEP4 / f"cases-{base}.json"


def _dump(value):
    return value.model_dump() if hasattr(value, "model_dump") else value


def summary(result) -> list[dict]:
    return [
        {
            "outcome": record.outcome,
            "stop": record.stop,
            "refusals": [refusal.code for refusal in record.refusals],
            "dropped_moves": [_dump(move) for move in record.dropped_moves],
            "changes": [_dump(change) for change in record.changes],
            "committed_facts": list(record.committed_facts),
            "text": record.text,
        }
        for record in result.records
    ]


def classify(off: list[dict], on: list[dict]) -> str:
    if off == on:
        return "same"
    has_dropped_move = any(record["dropped_moves"] for record in on)
    is_committed = all(
        record["outcome"] == "committed"
        and not (
            set(record["refusals"])
            - (
                {"discovery_denied"}
                if index < len(off)
                and "discovery_denied" in off[index]["refusals"]
                and "discovery_denied" in record["refusals"]
                else set()
            )
        )
        for index, record in enumerate(on)
    )
    was_refused = any(code in {"name_not_available", "move_refused"} for record in off for code in record["refusals"])
    return "improved" if has_dropped_move and is_committed and was_refused else "changed"


def _read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def _find_case(proof: str, row: dict):
    cases = json.loads(_cases_path(proof).read_text(encoding="utf-8"))
    if proof in REPLAYABLE_PROOFS:
        groups = cases.get(proof, []) if proof == "gate_s" else [cases.get(proof)]
        command_id = row.get("case")
        for group in groups:
            if group and any(command.get("id") == command_id for command in group.get("commands", [])):
                return group, next(command for command in group["commands"] if command["id"] == command_id)
        return None
    group_id = row.get("group", row.get("case"))
    group = next((item for item in cases.get("groups", []) if item.get("id") == group_id), None)
    if group is None:
        return None
    return group, group["commands"][0]


def _prepare_cached(proof: str, group: dict, command: dict, cache: dict):
    key = (proof, group["id"], command.get("setup") == "people_full")
    if key in cache:
        return cache[key]
    failures = []
    if proof in REPLAYABLE_PROOFS:
        if command.get("setup") == "people_full":
            state = _prepare_people_full(group, failures, case=command["id"])
        else:
            state = _prepare_group(group, failures)
    else:
        state = _prepare(group, failures)
    if state is None:
        raise ValueError("setup")
    cache[key] = state
    return state


def _replay(state, group: dict, command: dict, row: dict, cue: bool):
    replies = [raw for record in row.get("records", []) for raw in record.get("raw_replies", [])]
    position = 0

    def model(_request):
        nonlocal position
        if position >= len(replies):
            raise ReplayExhausted
        reply = replies[position]
        position += 1
        return reply

    if cue:
        line_index, form = line_settings(group, int(row["sample"]))
        context = form
    else:
        line_index, context = None, nullcontext()
    with context:
        return run_draft_line(copy.deepcopy(state), command["text"], model, line_index=line_index)


def _scene(row: dict) -> str:
    records = row.get("records", [])
    return records[-1].get("scene", "") if records and isinstance(records[-1], dict) else ""


def replay_rows(paths) -> list[dict]:
    cache = {}
    result = []
    for path in paths:
        path = Path(path)
        for recorded in _read_rows(path):
            proof = recorded.get("proof", "")
            item = {
                "file": str(path),
                "proof": proof,
                "case": recorded.get("case", ""),
                "sample": recorded.get("sample", ""),
                "scene": _scene(recorded),
                "status": "skipped",
                "reason": "",
                "off": [],
                "on": [],
            }
            if proof not in REPLAYABLE_PROOFS and not (proof.startswith("m6") or proof.startswith("m7")):
                item["reason"] = "not a replayable proof"
                result.append(item)
                continue
            case = _find_case(proof, recorded)
            if case is None:
                item["status"], item["reason"] = "stale", "no case"
                result.append(item)
                continue
            group, command = case
            try:
                state = _prepare_cached(proof, group, command, cache)
            except (KeyError, TypeError, ValueError):
                item["status"], item["reason"] = "stale", "setup"
                result.append(item)
                continue
            cue = proof.startswith("m6") or proof.startswith("m7")
            try:
                with patch.object(World, "unplaceable_move_reason", lambda self, *args: None):
                    off_result = _replay(state, group, command, recorded, cue)
                on_result = _replay(state, group, command, recorded, cue)
            except ReplayExhausted:
                item["status"] = "diverged"
                result.append(item)
                continue
            item["off"], item["on"] = summary(off_result), summary(on_result)
            item["status"] = classify(item["off"], item["on"])
            result.append(item)
    return result


def _totals(rows: list[dict]) -> Counter:
    return Counter(row["status"] for row in rows)


def _totals_line(rows: list[dict]) -> str:
    totals = _totals(rows)
    return "replay: " + ", ".join(
        f"{len(rows)} rows" if key == "rows" else f"{totals[key]} {key}"
        for key in ("rows", "same", "improved", "changed", "diverged", "stale", "skipped")
    )


def render_markdown(rows: list[dict]) -> str:
    lines = ["# Replay of recorded replies with the unplaceable-move rule on and off", "", _totals_line(rows), ""]
    scenes = sorted({row["scene"] for row in rows})
    lines += ["| scene | same | improved | changed | diverged | stale |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for scene in scenes:
        counts = Counter(row["status"] for row in rows if row["scene"] == scene)
        values = " | ".join(str(counts[key]) for key in ("same", "improved", "changed", "diverged", "stale"))
        lines.append(f"| {scene or '(none)'} | {values} |")
    for row in rows:
        if row["status"] not in {"improved", "changed"}:
            continue
        lines += [
            "",
            f"## {row['status']}: {row['file']} {row['case']} sample {row['sample']}",
            "",
            "off:",
            json.dumps(row["off"], indent=1, sort_keys=True),
        ]
        lines += [record["text"] for record in row["off"]]
        lines += ["", "on:", json.dumps(row["on"], indent=1, sort_keys=True)]
        lines += [record["text"] for record in row["on"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--files", type=Path, nargs="*", default=None)
    args = parser.parse_args(argv)
    paths = args.files if args.files is not None else sorted(LIVE.glob("lines-*.jsonl"))
    rows = replay_rows(paths)
    args.out.write_text(render_markdown(rows), encoding="utf-8")
    print(_totals_line(rows))
    return int(any(row["status"] == "changed" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
