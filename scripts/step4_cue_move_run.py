"""Run the billed M6 cue-move proof after transforming each request."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from storygame.runtime.step4_cue_move import move_cue_lines
from storygame.runtime.step4_live import RefusedToStart, check_approval
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport


GROUPS = {
    "M6-pressure-ci-1C",
    "M6-pressure-ci-2B",
    "M6-pressure-ci-2C",
    "M6-closing-ci-3B",
    "M6-closing-ci-2B",
    "M6-closing-ci-2A",
}


def _build_inputs(base: Path) -> tuple[Path, Path]:
    source_cases = base / "cases-m6.json"
    cases_path = base / "cases-m6-cuemove.json"
    source = json.loads(source_cases.read_text(encoding="utf-8"))
    cases = {
        "version": source["version"],
        "proof": "m6-cuemove",
        "groups": [group for group in source["groups"] if group["id"] in GROUPS],
    }
    cases_path.write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")

    payloads_path = base / "dry/m6-cuemove/payloads.jsonl"
    payloads_path.parent.mkdir(parents=True, exist_ok=True)
    source_payloads = base / "dry/m6/payloads.jsonl"
    with payloads_path.open("w", encoding="utf-8") as output:
        for line in source_payloads.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["case"] in GROUPS:
                row["proof"] = "m6-cuemove"
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    return cases_path, payloads_path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--approval", type=Path, required=True)
    args = parser.parse_args()
    try:
        check_approval(args.approval, "m6-cuemove")
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        cases_path, payloads_path = _build_inputs(base)
        sent_path = base / "live/sent-m6-cuemove.jsonl"
        sent_path.parent.mkdir(parents=True, exist_ok=True)
        transport = live_transport(url, token, approval_path=args.approval)

        def move_then_send(system: str, user: str, max_tokens: int):
            moved_system, moved_user = move_cue_lines(system, user)
            with sent_path.open("a", encoding="utf-8") as output:
                output.write(json.dumps({"system": moved_system, "user": moved_user, "max_tokens": max_tokens}) + "\n")
            return transport(moved_system, moved_user, max_tokens)

        report = run_cue_proof(
            "m6-cuemove",
            cases_path=cases_path,
            payloads_path=payloads_path,
            live_dir=base / "live",
            transport_factory=lambda _context: move_then_send,
            approval_path=args.approval,
            expected_sha256=None,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
