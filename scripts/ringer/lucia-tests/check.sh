set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/lucia-tests.patch
bad=$(git diff --cached --name-only | grep -v '^tests/' || true)
[ -z "$bad" ] || { echo "only tests may change: $bad"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff check tests
/home/bcorfman/dev/freytag-forge/.venv/bin/ruff format --check tests
timeout 600 /home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n 16 tests/test_unreadable_find.py tests/test_handover_route.py tests/test_draft_passage.py tests/test_draft_passage_state.py tests/test_draft_passage_tells.py tests/test_draft_story_break.py tests/test_draft_reply_check.py tests/test_entry_snapshots.py tests/test_gap_rules.py tests/test_markdown_story_package.py tests/test_world_model.py tests/test_voiceable_knowledge.py tests/test_hidden_bench_discovery.py tests/test_scene_relative_pacing.py tests/test_story_golden.py tests/test_report_telemetry.py tests/test_package_view_scope.py tests/test_story_names.py tests/test_story_cast.py tests/test_audit_unbound_item.py tests/test_complication_text_safety.py tests/test_pacing_links_story.py tests/test_scene_wants.py
