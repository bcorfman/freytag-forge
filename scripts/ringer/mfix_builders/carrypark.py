from light import *

# Owner, 2026-12-18: the whole-story carry-matrix search no longer finishes (the nightly shard that holds it hangs
# for an hour or more, and the dedicated carry-matrix workflow takes 1h24m and fails since 2026-12-17; it took
# 7 minutes on 2026-12-16). It is a whole-game route check, so it joins the story_in_flux set.
SPEC = r'''TASK CARRYPARK (no model or network call). Park the whole-story carry-matrix check until the story is locked. Two small changes, nothing else.

1. tests/test_carry_matrix.py: the test `test_whole_real_story_has_a_reachable_entry_state_for_every_scene` (marked `@pytest.mark.nightly`) runs `carry_matrix(package, mode="one_branch")` over the real story and no longer finishes. Add `@pytest.mark.story_in_flux` directly under the existing `@pytest.mark.nightly` line of that one test, with a one-line comment above the decorators: "Searches every route through the current story; re-enable with --run-in-flux once the story is locked." The `story_in_flux` marker and the `--run-in-flux` option already exist (see pyproject.toml and tests/conftest.py); do not change them. Touch no other test in the file.
2. .github/workflows/carry-matrix-nightly.yml: remove the `schedule:` trigger (the `schedule:` key and its cron entries) so the workflow runs only by `workflow_dispatch`, and put a YAML comment on the line above `on:` or inside it saying: "Scheduled runs are parked while the story is in flux; dispatch by hand." Keep the file otherwise byte-for-byte, and keep `workflow_dispatch` (add `workflow_dispatch:` if it is missing).

Validate YAML with .venv/bin/python -c "import yaml;yaml.safe_load(open('.github/workflows/carry-matrix-nightly.yml'))". Edit no other file.
'''
CHECK = r'''$PY -c "import yaml;d=yaml.safe_load(open('.github/workflows/carry-matrix-nightly.yml'));on=d.get('on', d.get(True));assert 'schedule' not in on and 'workflow_dispatch' in on, on;print('workflow ok')" || { echo "workflow trigger wrong"; exit 1; }
n=$(timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --collect-only tests/test_carry_matrix.py 2>&1 | grep -c "test_whole_real_story" || true)
[ "$n" -eq 0 ] || { echo "the whole-story test is still collected without --run-in-flux"; exit 1; }
m=$(timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --run-in-flux --collect-only tests/test_carry_matrix.py 2>&1 | grep -c "test_whole_real_story" || true)
[ "$m" -eq 1 ] || { echo "the whole-story test is not collected with --run-in-flux"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --run-nightly tests/test_carry_matrix.py > $W/out/cm.log 2>&1 || { tail -20 $W/out/cm.log; exit 1; }
tail -1 $W/out/cm.log
'''
light("carrypark", SPEC, CHECK, r"^tests/test_carry_matrix\.py$|^\.github/workflows/carry-matrix-nightly\.yml$", "The whole-story carry-matrix check is parked until the story is locked", [])
