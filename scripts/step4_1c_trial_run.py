"""Run the owner's 1C screenplay trial.

Owner commands, in order: ``--arm k --smoke``, ``--arm l --smoke``,
``--arm k --resume --groups C5``, ``--arm l --resume --groups C5``,
``--arm k --resume``, ``--arm l --resume``, then ``--arm g --smoke``,
``--arm g --resume --groups C6``, ``--arm h --resume --groups C6``,
``--arm g --resume``, ``--arm h --resume``, then ``--arm i --smoke``,
``--arm j --smoke``, ``--arm i --resume``, and ``--arm j --resume``; then
the B3 commands ``--arm m --smoke``, ``--arm m --resume --groups C6``, and ``--arm m --resume``. The
approval file must contain this line (do not create it): "Owner approval for the 1C
NOT KNOWN YET diagnostic (2026-12-15): proofs m7-sfk and m7-sfl (cases C5, C8, C1
and C2, 6 samples each, 48 lines, cap 100 requests / $0.10), inside the shared
ceiling of 813 requests / $0.96 across every m7-sf proof." For B3 it must also contain: "Owner approval for the 1C
adjust round (2026-12-15): proof m7-sfm (arm B3 = B2 without the NOT KNOWN YET list, all nine 1C cases, 6 samples
each, 54 lines, cap 130 requests / $0.13), inside the shared ceiling of 813 requests / $0.96 across every m7-sf proof."
Then the handoff-telling commands ``--arm n --smoke``, ``--arm o --smoke``, ``--arm n --resume``, and
``--arm o --resume``. The approval file must contain this line (do not create it): "Owner approval for the 1C
handoff-telling check (2026-12-15): proofs m7-sfn (A2) and m7-sfo (B3), cases C1 and C3, 8 samples each, 32
lines, cap 60 requests / $0.06 per proof, inside the shared ceiling of 813 requests / $0.96 across every m7-sf
proof."
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, _row_cost, _rows, check_approval, frozen_hash_for
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport

CAP_GROUPS = {
    "a": ("m7-sfa", "m7-sfb"),
    "b": ("m7-sfa", "m7-sfb"),
    "c": ("m7-sfc", "m7-sfd"),
    "d": ("m7-sfc", "m7-sfd"),
    "g": ("m7-sfg", "m7-sfh"),
    "h": ("m7-sfg", "m7-sfh"),
    "i": ("m7-sfi", "m7-sfj"),
    "j": ("m7-sfi", "m7-sfj"),
    "k": ("m7-sfk", "m7-sfl"),
    "l": ("m7-sfk", "m7-sfl"),
    "m": ("m7-sfm",),
    "n": ("m7-sfn",),
    "o": ("m7-sfo",),
}
CAP_DEFAULTS = {
    "a": (330, 0.40),
    "b": (330, 0.40),
    "c": (40, 0.05),
    "d": (40, 0.05),
    "g": (243, 0.24),
    "h": (243, 0.24),
    "i": (149, 0.15),
    "j": (149, 0.15),
    "k": (100, 0.10),
    "l": (100, 0.10),
    "m": (130, 0.13),
    "n": (60, 0.06),
    "o": (60, 0.06),
}
TRIAL_CEILING = (813, 0.96)
TRIAL_PROOFS = (
    "m7-sfa",
    "m7-sfb",
    "m7-sfc",
    "m7-sfd",
    "m7-sfg",
    "m7-sfh",
    "m7-sfi",
    "m7-sfj",
    "m7-sfk",
    "m7-sfl",
    "m7-sfm",
    "m7-sfn",
    "m7-sfo",
)


def trial_remaining(
    live_dir: Path, cap_requests: int, cap_usd: float, proofs=("m7-sfa", "m7-sfb")
) -> tuple[int, float]:
    rows = []
    for proof in proofs:
        rows.extend(_rows(live_dir / f"ledger-{proof}.jsonl"))
    return max(0, cap_requests - len(rows)), max(0.0, cap_usd - sum(_row_cost(row) for row in rows))


def main(argv: list[str] | None = None) -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=tuple(CAP_GROUPS), required=True)
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--live-dir", type=Path, default=base / "live")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--cap-requests", type=int)
    parser.add_argument("--cap-usd", type=float)
    parser.add_argument("--groups", nargs="+")
    args = parser.parse_args(argv)
    proof = f"m7-sf{args.arm}"
    try:
        check_approval(args.approval, proof)
        default_requests, default_usd = CAP_DEFAULTS[args.arm]
        cap_requests = default_requests if args.cap_requests is None else args.cap_requests
        cap_usd = default_usd if args.cap_usd is None else args.cap_usd
        max_requests, max_usd = trial_remaining(args.live_dir, cap_requests, cap_usd, CAP_GROUPS[args.arm])
        trial_requests, trial_usd = trial_remaining(args.live_dir, *TRIAL_CEILING, TRIAL_PROOFS)
        max_requests = min(max_requests, trial_requests)
        max_usd = min(max_usd, trial_usd)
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
            groups=args.groups,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
