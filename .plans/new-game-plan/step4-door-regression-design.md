# Step 4: the back-door line after the 1A rest rule (Opus design, 2026-12-13)

S-1A-second-2, "Push the back door closed.", fails 2 of 2 after repair in the m5-redo gate S (stopped at `scene_failed:S-1A-second`, 22 requests). The established-emotion rule stays as built.

## Cause
- The request sent differs from the frozen pre-rest request only by `- Known: Josephine is missing.` The old 6/6 rows (2026-12-06) came from a much older request (not a clean A/B).
- Likely trigger (not proven): on the second visit the only scene context is "Just shown: Claire goes to Josephine's kitchen." The draft now claims o2. First-visit lines and the 3 M4-07 rows still carry the opening and give `discovery: null`.
- Proven fault from the code: the claim forces a review. `discovery_met` is no (correct); `changes_match` is no because `state closed` does not fit "won't stay shut" (open fault in step4-prereg.md line 610; old rows hid it because an unclaimed draft is never reviewed). The repair drops the change but keeps `attempt.relocates: ["back door"]`; `fixed_candidates` (draft_records.py) passes a fixed thing only with a state change or when "told"; `fixed_told_ids` reads only `fixed_in_place` refusals, and these refusals were review refusals. No repair is left, so the line falls back.

## Fix 1 (chosen): engine only, deterministic, about 15 lines
In the repaired draft, a fixed thing the first draft only operated (listed in `attempt.relocates` with a `state` change and no `move`/`place`) counts as told. Add `operated_fixed_ids(state, parsed)` beside `fixed_told_ids` in `storygame/runtime/draft_records.py`; union it into `fixed_told` at the repair `_judge_piece` call in `storygame/runtime/draft_turn.py`. A `move` of that thing, or of another fixed thing, in the repair still gets the fallback. The player reads the model's failed try ("manages to get it mostly closed, but it still doesn't latch") instead of "That did not work."; the door stays open. Adds row 3 to the contract's "Fixed things ruling" (`.plans/outcome-prototype/contract.md`).

Ruled out: typed "openable fixed thing is never a move" (broader, overturns ruling row 2), restoring the Known line (breaks the rest rule), rewording the door or o2 (story change, unproven), a new narrator line (stacks a prompt constraint).

## Free check
Four unit tests in tests/test_draft_turn.py (repair after a review keeps the failed try and publishes with the door still open; a repair that adds a move of the door falls back; a repair relocating another fixed thing falls back; the helper does not change `parsed`); replay the saved m5-redo replies for both samples through `run_draft_line`; frozen-request hashes unchanged.

## Billed proof
At temperature 0 the replay predicts the live result. Fresh folder (`m5-redo2/live`): smoke (1 request), then gate S from the start: about 22 requests through S-1A-second, about 115 to 125 for all 96 lines (about $0.11); stop and report above 144.

Not part of this regression: M4-07 still sets the door `closed` while its prose says it will not stay shut (prereg line 610).
