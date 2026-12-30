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
assert len(rows) == 12, f"expected 12 moments, got {len(rows)}"
prose = Path(".plans/delgado-break-prose.md").read_text()
outline = Path(".plans/delgado-break-outline.md").read_text()
opus_lines = [l.strip() for l in prose.splitlines() if len(l.strip()) > 40 and not l.startswith("#")]
quoted = [q for q in re.findall(r'"([^"\n]{12,})"', outline)] + [l.lstrip("> *").rstrip("* ") for l in outline.splitlines() if l.startswith(">") and len(l) > 14]
for r in rows:
    text = r["system"] + "\n" + r["user"]
    assert r["opus"].strip(), f"{r['id']}: no Opus passage"
    assert len(r["user"]) > 300, f"{r['id']}: brief too thin"
    for q in quoted:
        assert q not in text, f"{r['id']}: outline sample line leaked: {q}"
    for l in opus_lines:
        assert l not in text, f"{r['id']}: Opus text leaked: {l[:60]}"
print("dry run ok")
P
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/prose_compare.patch
