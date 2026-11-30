# Review of the travel design

Part of [the new game plan](../new-game-plan.md). Reviewed 2026-11-29 (owner: "yes, review"), of
[travel.md](../outcome-prototype/travel.md). The review approves no step.

**Verdict.** The design holds up where I checked it. Its budget section and one story-text list were wrong.

**Checked against code and story data:** D1 (the route code uses `place`); D3 (the refusal code is
published as the turn's text); D4 (what binds, by reading the code); D5 (companions are written into any
destination, whatever its kind); D12 (6 of 8 bridges and 1A to 3B openings were past tense); two
routes, both in 1A, with no access fact; `evacuation_route_open` is declared in 3C; the story tool has
no route address (`connections` forms I tried are unknown). In §3.2's ground table, each scene's root
matches the common area of its location and where Kristin is placed, in all nine scenes (the rows'
full area lists were not recomputed).

**Not rechecked:** the recorded-run counts (14 of 1,284; the blind runs), the D6, D7 and D14 probes, and
the other CLI claim about `bridge` addresses (`exit:ID.bridge` is the address that works).

## Findings

1. **Budget is out of date.** §0 and §5 assume about 2 million tokens left. About **0.72 million** are
   left. Travel without TR3 (step 3) is 460k to 860k; E5, E9 and E10b are 310k to 520k at the plan's
   estimates. Together 0.77M to 1.38M: **over, even at the lowest figures**. E4 ran 70% over its top
   estimate, and building the model request (needed before M1) is not estimated.
2. **Recommended cut:** TW, TR1 and TR2 (240k to 440k). Defer TC (its two defects cannot be reached or
   seen in this story today), TS and the locked routes (needed only at cut-over). With step 2 that is
   550k to 960k, so it still fits only near the bottom of the range. The owner decides what to drop.
3. **Missed text.** D12 and TT name bridges and openings, but 2A, 2B, 3A and 3B also add conditional
   opening lines, several in the past. They are now in the present tense too.
4. **Order.** §5 puts TR1 before E4. E4 is built first; its check does not need travel. TR1 changes
   what binds (D4), and E4 already ignores areas and things outside the player's area.
5. **TB changes shared code.** Its table says "no, until data is added", but D10 edits the beat append
   used by today's game, so it needs today's-game tests.
6. **TT's draft line** ("Write in the present tense.") has no home until the request is built.
