from common import *
FILES = ["scripts/mutation_gate.py"]
SPEC = r'''TASK (second speed-up of the mutation gate; classification of killed/survived/error must not change). You own: scripts/mutation_gate.py and tests/test_mutation_gate.py (add tests to the existing file; do NOT add a new test file).
MEASURED: on the real gate for 43 mutants (2 new test files + 16 impacted files) the two NEW test files alone, run first, killed or broke 38 of 43 mutants in about 30 s; only 5 needed the other 16 files, and a mutant that needs them runs them on one worker for about 150 s. Today a mutant is first tried only against tests that killed an EARLIER mutant, so the first 8 mutants (one per job) all run the full list. More pytest workers per mutant were measured and are slower and wrong (nearly every mutant became an error), so do not touch --workers.
BUILD. Add an option `--first-tests PATH [PATH ...]` (argparse, default empty): test paths to try before anything else. In the mutant runner added last time (`_run_mutant` with the killer-ids pre-run in `_run_parallel`), the pre-run list for EVERY mutant becomes the first-tests followed by the learned killer ids (no duplicates, first-tests first), and the pre-run happens whenever that list is not empty (so even for the very first mutants). All rules of the existing pre-run stay: only returncode 1 from the pre-run counts as killed; any other outcome is discarded and the full list `--tests` runs exactly as today; a pre-run never decides survived or error. The first-tests are NOT removed from the full list. Without `--first-tests` behaviour is byte-for-byte what it is now. `--first-tests` is not required and does not replace `--tests`. The "gate timing" line stays as is (the count now includes first-tests kills).
EXACT NEW TESTS in tests/test_mutation_gate.py (names exact; write them first; follow the neighbouring tests' helpers and the recorder style of test_a_second_mutant_caught_by_the_same_test_skips_the_full_run):
- test_first_tests_are_tried_before_the_full_list_for_the_very_first_mutant (one job; a recorder wrapping `_run_pytest`; the first call lists only the first-tests; a mutant they kill never triggers a full-list call).
- test_first_tests_that_do_not_kill_fall_back_to_the_full_list (a mutant the first-tests do not kill is still reported SURVIVED or killed by the full list as before).
- test_results_match_with_and_without_first_tests_for_one_and_many_jobs (same SURVIVED/ERROR lines, same summary line, same exit code).
- test_first_tests_come_before_learned_killer_ids_without_duplicates (pure check of how the pre-run list is built; add a small pure helper if that is the easiest way).
Keep every test fast (under 10 s each) with tiny temporary repositories. Do not change any other file.
''' + "\n" + pack(FILES, ["_run_parallel", "_run_mutant", "main", "_parser"])
CHECK = r'''grep -q "first-tests" scripts/mutation_gate.py || { echo "scripts/mutation_gate.py must define --first-tests"; exit 1; }
timeout 400 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_mutation_gate.py -rs --durations=5 > $W/out/gate-tests.log 2>&1 || { tail -40 $W/out/gate-tests.log; exit 1; }
if grep -qi "skipped" $W/out/gate-tests.log; then echo "a mutation gate test was skipped"; tail -20 $W/out/gate-tests.log; exit 1; fi
tail -8 $W/out/gate-tests.log
'''
names = ["test_first_tests_are_tried_before_the_full_list_for_the_very_first_mutant", "test_first_tests_that_do_not_kill_fall_back_to_the_full_list", "test_results_match_with_and_without_first_tests_for_one_and_many_jobs", "test_first_tests_come_before_learned_killer_ids_without_duplicates"]
allowed = r"^scripts/mutation_gate\.py$|^tests/test_mutation_gate\.py$"
write("gatefast2", manifest("gatefast2", SPEC, CHECK, allowed, "--first-tests runs the new tests on every mutant before the full list; classification unchanged; four new tests pass; the whole gate test file passes.", names, 2400, 6))
