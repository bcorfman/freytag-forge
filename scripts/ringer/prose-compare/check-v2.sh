#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
S=/tmp/claude-1000/s/515514090142/scratchpad
F=scripts/ringer/prose-compare/compare.py
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev "^$F\$" || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
$PY -m ruff format $F
$PY -m ruff check $F
run() { env -u CLOUDFLARE_WORKER_URL -u CLOUDFLARE_WORKER_TOKEN $PY $F --dry-run "$@"; }
run --out $S/dry-v1
run --variant v2 --out $S/dry-v2
$PY - <<'Q'
import json, re
from pathlib import Path
S = Path("/tmp/claude-1000/s/515514090142/scratchpad")
old = json.loads((S / "dry-v1/requests.json").read_text())
new = json.loads((S / "dry-v2/requests.json").read_text())
assert len(old) == len(new) == 12, (len(old), len(new))
assert old[0]["system"].startswith("You narrate") and "60 to 150 words" in old[0]["system"], "default variant changed"
for a, b in zip(old, new):
    i = a["id"]
    assert b["id"] == i and b["opus"] == a["opus"], i
    assert b["system"].startswith("You are a novelist"), i
    assert "{sample}" not in b["system"] and "$" not in b["system"], f"{i}: sample not filled or placeholder left"
    sample = b["system"].split("---")[1].strip()
    assert len(sample) > 300 and "\n>" not in sample, f"{i}: voice sample missing or still quoted"
    assert b["system"] == new[0]["system"], i
    words = max(60, round(len(a["opus"].split()) / 10) * 10)
    assert b["user"] == a["user"] + f"\n\nLength: about {words} words.", f"{i}: user brief differs: {b['user'][-80:]!r} want {words}"
print("dry run ok")
Q
grep -q 'max_tokens' $F && grep -q '700' $F || { echo "v2 must send max_tokens 700"; exit 1; }
git add -A && git diff --cached > $S/prose_compare_v2.patch
