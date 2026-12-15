"""Run the owner's 1C screenplay trial.

Owner commands, in order: the worker smoke (existing), ``--arm a --smoke``,
``--arm b --smoke``, then ``--arm a --resume`` and ``--arm b --resume``.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, _row_cost, _rows, check_approval, frozen_hash_for
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport


def trial_remaining(live_dir: Path, cap_requests: int, cap_usd: float) -> tuple[int, float]:
    rows = []
    for proof in ("m7-sfa", "m7-sfb"):
        rows.extend(_rows(live_dir / f"ledger-{proof}.jsonl"))
    return max(0, cap_requests - len(rows)), max(0.0, cap_usd - sum(_row_cost(row) for row in rows))


def main(argv: list[str] | None = None) -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=("a", "b"), required=True)
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--live-dir", type=Path, default=base / "live")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--cap-requests", type=int, default=330)
    parser.add_argument("--cap-usd", type=float, default=0.40)
    args = parser.parse_args(argv)
    proof = f"m7-sf{args.arm}"
    try:
        check_approval(args.approval, proof)
        max_requests, max_usd = trial_remaining(args.live_dir, args.cap_requests, args.cap_usd)
        if max_requests == 0 or max_usd == 0:
            raise RefusedToStart("trial cap reached")
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        payloads_path = base / f"dry/{proof}/payloads.jsonl"
        expected_sha256 = frozen_hash_for(payloads_path, base / "frozen-sha256.json")
        transport = live_transport(url, token, approval_path=args.approval)
        report = run_cue_proof(
            proof,
            cases_path=base / f"cases-{proof}.json",
            payloads_path=payloads_path,
            live_dir=args.live_dir,
            transport_factory=lambda _context: transport,
            approval_path=args.approval,
            expected_sha256=expected_sha256,
            max_requests=max_requests,
            max_usd=max_usd,
            line_limit=1 if args.smoke else None,
            resume=args.resume,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
