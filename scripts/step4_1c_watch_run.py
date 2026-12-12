"""Run the billed 1C turn-3 reach recheck after the hooded woman became a person."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, check_approval
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport

PROOF = "m7-1cd"


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    try:
        check_approval(args.approval, PROOF)
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        cases_path = base / "cases-m7-1cd.json"
        payloads_path = base / "dry/m7-1cd/payloads.jsonl"
        transport = live_transport(url, token, approval_path=args.approval)
        report = run_cue_proof(
            PROOF,
            cases_path=cases_path,
            payloads_path=payloads_path,
            live_dir=base / "live",
            transport_factory=lambda _context: transport,
            approval_path=args.approval,
            expected_sha256=None,
            resume=args.resume,
        )
        print(
            json.dumps(
                {key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")},
                sort_keys=True,
            )
        )
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
