set -e
export PYTHONPATH=$PWD/packages/worldkeeper/src:$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/take-once.patch
cmp /home/bcorfman/dev/freytag-forge/scripts/ringer/take-once/test_take_once_accept.py tests/test_take_once_accept.py || { echo "acceptance test must be unchanged"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests packages
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests packages
timeout 300 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_take_once_accept.py tests/test_cupboard_put.py tests/test_cupboard_opens.py tests/test_cupboard_tidy.py tests/test_draft_opens.py tests/test_draft_opens_offer.py tests/test_draft_turn.py tests/test_left_things.py tests/test_said_once.py
