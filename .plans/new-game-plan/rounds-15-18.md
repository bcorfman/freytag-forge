# Rounds 15 to 18

Part of [the new game plan](../new-game-plan.md).

### Built since resuming

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 15 | The missing turn-record tests (E0) | passed on attempt 1; 14 must-not rules, none tested before, now each fail a test when switched off | 41k (25k) |
| 16 | P1 and P2, story data through the story CLI | passed on attempt 1; the compiled story differs by exactly the approved wording; both story gates, ruff and the full suite pass (5829 passed, 26 skipped). **Changes today's game.** One test hunk rejected in review: it lengthened a must-not-appear sentence, which weakens the check. No billed scene probe | 63k (60 to 100k) |
| 17 | A defect in round 16: the game's handoff could repeat "Michelle always knew where Kristin would look" after the player had found the card | passed on attempt 1; full suite 5829 passed | 37k |
| 18 | E3's world prerequisite: a move keeps shut what surrounds the one moving; the two reach questions share their checks | passed on attempt 1; answers match the old code on random layouts | 54k (50 to 80k) |

P1's "the find" is in both ways of finding the card by hand, not the game's handoff (round 17). The owner has not yet read the composed 1A text. P2's dorm sentence is on the card text only. **Used: about 901k of 1.6 million; 699k left.**

**E3 started (owner: "Go on E3").** Three tasks, each with an estimate: the scorer's world-state reader (80 to 150k), the transaction with the fake model seam (100 to 180k), and names, changes, openings and the clarification (100 to 180k). **My stop for E3: 450k from here** (1.35 million in all); I report then even if E3 is unfinished. At that point what is left cannot cover E4, E5, E9 and E10b at their old estimates. Gap found while designing: **no rung owns building the draft call's request** (the contract's input table); it is needed before M1.

**Remaining story work, not started:** P3 (the officer's list), P4 with the photo rename and the look hint (new engine rung), and `wants` and `feeling`. Mine: E3 is built first, since the check-in follows it; the rest is priced again at that check-in.

The four rulings E3 needed are [dated in the contract](../outcome-prototype/contract.md#e3-rulings): containers, the `engine_added` mark, parts not yet built, and names that cannot be bound.
