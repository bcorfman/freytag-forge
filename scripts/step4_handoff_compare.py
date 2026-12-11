"""One-off: compare handoff fixes on the 20 forced-handoff turns in the saved lighthouse lines (owner, 2026-12-07).

A: gate only (a refused try is not forced; the rest keep today's replacement).
B: merge only (a model joins the reply and the authored text on every turn).
C: both (gate first, merge the rest). C reuses B's merges, so it costs no extra request.
"""

import glob
import json
import os
from pathlib import Path

from storygame.runtime.step4_live import check_approval
from storygame.runtime.step4_runner import Step4Runner, live_transport
from storygame.runtime.validation import unconveyed_terms

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"
FAILED_CODES = {
    "fixed_in_place",
    "out_of_reach",
    "container_closed",
    "lock_needs_key",
    "seat_taken",
    "move_refused",
    "change_refused",
}
MUST_CONVEY = (("brass key",), ("Ada finds",))
AUTHORED = (
    "Ada finds the brass key and keeps it safe. Ada carries the lantern into the lamp room. Ada reaches the lamp room."
)
SYSTEM = (
    "You join two passages of an interactive story into one passage. Keep every event in both passages. "
    "Write in the present tense. Do not repeat anything. Make the second passage follow naturally from the first. "
    "Return only the joined passage."
)


def forced_turns() -> list[dict]:
    seen, rows = set(), []
    for path in sorted(glob.glob(str(RUN / "live/lines-*.jsonl"))):
        if "before" in path:
            continue
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                try:
                    data = json.loads(line)
                except ValueError:
                    continue
                for record in data.get("records") or data.get("pieces") or [data]:
                    if not isinstance(record, dict) or record.get("transition_cause") != "forced":
                        continue
                    key = (
                        record.get("command"),
                        record.get("scene"),
                        record.get("turn_before"),
                        json.dumps(record.get("raw_replies"))[:80],
                    )
                    if key in seen:
                        continue
                    seen.add(key)
                    parsed = record.get("parsed_reply") or {}
                    codes = {item.get("code") for item in record.get("refusals", [])}
                    rows.append(
                        {
                            "command": record["command"],
                            "reply": parsed.get("prose", ""),
                            "refused_try": bool(codes & FAILED_CODES) and not record.get("changes"),
                        }
                    )
    return rows


def main() -> None:
    approval = RUN / "gate-s-door/handoff-compare-approval.txt"
    check_approval(approval, "handoff-compare")
    rows = forced_turns()
    runner = Step4Runner(
        live_transport(
            os.environ["CLOUDFLARE_WORKER_URL"], os.environ.get("CLOUDFLARE_WORKER_TOKEN", ""), approval_path=approval
        ),
        RUN / "live/ledger-handoff-compare.jsonl",
        max_requests=24,
        max_usd=0.04,
    )
    lines = ["# Handoff comparison, 20 forced turns (2026-12-07)", ""]
    for index, row in enumerate(rows, 1):
        user = f"FIRST PASSAGE:\n{row['reply']}\n\nSECOND PASSAGE:\n{AUTHORED}"
        merged = runner.send(
            proof="handoff-compare", case=f"turn-{index}", sample=1, system=SYSTEM, user=user, kind="draft", payload={}
        )
        merged = merged if isinstance(merged, str) else json.dumps(merged)
        c_text = row["reply"] if row["refused_try"] else merged
        lines += [
            f"## {index}. {row['command']}  (refused try: {row['refused_try']})",
            f"- **Model reply:** {row['reply']}",
            f"- **A, gate only:** {row['reply'] if row['refused_try'] else AUTHORED}",
            f"- **B, merge only:** {merged}  [missing key words: {list(unconveyed_terms(MUST_CONVEY, merged))}]",
            f"- **C, both:** {c_text}",
            "",
        ]
    out = RUN / "gate-s-door/handoff-compare.md"
    out.write_text("\n".join(lines))
    print(out)


if __name__ == "__main__":
    main()
