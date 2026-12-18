from light import *

# Owner, 2026-12-18: tests over 10 s are not permitted. Profiling the staller persona run (17 s with cProfile, 6.7 s plain)
# shows 850,000 re.search calls in storygame/runtime/knowledge.py::_input_referenced_entity_ids that build their pattern
# from each entity name on every call; the re module's 512-pattern cache thrashes (51,000 real compilations, 4.4 s).
# This is also real per-turn cost in the game.
SPEC = r'''TASK SPEEDWORD (no model or network call). Make dynamic whole-word name matching compile each pattern once. Edit only storygame/runtime/knowledge.py, storygame/runtime/cloudflare.py and storygame/runtime/recent_cue.py.

Per turn the game builds a regular expression from each entity name, alias or surface form and searches with it, once per form: `re.search(rf"(?<!\w){re.escape(form)}(?!\w)", text)` and similar. Python's re module caches only 512 patterns, so these recompile constantly (a profile of one persona run shows 330,000 compile calls, 60,000 real compilations, about 6 s of 15). Known call sites (fix every one of this class in these three files):
- storygame/runtime/knowledge.py `_input_referenced_entity_ids` (two re.search calls)
- storygame/runtime/cloudflare.py: `_auto_attribute_committed_knowledge` (re.search with `normalized_term`), the generator near line 1103 (`surface` with re.IGNORECASE), line ~904 (`name` with an optional possessive, re.IGNORECASE), and `_speaker_present_in_prose` / the loop near lines 266-285 (`\b{re.escape(alias.casefold())}\b` and the longer action pattern)
- storygame/runtime/recent_cue.py line ~100 (`form`)

In each of the three modules add one module-level helper, for example:

    @functools.cache
    def _compiled(pattern: str, flags: int = 0) -> re.Pattern[str]:
        return re.compile(pattern, flags)

(import functools if the module lacks it) and change each such call from `re.search(PATTERN, text[, flags])` to `_compiled(PATTERN, flags).search(text)` with the very same PATTERN string and flags. Behaviour must be identical. Change nothing else: no other function, no other file, no new tests (existing tests cover the behaviour). Fixed patterns written as plain string literals are already cached by re; leave them alone.
'''
CHECK = r'''for f in storygame/runtime/knowledge.py storygame/runtime/cloudflare.py storygame/runtime/recent_cue.py; do
  grep -q "functools" $f || { echo "$f has no functools-cached pattern helper"; exit 1; }
  n=$(grep -cE 're\.search\(\s*rf?"[^"]*\{re\.escape' $f || true)
  [ "$n" -eq 0 ] || { echo "$f still has $n un-cached re.search calls built from re.escape"; grep -nE 're\.search\(\s*rf?"[^"]*\{re\.escape' $f; exit 1; }
done
timeout 1500 $PY -m pytest -q -p no:cacheprovider -n 6 --no-cov --run-nightly tests/test_knowledge_projection.py tests/test_persona_escalation.py tests/test_knowledge_leakage_matrix.py tests/test_cloudflare*.py tests/test_recent_cue*.py > $W/out/know.log 2>&1 || { tail -30 $W/out/know.log; echo "tests failed"; exit 1; }
tail -1 $W/out/know.log
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --durations=0 --durations-min=4.5 "tests/test_persona_escalation.py" > $W/out/pers.log 2>&1 || { tail -30 $W/out/pers.log; exit 1; }
slow=$(grep -E "^[0-9.]+s (call|setup) " $W/out/pers.log || true)
[ -z "$slow" ] || { echo "persona tests still take 4.5 s or more on one worker:"; echo "$slow"; exit 1; }
'''
light("speedword", SPEC, CHECK, r"^storygame/runtime/(knowledge|cloudflare|recent_cue)\.py$", "Dynamic whole-word name patterns are compiled once", [], roots=("tests",))
