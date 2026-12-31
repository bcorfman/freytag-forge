set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/lucia-tests.patch
bad=$(git diff --cached --name-only | grep -v '^tests/' || true)
[ -z "$bad" ] || { echo "only tests may change: $bad"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check tests
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_entry_snapshots.py tests/test_markdown_story_package.py
