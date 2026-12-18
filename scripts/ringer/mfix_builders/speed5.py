from light import *

# Owner, 2026-12-18: "Over 10 second tests are not permitted; you have to figure out how to optimize them." The full
# parallel run showed five tests over 10 s and several near it. Target: every test (setup, call) under 4 s on one worker.
RULES = r'''
Rules for this task:
- Make the named slow tests faster WITHOUT reducing what they check: keep every test, every parametrized case and every assertion (a test may be restructured, may share an expensive result through a module- or session-scoped fixture or a cached helper, may stop repeating identical work, and may use a smaller copy of the data ONLY if the assertion is about the code and not about that data). Never delete or weaken an assertion, never add skip/xfail/nightly markers, and never change storygame/ production code.
- First PROFILE: run the slow tests with `TMPDIR=/tmp $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --durations=0 --durations-min=1 <files>` and use cProfile (`$PY -X importtime` is not needed) on the slowest one to see where the time goes. Fix the biggest repeated cost first (typical causes: reloading or recompiling the whole story for each test or each CLI call, copying the whole story tree for each parametrized case, regenerating the same snapshot twice, real sleeps that can be shorter).
- Forbidden shortcuts (a first attempt used them and was rejected): (1) no heavy work at import time or module level: any shared result must be built lazily inside a fixture (session- or module-scoped) or a lazily called `functools.cache` helper, so the cost shows in the first test that needs it and collection stays instant; (2) never monkeypatch storygame code to return canned data, stored snapshots or smaller counts (for example replacing `_canonical_entries`, `_prefix_count` or `compile_source_tree`) in a way that stops a test exercising the code it is named for: a test that regenerates, recompiles or recomputes something must still do it; (3) no autouse fixture that changes behaviour for tests that do not need it; (4) shared results must be deep-copied or never mutated.
- Allowed: reuse one computed result across the tests that only read it; avoid computing the same thing twice inside one test when the test's assertion does not need two computations (but a test that asserts two runs are identical must still do two runs); a narrowly scoped monkeypatch inside ONE test when that test's own assertion is about the final result and not the skipped intermediate step.
- Target: no setup or call phase of any test in the named files takes 4.0 s or more on one worker. Report the before and after times of each test you changed in your final message.
- Only edit the named test files (plus tests/conftest.py ONLY if a shared fixture truly belongs there; say so). Do not edit tests/shard_durations.json.
'''
def check(files, label):
    f = " ".join(files)
    return rf'''timeout 900 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --durations=0 --durations-min=4.0 {f} > $W/out/speed.log 2>&1 || {{ tail -40 $W/out/speed.log; echo "tests failed"; exit 1; }}
tail -1 $W/out/speed.log
slow=$(grep -E "^[0-9.]+s (call|setup|teardown) " $W/out/speed.log || true)
[ -z "$slow" ] || {{ echo "still 4.0 s or more on one worker:"; echo "$slow"; exit 1; }}
'''
def make(key, files, what, verified):
    spec = f"TASK {key.upper()} (no model or network call). {what}\n\nFiles you may edit: " + ", ".join(files) + "\n" + RULES
    light(key, spec, check(files, key), r"^tests/[a-z0-9_/]+\.py$", verified, [])

make("speedcmdnew", ["tests/story_source/test_cmd_new.py"],
     "tests/story_source/test_cmd_new.py is slow: test_new_beat_at_turn_passes_compiled_position_for_every_story_scene[1A] takes about 7 s and [1C] about 5 s on one worker (18 s under CI load); several other tests in the file take 4 to 6 s.",
     "test_cmd_new.py tests all run under 4 s")
make("speedmutation", ["tests/test_mutation_gate.py"],
     "tests/test_mutation_gate.py is slow: test_jobs_run_mutants_at_the_same_time takes about 7 s (11 s under CI load), test_a_baseline_slower_than_the_old_default_timeout_still_passes about 6 s, test_results_match_with_and_without_first_tests_for_one_and_many_jobs about 4.5 s. Some use real time.sleep calls and wall-clock bounds; a shorter sleep with proportionally scaled bounds keeps the property tested (that mutants really run at the same time with --jobs 2 and one after another with --jobs 1) but keep the margins robust on a loaded machine.",
     "test_mutation_gate.py tests all run under 4 s")
make("speedentry", ["tests/test_entry_snapshots.py", "tests/test_entry_snapshot_errors.py", "tests/test_canonical_entry_path.py", "tests/test_three_c_prefix.py"],
     "These four files share expensive work on the real story (building the canonical entry path, regenerating entry snapshots, loading the 3C prefix state): test_entry_snapshots.py::test_regenerating_snapshots_twice_is_byte_identical and test_committed_snapshots_are_clean_and_list_optional_chains take 11 s under CI load (4 s on one worker), test_canonical_entry_path.py tests take 7 to 8 s under load, and the test_three_c_prefix.py setup fixture takes 9 s under load. Look for the same canonical path or snapshot set being rebuilt in many tests; a session-scoped or module-scoped cached result that tests only read (and never mutate) is the usual fix.",
     "entry snapshot, canonical path and 3C prefix tests all run under 4 s")
make("speedaudit", ["tests/test_audit_budget.py"],
     "tests/test_audit_budget.py::test_report_is_deterministic takes about 5.6 s on one worker (13 s under CI load) because it builds the same report repeatedly; test_established_knowledge_makes_the_deep_prompt_longer takes about 6 s under load.",
     "test_audit_budget.py tests all run under 4 s")
