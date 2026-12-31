set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/stage1-pins.patch
ALLOWED='^(storygame/story_package/gap_rules.py|tests/test_(audit_unbound_item|hidden_bench_discovery|markdown_story_package|gap_rules|entry_snapshots|scene_relative_pacing|story_golden|voiceable_knowledge|world_model).py)$'
bad=$(git diff --cached --name-only | grep -Ev "$ALLOWED" || true)
if [ -n "$bad" ]; then echo "files outside the task: $bad"; exit 1; fi
if git diff --cached -U0 | grep -E '^\+.*(pytest\.mark\.skip|pytest\.skip|xfail)'; then echo "tests were skipped"; exit 1; fi
/home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 2>&1 | grep -E "^FAILED|passed|failed" | tail -30 > /tmp/stage1-suite.txt; cat /tmp/stage1-suite.txt
if grep -qE "[0-9]+ (failed|errors?)" /tmp/stage1-suite.txt; then exit 1; fi
grep -q " passed" /tmp/stage1-suite.txt
