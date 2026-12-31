#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
allowed='^(storygame/(story_package/(models|loader)|story_source/(c_world|convert_catalog|l1_root)|runtime/draft_[a-z_]+)\.py|tests/|docs/)'
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^(storygame/runtime/draft_judge\.py|tests/)' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
[ -f tests/test_draft_passage_state.py ] || { echo "tests/test_draft_passage_state.py is missing"; exit 1; }
$PY -m ruff check .
$PY -m ruff format --check .
cp /tmp/claude-1000/s/515514090142/scratchpad/accept_state.py tests/test_zz_accept.py
trap 'rm -f tests/test_zz_accept.py' EXIT
$PY -m pytest -q -p no:cacheprovider tests/test_zz_accept.py tests/test_draft_passage_state.py
rm -f tests/test_zz_accept.py
$PY -m storygame.runtime.sync_derived --check
$PY scripts/quick_suite.py -- -n 16 -q -p no:cacheprovider
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/state.patch
