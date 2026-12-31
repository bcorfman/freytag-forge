#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^(storygame/story_package/gap_rules\.py|storygame/story_package/dependencies\.py|scripts/impact_report\.py|storygame/story_package/impact[a-z_]*\.py|tests/|docs/)' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
$PY -m ruff check .
$PY -m ruff format --check .
$PY -m pytest -q -p no:cacheprovider tests/test_situation_trace.py tests/test_world_model.py tests/test_impact_report.py tests/test_gap_rules.py
$PY -m storygame.runtime.sync_derived --check
$PY scripts/quick_suite.py -- -n 16 -q -p no:cacheprovider
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/checks.patch
