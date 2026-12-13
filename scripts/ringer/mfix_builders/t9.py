from common import *
SPEC = r'''TASK (mutation gate: a check step that proves a task's new tests really pin the new code). Background: Ringer tasks add tests that pass but do not pin the behaviour. A hand run of nine deliberate breakages against the M6 pressure tests showed four survived (a removed `tentpole_fired` hold, a removed timer reset, a removed loader `raise`). Automate that: a script that makes small deliberate breakages ("mutants") ONLY on the lines a change added, runs the focused tests against each, and lists every mutant no test caught, so the worker can add the missing test.

New file scripts/mutation_gate.py (stdlib only, Python 3.12, `from __future__ import annotations`, typed, short functions). Usage:
  .venv/bin/python scripts/mutation_gate.py --base GITREF --tests PATH [PATH ...] [--exempt FILE.json] [--max-survivors N] [--max-mutants N] [--timeout SECONDS] [--workers N] [--paths PREFIX ...] [--list]
- Changed lines: run `git diff -U0 --no-color GITREF -- <paths>` (default --paths: storygame scripts) plus untracked .py files under those paths (treat every line of an untracked file as added); only `.py` files, never anything under tests/. The set of added line numbers per file is the only place a mutant may be made.
- Mutants (use `ast`; compute each replacement from the node's lineno/end_lineno/col_offset/end_col_offset, with columns being UTF-8 byte offsets, so only the node's source text is replaced and the file is otherwise byte-identical; a mutant is made only when the node STARTS on an added line; skip docstrings, annotations, `__future__` imports, and any line containing `# nomutate`). Operators, named exactly as printed in the report:
  1. `negate-condition`: the test of an `if`, `while` or conditional expression, and each `bool`-valued operand of a BoolOp, replaced by `(not (<original>))`.
  2. `condition-false` and `condition-true`: the test of an `if`/`while` replaced by `False` / `True`.
  3. `drop-operand`: for `a and b and c` / `a or b`, one mutant per operand dropping it (the rest joined with the same operator).
  4. `flip-constant`: `True` <-> `False`; an integer literal n -> n + 1 (skip 0 and 1 inside slices/subscripts); a string literal that contains "\n" -> the same string with every "\n\n" replaced by "\n" and every other "\n" removed (only strings with a newline are touched, so message text is not noise).
  5. `return-none`: `return <expr>` -> `return None` (skip when the expression already is `None` or the function is a generator).
  6. `delete-raise`: `raise ...` -> `pass` (keeping indentation).
  7. `delete-call-statement`: an expression statement that is a call (not a docstring) -> `pass`.
  A mutant that does not compile (`compile()` fails) is skipped silently and not counted.
- Running a mutant: write the mutated text to the real file, run `<sys.executable> -m pytest -q -p no:cacheprovider -x -n WORKERS <tests...>` (default workers 4; add `--no-cov`only if the repository's pytest config needs it: check pyproject/pytest.ini/conftest, do not guess) with the timeout, and ALWAYS restore the original bytes in a `finally` (also on KeyboardInterrupt/SIGTERM: install a handler that restores, then exits 130). A mutant is KILLED when pytest exits non-zero or times out, SURVIVED when pytest exits 0. Mutants run one at a time in deterministic order sorted by (file, line, column, operator). With more than --max-mutants (default 40) mutants, keep an evenly spaced deterministic subset and say `sampled N of M mutants`.
- Output: one line per survivor `SURVIVED <file>:<line> <operator>: <original text> -> <mutated text>` (original/mutated text shortened to 100 characters, newlines shown as \n), then `mutation gate: killed K, survived S of T` (T counts only mutants that compiled and ran). `--list` prints every mutant `<file>:<line> <operator>` and exits 0 without running tests.
- Exemptions: `--exempt FILE.json` holds a list of objects `{"file": "storygame/x.py", "text": "<original text>", "reason": "<why it cannot change behaviour>"}`. A survivor whose file AND original text match an entry is not counted (print `EXEMPT <file>:<line> <operator>: <reason>`); an entry with no reason is an error (exit 2).
- Exit code: 0 when survivors (after exemptions) <= --max-survivors (default 0), 1 when more, 2 on a usage or git error (print why).
- It must not leave the working tree changed: after every run `git diff` is byte-identical to before it started.
Document it with ONE short paragraph in docs/agent-workflow-guide.md at the end of "Working rules" (when to use it in a Ringer check, the survivor line format, and how exemptions work). Do not edit other docs.

NEW TESTS (exact names, new file tests/test_mutation_gate.py; each builds a tiny temporary git repository in tmp_path (git init, commit a base `pkg/calc.py` and `tests/test_calc.py`, then edit calc.py so the change is uncommitted) and runs the script through subprocess with cwd=tmp_path; keep each test fast; assert exact lines and exit codes):
- test_a_condition_no_test_pins_survives  (new function `def sign(n): if n > 0: return 1 ...` where the test only calls it with 5: the report contains a SURVIVED line for the `n > 0`-region on the added line and exit code 1)
- test_every_mutant_is_killed_when_the_tests_pin_the_behaviour  (tests assert both branches and the returned values: output ends with `mutation gate: killed T, survived 0 of T` and exit 0)
- test_only_added_lines_are_mutated  (an unchanged function in the same file never appears in `--list` output; a function on added lines does)
- test_the_working_tree_is_byte_identical_after_a_run  (file bytes and `git diff` output equal before and after, including after a run that has survivors)
- test_the_file_is_restored_when_the_gate_is_interrupted  (start the gate with a test that sleeps, send SIGTERM to the gate process, wait, and assert the file is byte-identical to the edited version and the exit code is 130)
- test_an_exemption_by_file_and_text_is_not_counted  (the same survivor is printed as EXEMPT, exit 0; an entry without a reason exits 2)
- test_max_survivors_sets_the_exit_code  (one survivor: exit 0 with --max-survivors 1, exit 1 with 0)
- test_a_delete_raise_mutant_is_generated_and_killed_by_a_test_that_expects_the_error
- test_a_newline_separator_mutant_changes_a_blank_line_into_one_newline  (a function returning f"{a}\n\n{b}" and a test asserting the exact text kill it; a test asserting only `in` survives it)
- test_mutants_that_do_not_compile_are_skipped
- test_sampling_keeps_an_evenly_spaced_deterministic_subset  (--max-mutants 3 prints `sampled 3 of M mutants`, and two runs list the same three)
'''
CHECK = r'''$PY scripts/mutation_gate.py --help > $W/out/help.log 2>&1 || { cat $W/out/help.log; exit 1; }
# a real end-to-end run on a tiny change in THIS repository: mutate a function we add, pin it with a good test, expect 0 survivors; then a weak test, expect >= 1 survivor
mkdir -p $W/out/probe
cat > storygame/_gate_probe.py <<'E'
def classify(value: int) -> str:
    if value > 3 and value < 10:
        return "mid"
    return "out"
E
cat > tests/test_gate_probe_good.py <<'E'
from storygame._gate_probe import classify

def test_good():
    assert classify(5) == "mid"
    assert classify(4) == "mid"
    assert classify(9) == "mid"
    assert classify(3) == "out"
    assert classify(10) == "out"
    assert classify(0) == "out"
E
$PY scripts/mutation_gate.py --base HEAD --tests tests/test_gate_probe_good.py --paths storygame/_gate_probe.py --workers 1 > $W/out/gate_good.log 2>&1 || { cat $W/out/gate_good.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_good.py; echo "good tests should kill every mutant"; exit 1; }
tail -1 $W/out/gate_good.log | grep -q "survived 0 of" || { cat $W/out/gate_good.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_good.py; echo "no summary line"; exit 1; }
cat > tests/test_gate_probe_weak.py <<'E'
from storygame._gate_probe import classify

def test_weak():
    assert classify(5) == "mid"
E
rm tests/test_gate_probe_good.py
if $PY scripts/mutation_gate.py --base HEAD --tests tests/test_gate_probe_weak.py --paths storygame/_gate_probe.py --workers 1 > $W/out/gate_weak.log 2>&1; then
  cat $W/out/gate_weak.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py; echo "a weak test must leave survivors (exit 1)"; exit 1
fi
grep -q "^SURVIVED storygame/_gate_probe.py:" $W/out/gate_weak.log || { cat $W/out/gate_weak.log; rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py; echo "no SURVIVED line for the weak test"; exit 1; }
rm -f storygame/_gate_probe.py tests/test_gate_probe_weak.py
if git status --porcelain | grep -q "_gate_probe"; then echo "probe files left behind"; exit 1; fi
'''
names=["test_a_condition_no_test_pins_survives","test_every_mutant_is_killed_when_the_tests_pin_the_behaviour","test_only_added_lines_are_mutated","test_the_working_tree_is_byte_identical_after_a_run","test_the_file_is_restored_when_the_gate_is_interrupted","test_an_exemption_by_file_and_text_is_not_counted","test_max_survivors_sets_the_exit_code","test_a_delete_raise_mutant_is_generated_and_killed_by_a_test_that_expects_the_error","test_a_newline_separator_mutant_changes_a_blank_line_into_one_newline","test_mutants_that_do_not_compile_are_skipped","test_sampling_keeps_an_evenly_spaced_deterministic_subset"]
allowed="^scripts/mutation_gate\\.py$|^tests/test_mutation_gate\\.py$|^tests/shard_durations\\.json$|^docs/agent-workflow-guide\\.md$"
m = manifest("t9", SPEC, CHECK, allowed, "scripts/mutation_gate.py mutates only added lines, lists survivors, restores files, and its own tests plus an end-to-end good/weak probe pass.", names, 3600)
write("t9", m)
