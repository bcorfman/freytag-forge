set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/cast-sister.patch
cmp /home/bcorfman/dev/freytag-forge/scripts/ringer/cast-sister/test_cast_sister.py tests/test_cast_sister.py || { echo "tests/test_cast_sister.py must be the unchanged acceptance file"; exit 1; }
if git diff --cached --name-only | grep -q '^data/.*/source/'; then echo "story source must not change"; exit 1; fi
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_cast_sister.py tests/test_story_cast_draft.py tests/test_story_cast_loader.py tests/test_story_cast.py tests/test_story_cast_playthrough.py tests/test_regen_shard_durations.py
