set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/review.patch
bad=$(git diff --cached --name-only | grep -Ev '^(storygame/story_package/gap_rules.py|tests/test_(entry_snapshots|gap_rules|world_model).py)$' || true)
[ -z "$bad" ] || { echo "files outside the task: $bad"; exit 1; }
if grep -q "or _producer_records(package, fact_id, value):" storygame/story_package/gap_rules.py; then echo "the producer rule is still not narrowed to passages"; exit 1; fi
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests
/home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 2>&1 | grep -E "^FAILED|passed|failed" | tail -20 > /tmp/stage1-review.txt; cat /tmp/stage1-review.txt
! grep -qE "[0-9]+ (failed|errors?)" /tmp/stage1-review.txt
grep -q " passed" /tmp/stage1-review.txt
