# One person per seat, rounds 43 and 44

Part of [the new game plan](../new-game-plan.md). 2026-11-29, branch `draft-turn-travel`, not pushed.
Design the owner approved: [answers](owner-after-e4.md#seats-review-and-cap-owner-2026-11-29-later). It
replaces the round 42b rule.

| Round | Work | Result | Codex tokens |
|---|---|---|---|
| 43 | `World`: one position per seat, bench sides, companions take another spot, new queries | passed, attempt 2 | 124k |
| 44 | Game: bench sides in the story, boarding and narrated moves, `seat_taken` and `side` in the new turn | passed, attempt 2. **Two faults found in review** | 224k |

**Seat total 348k against 100 to 200k** (limit to report at: 400k). Used about **4.08 million of 6.0**.

Full run after round 44, nightly tests included: 6139 passed, 34 skipped, 4 expected failures;
Worldkeeper 291; frontend 206; ruff clean. The faults below are not covered by any test.

## Open faults from round 44 (both confirmed by probe; fix not started)

1. **Today's game, a regression.** With Kristin in the truck but in no seat, "Start the truck." and "Get
   in the truck." used to put her in the driver's seat. Now she stays unseated. Cause: the worker
   counted her as already boarded when merely inside; my brief said only when in a seat.
2. **Latent.** The first seat tried is now the first by internal name, not the vehicle's driver's seat.
   In this story the driver's seat sorts first; another story could board the player as a passenger.

Fix estimate: 40 to 90k, which passes the 400k limit.

## Not covered

- The passenger seat still is not "seated" in the narrator's prompt lines or the stand-up step (so it
  was before).
- Today's game cannot take a player's choice of bench side: the player gets the right. The new turn
  accepts `side`, but nothing tells the model yet (request step). The narrator is not told sides.
- The story puts Kristin's laptop on the passenger seat, where Brandon now sits.
- Nested seats: a companion takes a free seat only within the same vehicle.
