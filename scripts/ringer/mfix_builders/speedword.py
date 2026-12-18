from light import *

# Owner, 2026-12-18: tests over 10 s are not permitted. Profiling the staller persona run (17 s with cProfile, 6.7 s plain)
# shows 850,000 re.search calls in storygame/runtime/knowledge.py::_input_referenced_entity_ids that build their pattern
# from each entity name on every call; the re module's 512-pattern cache thrashes (51,000 real compilations, 4.4 s).
# This is also real per-turn cost in the game.
SPEC = r'''TASK SPEEDWORD (no model or network call). Make the whole-word name matching in storygame/runtime/knowledge.py compile each pattern once. Edit only storygame/runtime/knowledge.py.

In `_input_referenced_entity_ids`, two places call `re.search(rf"(?<!\w){re.escape(X)}(?!\w)", folded_input)` with a pattern built from an entity surface form or a normalized scoped alias, once per entity form per turn. Python's re cache holds only 512 patterns, so these recompile constantly (51,000 compilations in one persona run).

Add a module-level helper decorated with `functools.cache` (import functools if needed), for example:

    @functools.cache
    def _whole_word_pattern(form: str) -> re.Pattern[str]:
        return re.compile(rf"(?<!\w){re.escape(form)}(?!\w)")

and use `_whole_word_pattern(form).search(folded_input)` in both places. Behaviour must be identical: same pattern text, same flags (none), same search semantics. Change nothing else: no other function, no other file, no new tests (existing tests cover the behaviour).
'''
CHECK = r'''grep -q "functools.cache" storygame/runtime/knowledge.py || { echo "no functools.cache helper found in storygame/runtime/knowledge.py"; exit 1; }
n=$(grep -cF 're.search(rf"(?<!\w){re.escape' storygame/runtime/knowledge.py || true)
[ "$n" -eq 0 ] || { echo "$n un-cached re.search whole-word calls remain in knowledge.py"; exit 1; }
timeout 1200 $PY -m pytest -q -p no:cacheprovider -n 6 --no-cov tests/test_knowledge_projection.py tests/test_persona_escalation.py tests/test_knowledge_leakage_matrix.py --run-nightly > $W/out/know.log 2>&1 || { tail -30 $W/out/know.log; echo "knowledge tests failed"; exit 1; }
tail -1 $W/out/know.log
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --durations=0 --durations-min=5.0 "tests/test_persona_escalation.py" > $W/out/pers.log 2>&1 || { tail -30 $W/out/pers.log; exit 1; }
slow=$(grep -E "^[0-9.]+s (call|setup) " $W/out/pers.log || true)
[ -z "$slow" ] || { echo "persona tests still take 5 s or more on one worker:"; echo "$slow"; exit 1; }
'''
light("speedword", SPEC, CHECK, r"^storygame/runtime/knowledge\.py$", "Whole-word entity name patterns are compiled once", [], roots=("tests",))
