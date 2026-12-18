from light import *

# Owner, 2026-12-18: "do the 20 slowest files first". Eight of the 20 run the whole real story (recovery, canon
# journey, exit audits, narration corpus, committed reveal expectations); they pin routes the story changes still move,
# so they join the story_in_flux set instead of being deleted.
SPEC = r'''TASK SLOW20PARK (no model or network call). Park eight whole-story test files behind the existing story_in_flux marker. Nothing else.

The marker `story_in_flux` and the option `--run-in-flux` already exist (pyproject.toml, tests/conftest.py); other files already use it as a module-level `pytestmark = pytest.mark.story_in_flux` (see tests/test_game_path_journeys.py for the exact form and its comment). Do not change them. In each of these files add the same module-level mark with a one-line comment above it saying "Runs the whole real story; re-enable with --run-in-flux once the story is locked.":
- tests/test_recovery_after_choice.py
- tests/test_narration_corpus.py
- tests/test_exit_audit.py
- tests/test_audit_budget_branches.py
- tests/test_canon_journey.py
- tests/test_spine_expected_reveals.py
- tests/test_stall_exit_audit.py
- tests/test_game_path_completion.py

If a file already defines `pytestmark`, turn it into a list that also holds story_in_flux. Add `import pytest` only if the file lacks it. Touch no other file and no other line.
'''
CHECK = r'''for f in tests/test_recovery_after_choice.py tests/test_narration_corpus.py tests/test_exit_audit.py tests/test_audit_budget_branches.py tests/test_canon_journey.py tests/test_spine_expected_reveals.py tests/test_stall_exit_audit.py tests/test_game_path_completion.py; do grep -q "story_in_flux" "$f" || { echo "not marked: $f"; exit 1; }; done
n=$(timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --collect-only tests/test_recovery_after_choice.py tests/test_narration_corpus.py tests/test_exit_audit.py tests/test_audit_budget_branches.py tests/test_canon_journey.py tests/test_spine_expected_reveals.py tests/test_stall_exit_audit.py tests/test_game_path_completion.py 2>&1 | grep -c "::" || true)
[ "$n" -eq 0 ] || { echo "still collected without --run-in-flux: $n tests"; exit 1; }
m=$(timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-in-flux --collect-only tests/test_recovery_after_choice.py tests/test_narration_corpus.py tests/test_exit_audit.py tests/test_audit_budget_branches.py tests/test_canon_journey.py tests/test_spine_expected_reveals.py tests/test_stall_exit_audit.py tests/test_game_path_completion.py 2>&1 | grep -c "::" || true)
[ "$m" -gt 20 ] || { echo "too few collected with --run-in-flux: $m"; exit 1; }
echo "parked $m tests"
'''
light("slow20park", SPEC, CHECK, r"^tests/test_[a-z0-9_]+\.py$", "Eight whole-story test files are parked behind --run-in-flux", [])

# The standard check runs every changed test file; once parked they are all deselected ("no tests ran", exit 5).
# Run them with --run-in-flux so the harness still executes them.
import json, pathlib
_p = pathlib.Path(__file__).resolve().parent.parent / "mfix-slow20park-manifest.json"
_t = _p.read_text()
assert "-n 6 $run_now" in _t
_p.write_text(_t.replace("-n 6 $run_now", "-n 6 --run-in-flux $run_now"))
