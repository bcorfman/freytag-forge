from common import *
SPEC = r'''TASK (make scripts/mutation_gate.py run mutants in parallel and never touch the real working tree). Today mutants run one at a time, each by rewriting the real source file and restoring it afterwards; `--workers` only sets pytest-xdist inside one mutant. A 62-mutant run took about 15 minutes, and a run in progress leaves the real tree modified (it once showed ` M storygame/runtime/draft_pressure.py` in git status while a patch was being applied).
Change, in scripts/mutation_gate.py:
1. New option `--jobs N` (default: min(4, os.cpu_count())): N mutants run at the same time, each in its OWN scratch copy of the repository, so the real tree is never written. Build the N copies once, up front, in a `tempfile.mkdtemp(prefix="mutgate.")` directory: copy the tracked files plus untracked non-ignored files (`git ls-files -z --cached --others --exclude-standard`) with `shutil.copy2`, skipping anything under `.plans`, `scripts/ringer`, `docs`, and symlink `.venv` (and any other top-level ignored directory the tests need: `node_modules` is not needed) to the real one. Each job owns one copy: for each mutant it writes the mutated file into its copy, runs pytest there with `cwd` set to the copy and `PYTHONPATH` set to the copy (plus `packages/worldkeeper/src` inside the copy, mirroring how the repository's tests are run: read pyproject/conftest to see what is needed, do not guess), then restores that one file from the original text. Use `concurrent.futures.ThreadPoolExecutor` (each mutant is a subprocess, so threads are enough) with each worker thread taking a copy from a queue.
2. `--workers` (pytest-xdist inside one mutant) now defaults to 1 and `-n` is only passed when it is greater than 1. Keep the flag.
3. Output order and content are unchanged: collect results, then print survivors sorted by (file, line, column, operator) exactly as before, and the `mutation gate: killed K, survived S of T` line. The `sampled N of M mutants` rule and the `--list` output do not change; `--list` must no longer require `--tests` (make `--tests` required only when not listing).
4. The scratch directory is removed in a `finally`; SIGTERM/KeyboardInterrupt still stops quickly (terminate the running subprocess children, remove the scratch directory, exit 130). The real tree stays byte-identical at every moment, not only at the end.
5. Keep every existing behaviour and exit code. The existing tests in tests/test_mutation_gate.py must keep passing; update them only where they assert the old in-place behaviour (for example the interruption test should now assert the real file never changed AND the scratch directory is gone).
Add ONE sentence to the paragraph about the gate in docs/agent-workflow-guide.md: runs are parallel (`--jobs`), in scratch copies.
NEW TESTS (exact names, appended to tests/test_mutation_gate.py, same tmp git repo style):
- test_the_real_tree_is_never_written_while_mutants_run  (the test file for the tmp repo records the real file's bytes from inside the test run: the tests read `Path(<real path>)` and assert it equals the original text; the gate must exit with the survivor/killed outcome unchanged)
- test_jobs_run_mutants_at_the_same_time  (two mutants whose tests each sleep 2 seconds and write a timestamp file; with `--jobs 2` the whole run takes under 3.6 seconds and the two intervals overlap; with `--jobs 1` they do not)
- test_results_are_identical_for_one_and_for_many_jobs  (same repo: the full output text is byte-identical for `--jobs 1` and `--jobs 3`)
- test_the_scratch_copies_are_removed_after_a_run_and_after_an_interrupt  (no `mutgate.` directory is left in the temp dir; set TMPDIR for the subprocess to a tmp_path to check)
- test_list_does_not_require_tests
Time every new test and report any over 10 seconds.
'''
CHECK = r'''# end-to-end on this repository: parallel run on a tiny probe must give the same output with jobs 1 and 3, and leave git status clean
cat > storygame/_gate_probe.py <<'E'
def classify(value: int) -> str:
    if value > 3 and value < 10:
        return "mid"
    return "out"
E
cat > tests/test_gate_probe_weak.py <<'E'
from storygame._gate_probe import classify

def test_weak():
    assert classify(5) == "mid"
E
git status --porcelain > $W/out/before.txt
$PY scripts/mutation_gate.py --base HEAD --tests tests/test_gate_probe_weak.py --paths storygame/_gate_probe.py --jobs 1 > $W/out/j1.log 2>&1 || true
$PY scripts/mutation_gate.py --base HEAD --tests tests/test_gate_probe_weak.py --paths storygame/_gate_probe.py --jobs 3 > $W/out/j3.log 2>&1 || true
git status --porcelain > $W/out/after.txt
cmp $W/out/before.txt $W/out/after.txt || { rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py; echo "git status changed during the runs"; exit 1; }
cmp $W/out/j1.log $W/out/j3.log || { diff $W/out/j1.log $W/out/j3.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py; echo "jobs 1 and jobs 3 differ"; exit 1; }
grep -q "^SURVIVED storygame/_gate_probe.py:" $W/out/j3.log || { cat $W/out/j3.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py; echo "weak test left no survivors"; exit 1; }
rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py
ls -d /tmp/mutgate.* > /dev/null 2>&1 && { echo "scratch copy left in /tmp"; exit 1; }
'''
names=["test_the_real_tree_is_never_written_while_mutants_run","test_jobs_run_mutants_at_the_same_time","test_results_are_identical_for_one_and_for_many_jobs","test_the_scratch_copies_are_removed_after_a_run_and_after_an_interrupt","test_list_does_not_require_tests"]
allowed="^scripts/mutation_gate\\.py$|^tests/test_mutation_gate\\.py$|^docs/agent-workflow-guide\\.md$|^tests/shard_durations\\.json$"
write("t12", manifest("t12", SPEC, CHECK, allowed, "The gate runs mutants in parallel in scratch copies, never writes the real tree, and gives identical output for any --jobs.", names, 3000))
