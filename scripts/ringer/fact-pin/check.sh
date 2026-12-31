#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev '^tests/test_markdown_story_package\.py$' || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
git diff tests/test_markdown_story_package.py | grep -q '^+.*"card_handed_over"' || { echo "card_handed_over was not added to the list"; exit 1; }
git diff tests/test_markdown_story_package.py | grep -q '^-.*assert' && { echo "an assertion was removed"; exit 1; }
$PY -m pytest -q -p no:cacheprovider tests/test_markdown_story_package.py
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/pin.patch
