#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^tests/(test_complication_text_safety|test_pacing_links_story)\.py$' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
git diff tests | grep -q '^-.*assert' && { echo "an assertion was removed or changed"; exit 1; }
git diff tests | grep -q '^+.*skip\|^+.*xfail' && { echo "do not skip tests"; exit 1; }
git diff tests/test_pacing_links_story.py | grep -q '^+.*"card_unread_returned_1a"' || { echo "new delivery pin missing"; exit 1; }
$PY -m ruff check .
$PY -m ruff format --check .
$PY -m pytest -q -p no:cacheprovider tests/test_complication_text_safety.py tests/test_pacing_links_story.py
$PY -m pytest -q --no-cov -p no:cacheprovider -n 16
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/pins2.patch
