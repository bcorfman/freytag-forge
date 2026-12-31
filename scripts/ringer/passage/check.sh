#!/usr/bin/env bash
set -euo pipefail
PY=/home/bcorfman/dev/freytag-forge/.venv/bin/python
export PYTHONPATH=$PWD TMPDIR=/tmp
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
allowed='^(storygame/(story_package/(models|loader)|runtime/(draft_request|draft_wire)|story_source/(c_world|convert_catalog|l1_root))\.py|tests/(test_draft_passage|story_source/test_passages)\.py|tests/shard_durations\.json|docs/story-authoring[^ ]*\.md)$'
extra=$(git status --porcelain --untracked-files=all | cut -c4- | grep -Ev "$allowed" || true)
[ -z "$extra" ] || { echo "files outside the allowed list: $extra"; exit 1; }
for f in tests/test_draft_passage.py tests/story_source/test_passages.py; do [ -f $f ] || { echo "$f is missing"; exit 1; }; done
$PY -m ruff format $(git status --porcelain --untracked-files=all | cut -c4- | grep '\.py$' || true)
$PY -m ruff check .
cp /tmp/claude-1000/s/515514090142/scratchpad/accept_passage.py tests/test_zz_accept.py
trap 'rm -f tests/test_zz_accept.py' EXIT
$PY -m pytest -q -p no:cacheprovider tests/test_zz_accept.py tests/test_draft_passage.py tests/story_source/test_passages.py
rm -f tests/test_zz_accept.py
$PY -m storygame.runtime.sync_derived --check
$PY scripts/quick_suite.py -- -n 16 -q -p no:cacheprovider
git add -A && git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/passage.patch
