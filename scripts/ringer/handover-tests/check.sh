#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^tests/(test_handover_route\.py|shard_durations\.json)$' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
$PY -m ruff check .
$PY -m ruff format --check .
grep -c "^def test_" tests/test_handover_route.py | grep -Eq '^[3-9]' || { echo "need at least 3 tests"; exit 1; }
$PY -m pytest -q -p no:cacheprovider tests/test_handover_route.py
# the stall test must fail when the safety beat is missing
cp data/stories/continuity-initiative/source/scenes/1A.yaml /tmp/handover-1A.bak
trap 'cp /tmp/handover-1A.bak data/stories/continuity-initiative/source/scenes/1A.yaml' EXIT
$PY - <<'PYEOF'
import re
p = "data/stories/continuity-initiative/source/scenes/1A.yaml"
s = open(p).read()
s, n = re.subn(r"(?ms)^- id: card_unread_returned_1a\n.*?(?=^- id: )", "", s)
assert n == 1
open(p, "w").write(s)
PYEOF
if $PY -m pytest -q -p no:cacheprovider tests/test_handover_route.py >/dev/null 2>&1; then echo "tests still pass without the safety beat"; exit 1; fi
cp /tmp/handover-1A.bak data/stories/continuity-initiative/source/scenes/1A.yaml
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/routes.patch
