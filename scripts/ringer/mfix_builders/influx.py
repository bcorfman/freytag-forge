from light import *

# Owner, 2026-12-18: whole-game journey checks that pin the route through the current 1A reveals break on every story
# edit. Park them behind a flag until the story is locked; nothing is deleted.
SPEC = r'''TASK INFLUX (no model or network call). Quarantine route-bound tests behind an opt-in flag, and fix one stale docs path. Four small changes, nothing else.

1. pyproject.toml: in the pytest `markers` list (right after the `nightly:` line) add: "story_in_flux: whole-game journey check that pins the route through the current story; skipped unless --run-in-flux, re-enable once the story is locked".
2. tests/conftest.py: in `pytest_addoption` add `group.addoption("--run-in-flux", action="store_true", help="Include tests marked story_in_flux.")`. In `pytest_collection_modifyitems`, right after the existing nightly block and before the `if not hasattr(config, "workerinput")` line, add the same deselect pattern for items whose closest marker is `story_in_flux` when `--run-in-flux` is not given (call `config.hook.pytest_deselected` and filter `items[:]`, exactly like the nightly block). Do not touch the rest of the file.
3. Mark three whole files with a module-level `pytestmark`: tests/test_game_path_journeys.py, tests/test_journey_prefix_equivalence.py, tests/test_evidence_gap_journeys.py. Read each file first. If it already defines `pytestmark`, extend it into a list that keeps the existing marks and adds `pytest.mark.story_in_flux`; otherwise add `pytestmark = pytest.mark.story_in_flux` after the imports (add `import pytest` only if missing). Add a one-line comment above it: "Pins the route through the current story; re-enable with --run-in-flux once the story is locked."
4. tests/test_trailing_pacing_events.py line ~192: the path `docs/markdown-story-authoring/pacing-and-incidents.md` moved to `docs/story-authoring/pacing-and-incidents.md`. Change only that path string.
5. docs/testing-runbook/local-checks.md: in section 1 add ONE short sentence (no dates, no counts) after the sentence "PR CI skips tests marked `nightly`; the nightly workflow runs them.": "Tests marked `story_in_flux` pin the route through the current story and are skipped unless you pass `--run-in-flux`."

Do not edit any other file. No story data, no runtime code, no test bodies.
'''
CHECK = r'''for f in tests/test_game_path_journeys.py tests/test_journey_prefix_equivalence.py tests/test_evidence_gap_journeys.py; do
  n=$(timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --collect-only $f 2>&1 | grep -c "::" || true)
  [ "$n" -eq 0 ] || { echo "$f still collects $n tests without --run-in-flux"; exit 1; }
  m=$(timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --run-in-flux --collect-only $f 2>&1 | grep -c "::" || true)
  [ "$m" -gt 0 ] || { echo "$f collects nothing even with --run-in-flux"; exit 1; }
done
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly tests/test_trailing_pacing_events.py > $W/out/tpe.log 2>&1 || { tail -20 $W/out/tpe.log; exit 1; }
tail -1 $W/out/tpe.log
grep -q "story_in_flux" pyproject.toml docs/testing-runbook/local-checks.md || { echo "marker or doc line missing"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 --no-cov tests/test_architecture_boundaries.py tests/test_shard_balance.py tests/test_quick_suite.py > $W/out/misc.log 2>&1 || { tail -20 $W/out/misc.log; exit 1; }
tail -1 $W/out/misc.log
'''
light("influx", SPEC, CHECK, r"^pyproject\.toml$|^tests/conftest\.py$|^tests/test_(game_path_journeys|journey_prefix_equivalence|evidence_gap_journeys|trailing_pacing_events)\.py$|^docs/testing-runbook/local-checks\.md$", "Route-bound whole-game journey tests are parked behind --run-in-flux", [])
