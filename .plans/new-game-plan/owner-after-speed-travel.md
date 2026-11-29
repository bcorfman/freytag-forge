# Owner answers after the speed and travel report

Part of [the new game plan](../new-game-plan.md).

**Owner, 2026-11-29 (after the speed and travel report).**

| Topic | Owner's words | Recorded as |
|---|---|---|
| Travel | "1. yes, it should be blocked; 2. yes, add locked routes; 3. yes." | early travel to a later scene's place is blocked; 3B and 3C get locked routes; a character may walk off to a place the player cannot reach |
| Travel defects | "Opus's travel design should fix the defects if you weren't planning on it already" | sent back to Opus: every reported defect gets a fix, an owning step and tests |
| Budget | "raise to 2M" | **my reading, stated to the owner:** 2 million Codex tokens **left** (about 1.891 million used, so a cap of about 3.89 million). A total cap of 2 million would leave only 109k |
| Speed fixes | "yes, and update the timing file" | approved (round 29) |
| Push | "You can push the findings and travel design whenever you're ready." | push `draft-turn-step2`; nothing is merged |

**Round 29, speed fixes.** Estimate 60 to 130k. Beyond what was told the owner: in 20,000 damaged samples the fast parser **accepted 181 that today's reader rejects** and read 2 differently, so a fallback on errors alone is not enough. In 60,000 samples all 515 disagreements held a tab, `!`, `|` or a byte-order mark; no story file does. Such files stay on today's reader. The check compares old and new on 6,000 samples not used to find the rule (a throwaway version passed; one without the rule failed on 41). Samples cannot prove there is no other difference.


**Cap raised to 3 million (owner, 2026-11-29: "raise the cap to 3M").** About 1.767 million used, **1.233 million left**. As before, it covers all of step 2 and the Scene 1A story work. My E3 stop is unchanged (about 1.99 million in all, 220k left), since the message did not mention it.
