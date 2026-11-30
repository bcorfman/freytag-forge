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

## Rounds 45 to 46c (2026-11-30): in the truck means seated, and the center console

[Rulings](../outcome-prototype/contract.md#seat-rulings). Both faults below are **fixed**, and so is a
third found by probe: from the passenger seat, "Get out of the truck." did nothing.

| Round | Work | Result | Codex tokens |
|---|---|---|---|
| 45 | Every character in a vehicle with seats is seated; both faults; leaving from any truck seat; the narrator treats the passenger seat as sitting | failed on one gap (story events did not seat), the rest committed | 171k |
| 45b | That gap | the worker never wrote the asked-for test, so the check failed it; its fix passed the full round 45 check and was applied | 118k |
| 46a | `story new item` | passed, attempt 2 | 103k |
| 46b | Center console and laptop, through the story tool; old tests updated; the missing test added | failed on **my case's** error ("armrest"); the full check then passed on its unchanged files | 217k |
| 46c | A past measurement script needs the laptop on a seat in its own story copy | passed. **My check's miss:** it skipped nightly tests | 81k |

**My other slip:** proving a check on a throwaway saves the throwaway's patch to the round's output.
After round 45 failed, I first read that stale file as the worker's. I applied nothing from it.

Final run, nightly tests included: 6148 passed, 34 skipped, 4 expected failures; Worldkeeper 295;
frontend 206; ruff clean.

**Tokens:** these five rounds 689k. **Used about 4.77 million.** Cap raised to **7.5 million** (owner:
"Move the token cap as you need to"), so about **2.73 million left**; the seat fix ran about 2.4 times
its top estimate, and the rest of Step 2 (0.62 to 1.14 million at the estimates) is allowed that rate.

**Open:** short names that work only in one scene ("armrest", "bench", "chair") do not bind in the new
turn path; today's game reads them.

## Open faults from round 44 (fixed in round 45)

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
