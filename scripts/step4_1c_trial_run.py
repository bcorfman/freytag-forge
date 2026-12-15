"""Run the owner's adopted-form 1C screenplay trial.

Owner commands: ``--proof m7-sfr --smoke``, ``--proof m7-sfr --resume --groups C5``, and
``--proof m7-sfr --resume``. The approval file must contain this line (do not create it):
"Owner approval for the 1C adopted-form check (2026-12-15): proof m7-sfr (the adopted request form with \
NOT KNOWN YET, the discovery-field wording, all nine 1C cases, 6 samples each, 54 lines, cap 130 requests / $0.13). \
The owner approved whatever budget is needed (2026-12-15).".
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, _row_cost, _rows, check_approval, frozen_hash_for
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport

CAP_DEFAULTS = (130, 0.13)


def trial_remaining(live_dir: Path, cap_requests: int, cap_usd: float, proofs: tuple[str, ...]) -> tuple[int, float]:
    rows = []
    for proof in proofs:
        rows.extend(_rows(live_dir / f"ledger-{proof}.jsonl"))
    return max(0, cap_requests - len(rows)), max(0.0, cap_usd - sum(_row_cost(row) for row in rows))


def main(argv: list[str] | None = None) -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", required=True)
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--live-dir", type=Path, default=base / "live")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--cap-requests", type=int)
    parser.add_argument("--cap-usd", type=float)
    parser.add_argument("--groups", nargs="+")
    args = parser.parse_args(argv)
    try:
        proof = args.proof
        cases_path = base / f"cases-{proof}.json"
        if not re.fullmatch(r"m7-sf[a-z]", proof) or not cases_path.is_file():
            raise RefusedToStart(f"unknown proof: {proof}")
        check_approval(args.approval, proof)
        default_requests, default_usd = CAP_DEFAULTS
        cap_requests = default_requests if args.cap_requests is None else args.cap_requests
        cap_usd = default_usd if args.cap_usd is None else args.cap_usd
        max_requests, max_usd = trial_remaining(args.live_dir, cap_requests, cap_usd, (proof,))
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
            cases_path=cases_path,
            payloads_path=payloads_path,
            live_dir=args.live_dir,
            transport_factory=lambda _context: transport,
            approval_path=args.approval,
            expected_sha256=expected_sha256,
            max_requests=max_requests,
            max_usd=max_usd,
            line_limit=1 if args.smoke else None,
            resume=args.resume,
            groups=args.groups,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":  # nomutate
    main()  # nomutate
