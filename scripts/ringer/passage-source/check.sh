#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^(storygame/story_source/|tests/|docs/)' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
[ -f tests/story_source/test_passage_source.py ] || { echo "tests/story_source/test_passage_source.py is missing"; exit 1; }
$PY -m ruff check .
$PY -m ruff format --check .
$PY -m pytest -q -p no:cacheprovider tests/story_source/test_passage_source.py
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/source.patch
git apply /tmp/claude-1000/s/515514090142/scratchpad/data.patch
cp /tmp/claude-1000/s/515514090142/scratchpad/accept_source.py tests/test_zz_accept.py
trap 'rm -f tests/test_zz_accept.py; git checkout -q -- data' EXIT
$PY -m storygame.runtime.entry_snapshots write
$PY -m storygame.runtime.sync_derived --check
$PY -m pytest -q -p no:cacheprovider tests/test_zz_accept.py
$PY scripts/quick_suite.py -- -n 16 -q -p no:cacheprovider
