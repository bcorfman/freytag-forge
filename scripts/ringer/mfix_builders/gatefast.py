from common import *
FILES = ["scripts/mutation_gate.py"]
SPEC = r'''TASK (speed up the mutation gate's slow tail; no behaviour change in what counts as killed or survived). You own: scripts/mutation_gate.py and tests/test_mutation_gate.py (add tests to the existing file; do NOT add a new test file).
MEASURED PROBLEM (idle 16-core machine, real gate on 43 mutants against 18 test files): 8 mutant jobs are busy until about 110 s, then ONE mutant runs alone, one core, for about 150 s; the gate ends at 271 s. The mutant timeout was 486 s, so it is not a timeout. Each mutant runs the whole test list on one pytest worker, which takes about 160 s serially (the 8-worker baseline takes 20 s); a mutant that only a late test catches runs the longest, and the last mutant picked leaves the other 7 jobs idle. Most mutants in the same function are caught by the same test.
BUILD (killer-first pre-run). In `_run_parallel`'s mutant workers (see `_run_mutant`, `_run_pytest`, `_make_scratch_copies` and `run_worker`): 
1. Add a pure function `_failed_test_ids(output: str) -> list[str]` that returns the test node ids from pytest's short-summary lines that start with "FAILED " (the id is the text after "FAILED " up to " - " or the end of the line), in order, without duplicates.
2. Keep one shared, thread-safe record of "killer ids": whenever a mutant's FULL run ends with returncode 1, add its failed test ids (most recent first, no duplicates, at most 8 kept).
3. Before a mutant's full run, if the record is not empty, first run pytest on ONLY the killer ids (one worker, the same timeout, same scratch copy, same mutation applied). If that pre-run's returncode is 1 the mutant is KILLED: return that result and skip the full run. For ANY other outcome of the pre-run (0, 2, 5, a timeout, anything) discard it and run the full test list exactly as today. The pre-run must never decide survived or error.
4. Everything that classifies results in `main` stays as it is: the exit code, every existing output line (SURVIVED, ERROR, EXEMPT, killed/survived summary line, baseline line) are byte-for-byte as before for the same inputs. Add exactly ONE new output line printed just before the final "mutation gate: ..." summary line, in the form `gate timing: baseline <s> s, mutants <s> s, <k> of <n> mutants killed by the pre-run`. Existing tests that read the last line of output must still pass unchanged.
EXACT NEW TESTS in tests/test_mutation_gate.py (names exact; write them first; follow the neighbouring tests' helpers `_changed_repo`, `_run`, `_sign_test`):
- test_failed_test_ids_come_from_the_short_summary_lines (pure function: duplicates removed, order kept, lines without FAILED ignored, id cut at " - ").
- test_a_second_mutant_caught_by_the_same_test_skips_the_full_run (monkeypatch `scripts.mutation_gate._run_pytest` with a recorder that wraps the real one and records the test list of each call; use one job; two mutants killed by the same test; assert the full list was run once and the later mutant was killed through a call that listed only that test).
- test_a_survivor_still_runs_the_full_list_after_a_pre_run (the survivor is reported SURVIVED, exit code unchanged).
- test_a_pre_run_that_does_not_fail_falls_back_to_the_full_list (recorder returns returncode 0, then 2, then None for the pre-run call; the mutant result must equal what the full run gives).
- test_results_match_with_one_job_and_with_many_after_the_pre_run (several mutants; same killed/survived lines and exit code for --jobs 1 and --jobs 4, same as the old behaviour).
- test_the_timing_line_comes_before_the_summary_line (the line exists once, the last line is still the summary).
Keep every test fast (under 10 s each) by using tiny temporary repositories like the neighbours. Do not change any other file.
''' + "\n" + pack(FILES, ["_run_parallel", "_run_mutant", "_run_pytest", "main"])
CHECK = r'''grep -q "_failed_test_ids" scripts/mutation_gate.py || { echo "scripts/mutation_gate.py must define _failed_test_ids"; exit 1; }
if git diff --quiet HEAD -- scripts/mutation_gate.py; then echo "scripts/mutation_gate.py was not changed"; exit 1; fi
timeout 400 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_mutation_gate.py -rs --durations=5 > $W/out/gate-tests.log 2>&1 || { tail -40 $W/out/gate-tests.log; exit 1; }
if grep -qi "skipped" $W/out/gate-tests.log; then echo "a mutation gate test was skipped"; tail -20 $W/out/gate-tests.log; exit 1; fi
tail -8 $W/out/gate-tests.log
'''
names = ["test_failed_test_ids_come_from_the_short_summary_lines", "test_a_second_mutant_caught_by_the_same_test_skips_the_full_run", "test_a_survivor_still_runs_the_full_list_after_a_pre_run", "test_a_pre_run_that_does_not_fail_falls_back_to_the_full_list", "test_results_match_with_one_job_and_with_many_after_the_pre_run", "test_the_timing_line_comes_before_the_summary_line"]
allowed = r"^scripts/mutation_gate\.py$|^tests/test_mutation_gate\.py$"
m = manifest("gatefast", SPEC, CHECK, allowed, "The mutation gate tries the tests that killed earlier mutants first; classification and output lines are unchanged; six new tests pass; the whole gate test file passes.", names, 2400, 6)
write("gatefast", m)
