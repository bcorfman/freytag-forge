set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/ci-tests.patch
bad=$(git diff --cached --name-only | grep -Ev '^tests/test_(cloudflare_transport|draft_repair).py$' || true)
[ -z "$bad" ] || { echo "files outside the task: $bad"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check tests
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_cloudflare_transport.py tests/test_draft_repair.py
