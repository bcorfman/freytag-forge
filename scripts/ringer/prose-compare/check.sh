#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^scripts/ringer/prose-compare/compare\.py$' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
F=scripts/ringer/prose-compare/compare.py
[ -f $F ] || { echo "$F is missing"; exit 1; }
$PY -m ruff format $F
$PY -m ruff check $F
env -u CLOUDFLARE_WORKER_URL -u CLOUDFLARE_WORKER_TOKEN $PY $F --dry-run --out /tmp/claude-1000/s/515514090142/scratchpad/dry
$PY - <<'P'
import json, re
from pathlib import Path
rows = json.loads(Path("/tmp/claude-1000/s/515514090142/scratchpad/dry/requests.json").read_text())
assert len(rows) == 12, len(rows)
prose = Path(".plans/delgado-break-prose.md").read_text()
opus_lines = [l.lstrip("> ").strip() for l in prose.splitlines() if l.startswith(">") and len(l) > 45]
for r in rows:
    text = r["system"] + r["user"]
    assert "$" not in r["user"] and "$" not in r["opus"], f"{r['id']}: placeholder left"
    assert r["opus"].strip() and len(r["user"]) > 300, r["id"]
    assert not re.search(r"(?m)^- If ", r["user"]), f"{r['id']}: unresolved condition"
    assert "## " not in r["user"], f"{r['id']}: outline text still included"
    for l in opus_lines:
        assert l not in text, f"{r['id']}: Opus text leaked: {l[:60]}"
by = {r["id"]: r["user"] for r in rows}
assert "rifle" in by["van_doors"] and "grey blankets" in by["van_doors"]
assert "has read the card" not in by["warning"] and "Present" in by["warning"]
print("dry run ok")
P
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/prose_compare2.patch
