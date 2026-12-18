from light import *

# Owner, 2026-12-18: tests over 10 s are not permitted. The staller persona run (4.8 s on one worker, 13 s under CI load)
# spends 3.3 s in `_input_referenced_entity_ids`, which `KnowledgeProjector.project` computes three times per call with
# identical arguments (via _committed_for, _rested_ids and _referenced_established_ids).
SPEC = r'''TASK SPEEDONCE (no model or network call). In storygame/runtime/knowledge.py, compute the player-input entity references once per `KnowledgeProjector.project` call instead of three times. Edit only storygame/runtime/knowledge.py.

`project` calls `self._committed_for(state, audience_id, player_input)`, `self._rested_ids(state, committed, player_input)` and `self._referenced_established_ids(state, player_input, established_ids)`. Each of those three private methods calls `_input_referenced_entity_ids(state.package.world, player_input, scope_world=world_for(state.package, state.facts), scene=<current scene>, protagonist_id=state.package.world.protagonist_id)` with identical arguments (the state is not mutated between them). Compute that frozenset once at the start of `project` and pass it to the three methods (add a required keyword-only parameter `referenced_entity_ids: frozenset[str]` to each, and remove the three duplicate calls inside them). Verify with `grep -rn "_committed_for\|_rested_ids\|_referenced_established_ids" storygame tests` that project() is the only caller; if a test or another module calls one of them directly, STOP and report which, and make the parameter optional (default None meaning compute it as before) instead.

Behaviour must be identical. Change nothing else, add no tests.
'''
CHECK = r'''n=$(grep -c "_input_referenced_entity_ids(" storygame/runtime/knowledge.py || true)
[ "$n" -le 2 ] || { echo "_input_referenced_entity_ids is still called/defined $n times in knowledge.py (expected at most 2: the definition and one call in project)"; exit 1; }
timeout 1500 $PY -m pytest -q -p no:cacheprovider -n 6 --no-cov --run-nightly tests/test_knowledge_projection.py tests/test_persona_escalation.py tests/test_knowledge_leakage_matrix.py tests/test_cloudflare*.py tests/test_recent_cue*.py > $W/out/know.log 2>&1 || { tail -30 $W/out/know.log; echo "tests failed"; exit 1; }
tail -1 $W/out/know.log
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov --run-nightly --durations=0 --durations-min=3.8 "tests/test_persona_escalation.py" > $W/out/pers.log 2>&1 || { tail -30 $W/out/pers.log; exit 1; }
slow=$(grep -E "^[0-9.]+s (call|setup) " $W/out/pers.log || true)
[ -z "$slow" ] || { echo "persona tests still take 3.8 s or more on one worker:"; echo "$slow"; exit 1; }
'''
light("speedonce", SPEC, CHECK, r"^storygame/runtime/knowledge\.py$", "Player-input entity references are computed once per projection", [])
