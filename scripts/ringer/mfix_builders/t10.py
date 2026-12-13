from common import *
SPEC = r'''TASK (fix two false alarms in scripts/mutation_gate.py). Running the gate on storygame/runtime/draft_pressure.py (lines 29 and 35 are `return None` inside functions that end with `return None`) printed `SURVIVED ... return-none: return None -> return None`: a mutant identical to the original can never be killed, so it is always reported. A second noise source: `return-none` on a function that returns a bool constant (`return False`) mutates `False` to `None`, which behaves the same in every `if`, so it always survives.
Fix in scripts/mutation_gate.py only:
1. Never generate a mutant whose mutated source text equals the original source text. This applies to every operator, not only return-none; do it once, centrally where mutants are collected, before they are counted (so `T` in the summary excludes them and `--list` does not show them).
2. `return-none` is not generated when the returned expression is a bool constant (`True`/`False`) or when it is a bare `return`; the `flip-constant` operator already covers bool constants.
3. Add a counter to the summary line when `--list` is not used: `mutation gate: killed K, survived S of T` stays exactly as is (tests and the spec rely on it); nothing else changes.
NEW TESTS (exact names, appended to tests/test_mutation_gate.py, same style as the existing ones, tmp git repo, exact assertions):
- test_a_return_none_that_is_already_none_is_not_a_mutant  (a function ending in `return None`: `--list` has no return-none line for that line)
- test_a_returned_bool_constant_gets_a_flip_but_no_return_none  (`return False`: `--list` has `flip-constant` and no `return-none` for that line)
- test_no_mutant_equals_the_original_text  (for a small module with several operators, every mutant's mutated text differs from its original text; assert via the report of a run that survivors never print `X -> X`)
'''
names=["test_a_return_none_that_is_already_none_is_not_a_mutant","test_a_returned_bool_constant_gets_a_flip_but_no_return_none","test_no_mutant_equals_the_original_text"]
allowed="^scripts/mutation_gate\\.py$|^tests/test_mutation_gate\\.py$"
m = manifest("t10", SPEC, "", allowed, "The gate no longer reports identical or bool-return mutants, and the new tests pass.", names, 2400)
write("t10", m)
