"""Framing test for scene 1A: today's draft prompt, the same plus two framing lines, and the old narrator prompt.

`build` is free. `run` is billed and needs an approval file naming `framing`.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from storygame.runtime.step4_live import RefusedToStart, check_approval, remaining
from storygame.runtime.step4_runner import Step4Runner, StopRun, live_transport

PROOF = "framing-story"  # the 8 requests that put the interactive-story line on today's prompt
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".plans/new-game-plan/step4-run"
LIVE = BASE / "live"
INPUTS = BASE / "framing-inputs.json"
FRAMING = (
    "You are the narrator of an interactive Adventure / Conspiracy Thriller roleplay. Follow the scene provided.",
    "Make the roleplay realistic, with realistic character behaviors, personalities and motivations.",
)
STORY = ("You are the narrator of an interactive story. Write what happens when the player acts.",)
# (proof ledger, case) of the saved first-sample reply for each command
COMMANDS = (
    ("m3", "M3-01"),  # Make a cup of coffee in the kitchen.
    ("m3", "M3-09"),  # Pour a glass of water at the sink.
    ("m3", "M3-04"),  # Look for a first-aid kit in the kitchen.
    ("m3", "M3-06"),  # Tidy the manuscript pages into a stack.
    ("m4", "M4-01"),  # Search the back door for signs of forced entry.
    ("m4", "M4-04"),  # Inspect the wall calendar carefully.
    ("m4", "M4-05"),  # Read the text on Josephine's phone.
    ("m8", "M8-1"),  # Take the spare key from the drawer.
)


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build() -> dict:
    items = []
    for key, case in COMMANDS:
        ledger = [row for row in _rows(LIVE / f"ledger-{key}.jsonl") if row["case"] == case and row["kind"] == "draft"]
        lines = [row for row in _rows(LIVE / f"lines-{key}.jsonl") if row["case"] == case]
        first = ledger[0]
        sample = first["sample"]
        command = next(line["records"][0]["command"] for line in lines if line["sample"] == sample)
        old = subprocess.run(
            [sys.executable, "-m", "bench", "prompt", "--scene", "1A", "--player-input", command],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        old_prompt = json.loads(old.strip().splitlines()[-1])
        items.append(
            {
                "case": case,
                "sample": sample,
                "command": command,
                "a": {"system": first["system"], "user": first["user"], "reply": first["narration"]},
                "story": {"system": "\n".join(STORY) + "\n" + first["system"], "user": first["user"]},
                "old_framing": {"system": "\n".join(FRAMING) + "\n" + first["system"], "user": first["user"]},
                "old_prompt": {"system": old_prompt["system"], "user": old_prompt["user"]},
            }
        )
    INPUTS.write_text(
        json.dumps({"proof": PROOF, "items": items}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return {"commands": len(items), "requests_planned": 2 * len(items)}


def run(approval: Path) -> dict:
    check_approval(approval, PROOF)
    url = os.environ.get("CLOUDFLARE_WORKER_URL")
    token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
    if not url:
        raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
    items = json.loads(INPUTS.read_text(encoding="utf-8"))["items"]
    ledger = LIVE / f"ledger-{PROOF}.jsonl"
    if ledger.exists() and ledger.stat().st_size:
        raise RefusedToStart("the story-line arm has already run; a rerun needs the owner's word")
    max_requests, max_usd = remaining(LIVE)
    runner = Step4Runner(
        live_transport(url, token, approval_path=approval), ledger, max_requests=min(max_requests, 12), max_usd=max_usd
    )
    stopped = None
    try:
        for item in items:
            for arm in ("story",):
                runner.send(
                    proof=PROOF,
                    case=f"{item['case']}-{arm}",
                    sample=item["sample"],
                    system=item[arm]["system"],
                    user=item[arm]["user"],
                )
    except StopRun as error:
        stopped = str(error)
    return {"requests": runner.requests_made, "usd": round(runner.spent_usd, 4), "stopped": stopped}


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--approval", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(build() if args.command == "build" else run(args.approval)))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
