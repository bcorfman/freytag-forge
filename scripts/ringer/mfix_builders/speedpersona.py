from speed5 import RULES, check as _unused  # noqa: F401  (importing speed5 rewrites its manifests; harmless)
from light import *

SPEC = r'''TASK SPEEDPERSONA (no model or network call). tests/test_persona_escalation.py is slow: its module-scoped fixture `summaries` runs all three personas (storygame.personas.run_persona for thorough, staller and wrong_lead) in the setup of whichever test needs it first, 14 s on one worker (39 s under CI load). That setup phase must come under 6.0 s per test on one worker. Edit only tests/test_persona_escalation.py.

Change it so each test runs only the persona(s) it needs, computed lazily and cached per persona for the module (for example a module-level dict plus a fixture or helper `summary_for(name)` that calls run_persona once per name on first use). Then split `test_persona_real_runs_complete` into a test parametrized over the persona names whose assertions are exactly the existing ones applied per persona: every persona's summary contains the keys {"resolution_complete", "scenes"}; for "staller" and "wrong_lead" scene 1C has turns_to_exit == 8 and costs_applied == []. Keep every assertion, keep both `@pytest.mark.nightly` markers, keep test_persona_cli_writes_json unchanged, and do no work at import time beyond what the file already does.
''' + RULES.replace("Only edit the named test files", "Only edit tests/test_persona_escalation.py").replace("4.0 s", "6.0 s")
CHECK = r'''timeout 900 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --durations=0 --durations-min=6.0 tests/test_persona_escalation.py > $W/out/speed.log 2>&1 || { tail -40 $W/out/speed.log; echo "tests failed"; exit 1; }
tail -1 $W/out/speed.log
n=$($PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --collect-only tests/test_persona_escalation.py 2>/dev/null | grep -c "::")
[ "$n" -ge 7 ] || { echo "expected at least 7 cases (3 serializable + 1 cli + 3 real-run personas), got $n"; exit 1; }
slow=$(grep -E "^[0-9.]+s (call|setup|teardown) " $W/out/speed.log || true)
[ -z "$slow" ] || { echo "still 6.0 s or more on one worker:"; echo "$slow"; exit 1; }
'''
light("speedpersona", SPEC, CHECK, r"^tests/test_persona_escalation\.py$", "test_persona_escalation tests all run under 6 s", [])
