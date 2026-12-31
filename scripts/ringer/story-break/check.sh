#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
allowed='^(storygame/story_package/(models|loader)\.py|storygame/runtime/draft_(checks|judge|pending|record)\.py|tests/test_draft_story_break\.py|tests/shard_durations\.json)$'
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev "$allowed" || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
[ -f tests/test_draft_story_break.py ] || { echo "tests/test_draft_story_break.py is missing"; exit 1; }
$PY -m ruff format $(git status --porcelain --untracked-files=all | cut -c4- | grep '\.py$')
$PY -m ruff check .
cp /tmp/claude-1000/s/515514090142/scratchpad/accept_story_break.py tests/test_zz_accept.py
trap 'rm -f tests/test_zz_accept.py' EXIT
$PY -m pytest -q -p no:cacheprovider tests/test_zz_accept.py tests/test_draft_story_break.py tests/test_draft_warnings.py tests/test_draft_checks.py
rm -f tests/test_zz_accept.py
$PY -m storygame.runtime.sync_derived --check
$PY scripts/quick_suite.py -- -n 16 -q -p no:cacheprovider
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/story_break.patch
