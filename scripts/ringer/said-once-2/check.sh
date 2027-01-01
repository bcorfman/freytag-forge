set -e
export PYTHONPATH=$PWD/packages/worldkeeper/src:$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/found-and-room.patch
cmp /home/bcorfman/dev/freytag-forge/scripts/ringer/said-once-2/test_found_and_room_accept.py tests/test_found_and_room_accept.py || { echo "acceptance test must be unchanged"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests packages
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests packages
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_found_and_room_accept.py tests/test_said_once.py tests/test_said_once_accept.py tests/test_cupboard_tidy.py tests/test_cupboard_put.py tests/test_left_things.py tests/test_background_things.py tests/test_concealment_repro.py tests/test_draft_wire.py tests/test_draft_request.py tests/test_prompt_budget.py tests/test_place_scoped_feed.py tests/test_scene_things_rule.py tests/test_bench_item_facts.py packages/worldkeeper
