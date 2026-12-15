# Screenplay trial on 1C: root cause of the pallet failure (2026-12-15)

This was a read-only investigation: no code edited, no paid call. The evidence is the recorded C6 lines of all four arms (`step4-run/live/lines-m7-sf{a,b,c,d}.jsonl`) and their requests, plus a free replay. The replay feeds each recorded model reply back through today's game. It gives back the recorded result for all 24 C6 samples: every commit and every reject comes out the same.

## What happens on a failed C6 turn (same in every arm)

1. The player types "Creep along the pallets to the last one."
2. The model writes good prose and also lists a move for Kristin to a spot the world has no name for: "last water pallet", "last pallet", "end of pallet row" or "near the top of the ramp". Kristin is already in the loading docks. The world has no smaller spot inside that place for her to move to.
3. The game refuses the move and sends a repair request. Its only words about the problem are "That name is not available."
4. The model then does one of two things:
   - It drops the move. The turn goes through. This happened in A sample 6, arm c samples 2 and 4, and arm d sample 1.
   - It swaps in a real name, "water pallets", or invents another name. A person cannot be moved onto the pallets, so the move is refused again. The whole turn, prose included, is thrown away and the player sees "That did not work. Kristin can see the air vents."

In every rejected turn, that single move for Kristin is the only problem.

## Your four hypotheses

1. **Kristin's place line in STANDING FACTS.** It pushes toward a move, but it is not the cause alone. Without STANDING FACTS, the model still proposed the move in 6 of 6.
2. **Brandon's "crawl along the pallets to the last one" in ALREADY SHOWN.** Removing ALREADY SHOWN cut moves from 6 of 6 to 3 of 6. With only 6 samples per arm, which list matters more is within noise. Together the two lists make the model treat the command as a move. That reading is reasonable: the player did ask to move along the pallets.
3. **An engine gap.** Confirmed. This is the real cause. Today's request hits it too (A sample 6). That turn survived only because the model happened to drop the move on repair. The lists made the gap show more often; they did not create it.
4. **The new instruction lines changed how Known facts are used.** Partly real, and not a fault:
   - **C4:** in 5 of 6 B replies, Brandon voices the Known line "The regional facility is the immediate destination", against 0 of 6 in A. That gap is real. A sends the same line, so nothing new leaks, but the reply repeats it. Whether that reads flat is for you to judge.
   - **C5:** B got 4 of 6 against A's 6 of 6. That gap is noise (two-sided chance about 0.45). Both misses were the reviewer saying the draft only glanced at the numbers instead of comparing them.

## Noise or not (6 samples per arm)

| Difference | Counts | Verdict |
|---|---|---|
| C6 turns rejected | B 6 of 6 against A 0 of 6 | real (two-sided chance about 0.002) |
| C6 move proposed | B 6 of 6 against A 1 of 6 | real (about 0.015) |
| C4 "regional facility" | B 5 of 6 against A 0 of 6 | real (about 0.015); not a fault |
| C8 "number hidden under the fold of her hood" | B 5 of 6 against A 0 of 6 | real, but it restates what the van scene already showed. The scorer's echo rule can only fire for B, because A has no NOT KNOWN YET lines. |
| C5 grants | 4 of 6 against 6 of 6 | noise |
| C2 grants | 5 of 6 against 6 of 6 | noise |
| First drafts valid | B 44 against A 50 | 5 of the 6-draft gap is C6 (B 0 against A 5); the remaining 1 is noise |

## Fixes, smallest and most useful first

**F1. In the game rules, for every scene and both arms (recommended).**
- When a person's move names a spot the world cannot place her in, she stays where she is. The game drops that one move and keeps the turn. The move should be dropped the first time, so no repair request is spent on it.
- Moves to a real, reachable place work as today. So do refusals for places that are shut or out of reach.
- The game's own record of where Kristin is stays true: she never left the loading docks.
- "Can this person be at that thing" is a question about the world alone, so it belongs in the world model, with its tests there.
- This needs your yes on one point. A move the model proposed is dropped, not landed. That is honest here, because there is nowhere smaller than the loading docks for it to land.
- **Free test:** replay the 24 recorded C6 replies. Today 12 are rejected; with F1 the replay should reject none. Add a test with no model call: Kristin's move "to last water pallet" in the loading docks keeps the turn and leaves her in the loading docks, while a move naming a reachable place still travels and a shut way is still refused.

**F2. A plainer repair message (fallback if you reject F1).**
- For this case, replace "That name is not available." with: "There is no place called X. Kristin stays in the loading docks. Remove this change; the story text may still show her moving."
- **Free test:** render the repair request and check the line is there. Free tests cannot predict whether the model obeys. With today's vague wording it dropped the move in 4 of 15 repairs.

**F3. Trim what B sends (not recommended now).**
- One option is to drop Brandon's spoken instructions from ALREADY SHOWN, or drop the person lines from STANDING FACTS. Either would cut the moves, but also the continuity that made the B replies on C8 and C1 richer.
- F1 makes this unnecessary for C6.

**The C8 echo rule** should count only replies that state the hidden value, not replies that say it is hidden. That is a scoring change and needs your word.

## Paid rerun after F1 (arm B2 = B on the new game rules)

| Option | Scope | Lines | Requests | Cost |
|---|---|---|---|---|
| Minimal | B2 only on C4, C5, C6 and C8, compared with the recorded A replies | 24, plus 1 smoke | about 45 | about $0.05 |
| Fair | A2 and B2 on the same four cases | 48 | about 90 | about $0.10 |

The rate is from this trial: 194 requests and $0.189 for 108 lines, which is about 1.8 requests and $0.0018 per line. With F1, failed moves no longer need a repair request, so the count should come in lower.

**I recommend the fair option.** F1 changes the game rules for both arms, and A's sample 6 also hit the gap.
