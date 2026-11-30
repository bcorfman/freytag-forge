# E4 and the present-tense text, rounds 35 to 37

Part of [the new game plan](../new-game-plan.md). 2026-11-29. Owner: "1. yes; 2. yes, review; 3. yes"
(start E4, counted done on T16 and one-command versions of T14 and T15; review travel; make both story
edits). Rulings: [contract](../outcome-prototype/contract.md#e4-rulings). All one Luna task each, no
Workers AI calls. Each passed on attempt 1. Branch `draft-turn-e4`, not pushed.

| Round | Result | Codex tokens |
|---|---|---|
| 35 | Tidied round 28: one free-stop builder, a named result for the question. No behaviour change | 45k |
| 36 | E4. Before launch its check passed a throwaway version (31 hidden cases; 23 required tests, each caught by its stand-ins) | 149k |
| 36b | Two faults my check missed, found reading the patch: `no_repair` counted calls across the whole line (breaks two-command lines), and a story kind of area could be reported fixed | 44k |
| 37 | Seven tests moved to the present-tense text; saved prompts may differ only by the tense swaps | 55k |

**E4 is done:** T16 scores `pass`; T01 still does. T14 and T15 in full wait for E8. E4 cost **238k**
against 80 to 140k. **Used: about 3.18 million**, about **0.72 million left** by
[my reading](owner-after-speed-travel.md) of "raise to 2M" (these four rounds are Ringer's own counts).

Final run: full suite 5965 passed, 26 skipped; Worldkeeper 276; frontend 206; authoring quality 91;
ruff clean. The entry-snapshot check exits 0 with the same two carry-in lines as `main`.

**For E8:** "Nothing else in that command was done" is decided from one reply only. E8 must also add it
when later pieces are dropped (T14).

After the record above, the suite with nightly-only tests (`--run-nightly`): 6117 passed, 34 skipped,
4 expected failures. Old sentences remain only in saved run results, a past build script and test
fixtures with their own copy.

**Round 38 (owner: "Change the one rule about Kristin always being the one that moves something when an
NPC clearly does it").** The reply now names the actor ([rules](../outcome-prototype/contract.md#e4-rulings)).
Passed on attempt 2; 112k. Today's game's reply is unchanged. Before launch the check passed a throwaway
version (44 hidden cases).

## Story text

Present tense in 8 openings (3C already was), 6 bridges (1A and 1C already were) and the conditional
opening lines of 2B, 3A and 3B, through the story CLI; Claude wrote it. Events before a scene stay in
the past (1A's first paragraph is unchanged). One line was reworded: "had sealed the moment it started"
became "locked down the moment it started", because the story's leak check reads "detention sectors
sealed" as a later reveal.

## Not done: place-aware 1A beats

Approved as text, but they need travel step **TB** first (beat fields `where` and `elsewhere`, the story
CLI, the shared beat append; changes today's game; estimate **80 to 150k**, plus the 1A data). The new
lines for a Kristin who is outside are not written. Waits for the owner's yes to TB.
