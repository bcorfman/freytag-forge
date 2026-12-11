"""One-off: can a model join a reply and the authored handoff text into one passage? (owner question, 2026-12-07)."""

import json
import os
from pathlib import Path

from storygame.runtime.step4_live import check_approval
from storygame.runtime.step4_runner import Step4Runner, live_transport

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / ".plans/new-game-plan/step4-run/live"
SYSTEM = (
    "You join two passages of an interactive story into one passage. Keep every event in both passages. "
    "Write in the present tense. Do not repeat anything. Make the second passage follow naturally from the first. "
    "Return only the joined passage."
)
FIRST_REAL = (
    "Ada tries to take the sea chest from the parlour, but it's too heavy for her to lift alone. "
    "She struggles, but it doesn't budge."
)
SECOND = (
    "Ada finds the brass key and keeps it safe. Ada carries the lantern into the lamp room. Ada reaches the lamp room."
)
FIRST_ILLUSTRATIVE = (
    "Ada crosses the parlour to the window and rubs the salt-fogged glass. The lamp room stair is dark above her."
)
CASES = {"stitch-failed-try": FIRST_REAL, "stitch-illustrative": FIRST_ILLUSTRATIVE}


def main() -> None:
    approval = ROOT / ".plans/new-game-plan/step4-run/gate-s-door/stitch-approval.txt"
    check_approval(approval, "stitch-test")
    ledger = LIVE / "ledger-stitch-test.jsonl"
    runner = Step4Runner(
        live_transport(
            os.environ["CLOUDFLARE_WORKER_URL"], os.environ.get("CLOUDFLARE_WORKER_TOKEN", ""), approval_path=approval
        ),
        ledger,
        max_requests=2,
        max_usd=0.02,
    )
    out = {}
    for case, first in CASES.items():
        user = f"FIRST PASSAGE:\n{first}\n\nSECOND PASSAGE:\n{SECOND}"
        out[case] = runner.send(
            proof="stitch-test", case=case, sample=1, system=SYSTEM, user=user, kind="draft", payload={}
        )
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
