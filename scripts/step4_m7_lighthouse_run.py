"""Run the billed M7 lighthouse which-one lines (3 lines) after the case fix."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, check_approval
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import live_transport

PROOF = "m7-lighthouse"
GROUP = "M7-which-one-lh-1A"


def _build_inputs(base: Path) -> tuple[Path, Path]:
    source = json.loads((base / "cases-m7.json").read_text(encoding="utf-8"))
    cases = {
        "version": source["version"],
        "proof": PROOF,
        "groups": [group for group in source["groups"] if group["id"] == GROUP],
    }
    cases_path = base / "cases-m7-lighthouse.json"
    cases_path.write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")

    payloads_path = base / "dry/m7-lighthouse/payloads.jsonl"
    payloads_path.parent.mkdir(parents=True, exist_ok=True)
    with payloads_path.open("w", encoding="utf-8") as output:
        for line in (base / "dry/m7/payloads.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["case"] == GROUP:
                row["proof"] = PROOF
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    return cases_path, payloads_path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    parser.add_argument("--approval", type=Path, required=True)
    args = parser.parse_args()
    try:
        check_approval(args.approval, PROOF)
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        cases_path, payloads_path = _build_inputs(base)
        transport = live_transport(url, token, approval_path=args.approval)
        report = run_cue_proof(
            PROOF,
            cases_path=cases_path,
            payloads_path=payloads_path,
            live_dir=base / "live",
            transport_factory=lambda _context: transport,
            approval_path=args.approval,
            expected_sha256=None,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
