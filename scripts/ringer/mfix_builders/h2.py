from common import *
PROBE = open("/tmp/claude-1000/s/331965408501/scratchpad/idle_new.py").read()
SPEC = r'''TASK H2 (owner-approved 2026-12-15): (A) add a free idle-scene test for the continuity story in the NEW turn, and (B) fix one regression found in H1 (already on this branch).
(B) FIRST. In storygame/runtime/draft_nudge.py `nudge_deliveries` H1 changed `if not deliveries: return {}`. It must return None again (as before H1) when there are no eligible deliveries: returning {} makes `draft_judge._commit` skip `engine._prepare_handoff`, so a due handoff whose staged facts have no eligible delivery could never move the scene by its normal bridge. Restore `return None` for that case only; keep everything else H1 changed. Add test `test_nudge_deliveries_returns_none_when_no_delivery_is_eligible` in tests/test_draft_nudge.py: a due lighthouse state (reuse `_due_state`) with `state.staged_handoff_fact_ids = ("no_such_fact",)`, call `nudge_deliveries(state, state.facts, "Ada waits.")` and assert `is None`. Write it first and see it fail.
(A) New file tests/test_idle_scenes.py (a new test file needs a row in tests/shard_durations.json). It plays "Wait." in every continuity-initiative scene through `run_draft_line` with a stand-in model reply, with no billed call, and proves the new turn never throws the player's turn away. Use this working probe as your starting point (it is a throwaway script that prints; turn it into assertions; it loads each scene from its entry snapshot, optionally asserts extra facts, and spies on `_prepare_handoff`):
```python
''' + PROBE + r'''```
Parametrise over the nine scenes 1A, 1B, 1C, 2A, 2B, 2C, 3A, 3B, 3C with no extra facts, plus two after-choice variants: 2B with fact `theorist_name_kept` and 2C with fact `committed_to_transmit` (assert each as a story fact with value "true", as the probe does). Play up to (the scene's `handoff_after_turns` from `package.pacing.scenes` plus 3) turns, at most 24, and stop early when the scene changes (include that turn). The stand-in reply prose is exactly "Kristin waits and listens.".
EXACT ASSERTIONS per test run (each in its own failing-message style):
1. On EVERY turn, `result.published` contains "Kristin waits and listens." (the player's reply is never replaced).
2. On every turn, no `fallback_text` of any delivery in `package.deliveries` appears in `result.published`.
3. The run for the scene never raises, and the loop ends by a scene change or the turn cap (no infinite loop).
4. For the no-choice runs of 2A, 2B and 2C only, the following authored beat lines appear (as substrings) in the published text of at least one turn of the run (the runtime writes $player as Kristin and $theorist as Brandon): 2A: "The shift supervisor's patience ends. He escorts Kristin and Brandon in to watch the inspection." and "The shift supervisor stays close. He tells Kristin to prove what is wrong with the cooling water."; 2B: "The audit sweep reaches the archive stacks. Footsteps are coming down the aisle." and "The shift supervisor is close to the archive stacks. Every word between Kristin and Brandon has to stay a whisper."; 2C: "The purge alarm forces Kristin and Brandon out. A maintenance ticket scrolls across the nearest wall panel and opens a way forward." and "The purge alarm keeps sounding. A maintenance channel is open, and the only way on is through it." (These are verbatim beats set in this branch's story source: if a line does not appear, say so in your final message and do not change the story source.)
Keep the whole file under 10 s in total (time it with --durations=10 and report it) and put its measured seconds in shard_durations.json.
Edit only storygame/runtime/draft_nudge.py, tests/test_draft_nudge.py, tests/test_idle_scenes.py and tests/shard_durations.json. Never change story source or any other file.
''' + "\n" + pack(["storygame/runtime/draft_nudge.py"], ["nudge_deliveries"])
names = ["test_nudge_deliveries_returns_none_when_no_delivery_is_eligible", "test_idle_scenes"]
CHECK = r'''grep -rq --include="*.py" "def test_nudge_deliveries_returns_none_when_no_delivery_is_eligible" tests || { echo "missing the regression test"; exit 1; }
grep -q "test_idle_scenes" tests/shard_durations.json || { echo "tests/shard_durations.json needs a row for tests/test_idle_scenes.py"; exit 1; }
[ -f tests/test_idle_scenes.py ] || { echo "tests/test_idle_scenes.py is missing"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_idle_scenes.py --durations=5 -rs > $W/out/idle.log 2>&1 || { tail -40 $W/out/idle.log; exit 1; }
grep -qi "skipped" $W/out/idle.log && { echo "an idle test was skipped"; tail -20 $W/out/idle.log; exit 1; }
n=$(grep -oE "[0-9]+ passed" $W/out/idle.log | head -1 | cut -d' ' -f1); [ "$n" -ge 11 ] || { echo "only $n idle scene tests ran, need 11 (9 scenes + 2 variants)"; exit 1; }
git diff --quiet HEAD -- data || { echo "no story file may change in this task"; exit 1; }
timeout 400 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_nudge.py tests/test_draft_turn.py tests/test_pacing_handoff.py tests/test_step4_proofs.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^storygame/runtime/draft_nudge\\.py$|^tests/"
write("h2", manifest("h2", SPEC, CHECK, allowed, "An idle player in every continuity scene keeps their reply every turn and sees the authored 2A, 2B and 2C beat lines; a due handoff with no eligible delivery still moves by its bridge.", names, 3000, 8))
