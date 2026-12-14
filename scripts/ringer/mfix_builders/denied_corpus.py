"""Check for t48: replay the saved draft replies through the worker's pure function.

Reads every saved draft reply, parses it, and compares the worker's
`denied_addition_refs` with an independent reference (the exact denial pattern,
and no other part of the reply naming the addition).  No model is called.
"""

import glob
import json
import re
import sys

from storygame.runtime.draft_additions import denied_addition_refs
from storygame.runtime.draft_reply import parse_draft_reply

NEEDED = {("M3-01", 1), ("M3-01", 2), ("M3-01", 3)}


def reference(reply, command):
    out = set()
    command_words = set(re.findall(r"[a-z0-9]+", command.casefold()))
    for add in reply.additions:
        pattern = r"\bno (a |an |the )?" + re.escape(add.name) + r"\b"
        if not re.search(pattern, reply.prose, re.I):
            continue
        words = re.findall(r"[a-z0-9]+", add.name.casefold())
        if add.made_from or all(w in command_words or w.rstrip("s") in command_words or w + "s" in command_words for w in words):
            continue
        others = [a for a in reply.additions if a.ref != add.ref]
        named_elsewhere = any(
            add.ref == a.parent or add.name.lower() == a.parent.lower() for a in others
        ) or any(add.ref in repr(c) or add.name.lower() in repr(c).lower() for c in (*reply.changes, *reply.commitments))
        if not named_elsewhere:
            out.add(add.ref)
    return out


seen = set()
parsed = 0
dropped = 0
found = set()
wrongly = []
bad = []
for path in sorted(glob.glob(".plans/new-game-plan/**/ledger*.jsonl", recursive=True)):
    for line in open(path):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("kind") != "draft" or row.get("narration") in seen:
            continue
        seen.add(row.get("narration"))
        try:
            reply = parse_draft_reply(row["narration"], opportunity_handles=())
        except Exception:
            continue
        parsed += 1
        command = (row.get("payload") or {}).get("command", "")
        got = set(denied_addition_refs(reply.prose, reply.additions, reply.changes, reply.commitments, command=command))
        want = reference(reply, command)
        if got != want:
            bad.append((row.get("case"), row.get("sample"), sorted(got), sorted(want)))
        if got:
            dropped += len(got)
            if (row.get("case"), row.get("sample")) in NEEDED:
                found.add((row.get("case"), row.get("sample")))
            if row.get("case") in ("M3-03", "M3-04", "M3-08"):
                wrongly.append((row.get("case"), row.get("sample")))
if bad:
    print("denied_addition_refs differs from the reference on", len(bad), "replies, first:", bad[:3])
    sys.exit(1)
if wrongly:
    print("a thing the player named (coat, first-aid kit, broom) must not be dropped; it takes the repair path:", wrongly[:5])
    sys.exit(1)
if not NEEDED <= found:
    print("the three M3-01 coffee maker replies must each lose their addition; found", sorted(found))
    sys.exit(1)
if not 3 <= dropped <= 40:
    print("expected a handful of denied additions across the saved replies, got", dropped)
    sys.exit(1)
print(f"replayed {parsed} saved replies: {dropped} denied additions dropped, all equal to the reference")
