"""Print every drawer-items replay turn verbatim and flag the three known drawer faults.

Usage: drawer_items.py <results-dir> <expected-runs>
Exit 1 only when the run itself failed (missing records, a replicate not completed, wrong run count).
The faults are counted and printed, never hidden: the reader judges them from the verbatim text.
"""

import json
import re
import sys
from pathlib import Path

import yaml

from storygame.story_source.variables import resolve_text

PHRASES = ("already open", "ordinary", "nothing unusual", "nothing special", "nothing out of the")
ROOT = Path(__file__).resolve().parents[2]
CATALOG = yaml.safe_load((ROOT / "data/stories/continuity-initiative/source/catalog.yaml").read_text(encoding="utf-8"))
PLAYER_INITIALS = resolve_text("$player.initials", CATALOG)


def main() -> int:
    out = Path(sys.argv[1])
    expected = int(sys.argv[2])
    path = out / "all-turn-records.json"
    if not path.is_file():
        print(f"missing {path}")
        return 1
    runs = json.loads(path.read_text())["runs"]
    if len(runs) != expected:
        print(f"expected {expected} runs, found {len(runs)}")
        return 1
    failed = [run for run in runs if not run.get("completed")]
    flagged = 0
    for run in runs:
        print(f"\n=== replicate {run.get('replicate')} script {run.get('script')} status {run.get('status')}")
        initials = 0
        for turn in run.get("turns") or []:
            text = turn.get("narration") or ""
            hits = [phrase for phrase in PHRASES if phrase in text.lower()]
            initials_count = len(re.findall(rf"\b{re.escape(PLAYER_INITIALS)}\b", text))
            initials += initials_count
            flagged += len(hits)
            print(f"\n--- {turn.get('player_input')!r} flags={hits} {PLAYER_INITIALS}={initials_count}\n{text}")
        print(f"\n{PLAYER_INITIALS} mentions across the replicate: {initials}")
    print(f"\nflagged phrases total: {flagged}")
    if failed:
        print(f"{len(failed)} replicate(s) did not complete")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
