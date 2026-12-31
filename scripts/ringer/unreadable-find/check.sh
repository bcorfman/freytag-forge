set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
cp /home/bcorfman/dev/freytag-forge/scripts/ringer/unreadable-find/test_unreadable_find.py tests/test_unreadable_find.py
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/unreadable.patch
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests
if git diff --cached --name-only | grep -q '^data/'; then echo "story data must not change"; exit 1; fi
/home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 2>&1 | grep -E "^FAILED|passed|failed" | tail -20 > /tmp/unreadable.txt; cat /tmp/unreadable.txt
! grep -qE "[0-9]+ (failed|errors?)" /tmp/unreadable.txt
grep -q " passed" /tmp/unreadable.txt
