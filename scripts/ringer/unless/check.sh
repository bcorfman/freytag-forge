set -e
export PYTHONPATH=$PWD/packages/worldkeeper/src:$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/unless.patch
grep -q 'unless' data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "1A does not use unless"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check storygame tests packages
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check storygame tests packages
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_pacing_unless.py tests/test_branches_said_once_accept.py tests/test_complication_text_safety.py tests/test_repeatable_hold_window.py tests/test_said_once.py tests/test_handover_route.py tests/test_1a_*.py tests/test_1b_*.py tests/test_3c_*.py tests/story_source tests/test_story_golden.py tests/test_markdown_story_package.py tests/test_loader_pacing_producers.py tests/test_pacing_*.py tests/test_prompt_budget.py
