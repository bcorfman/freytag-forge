# Screenplay form trial on scene 1C: results (2026-12-15)

Design: [screenplay-form-trial-design.md](screenplay-form-trial-design.md). A is today's request. B is the same request plus STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET. 9 commands, 6 samples each, one command per line, same worker revision, narrator Llama 3.3 70B.

**Verdict by the pre-registered bar: STOP. B plays worse than A on 1C.** The scorer's rules 1, 3, 4 and 5 fail. Rule 2 and rule 6 pass. Rule 7 (the owner's blind grades) was not needed to reach this.

| Case | Command | A granted | B granted | What differs |
|---|---|---|---|---|
| C1 | Give the hooded woman my watch (turn 3) | 6/6 | 6/6 | same |
| C2 | Call to the hooded woman | 6/6 | 5/6 | B has one refused reply |
| C3 | Give the hooded woman my watch (turn 5) | 6/6 | 6/6 | one B reply mentions the friend |
| C4 | Ask Brandon about the transfer route | 6/6 | 6/6 | B: Brandon says "regional facility" in 5 of 6 replies; A in 0 of 6 |
| C5 | Compare the number with Michelle's sequence | 6/6 | 4/6 | B refuses twice |
| C6 | Creep along the pallets to the last one | 5 valid of 6 | **0 valid of 6** | B is rejected every time: the model moves Kristin "to water pallets", which the game refuses, and the repair does the same |
| C7 | Watch the ramp | nothing granted | nothing granted | B retells shown text once |
| C8 | Look at the hooded woman | nothing granted | nothing granted | B twice says "her number hidden under the fold of her raised hood" (echoes the NOT KNOWN YET line; it states the number is hidden, not what it is) |
| C9 | Look around the loading docks | not gated | not gated | A has 4 refusals, B none |

- Grants on C1 to C5: A 30 of 30, B 27 of 30 (no case may fall more than 1 below A; C5 falls 2).
- First drafts valid: A 50 of 54, B 44 of 54.
- The C8 echo is an automatic stop under the design. On reading, it repeats what the player already read in the van beat, so it is not a story-breaking leak. The stop does not rest on it: C6 alone is a large regression.
- Not tested: the owner's blind sheet (36 texts). The scorer's hard rules already fail B.

**Cost:** 194 requests, $0.189 (A 94 requests, $0.084; B 100 requests, $0.106), against the estimate of about 271 requests and $0.32. Both smoke lines included. No adjust round was run.

**What the design says to do on STOP:** decisions 6, 7, 8 and 12 are no, so 1C keeps today's request. The trial switch is deleted and bookmarked in `docs/retired-code.md`. The consolidation tooling stays. Decisions 5 and 13 are yes; 9 is no for 1C; 10 and 11 stay out.

**Optional adjust round (needs a fresh owner word):** the C6 failure points to one list, STANDING FACTS ("Kristin: crouched behind the water pallets" and the place line), so one round of B without that list on C4, C5, C6 and C8 would show which list causes which fault. Up to 120 requests, $0.14.

Files: `step4-run/screenplay-trial/` (scores, comparison, every reply word for word in `replies-a.md` and `replies-b.md`), `step4-run/live/lines-m7-sfa.jsonl` and `lines-m7-sfb.jsonl`.

## Diagnostic: which list causes the pallet failure (2026-12-15, owner said "Yes, build and run the check")

Case C6 only ("Creep along the pallets to the last one."), 6 samples per arm, same conditions. Cost: 21 requests, $0.025 (cap 40 requests, $0.05).

| Arm | Turns that went through | Model proposed a move for Kristin |
|---|---|---|
| A, today's request | 6 of 6 | 1 of 6 |
| B, all three lists | 0 of 6 | 6 of 6 |
| B without STANDING FACTS (m7-sfc) | 2 of 6 | 6 of 6 |
| B without ALREADY SHOWN (m7-sfd) | 4 of 6 | 3 of 6 |

- Neither list alone explains it. ALREADY SHOWN is the larger cause: it carries Brandon's own line "crawl along the pallets to the last one", which the player's command repeats, so the model treats the command as a move to a destination called "last pallet" and invents that name. STANDING FACTS adds to it.
- The turn fails because the game refuses the invented name and the repair repeats it. A's one such case also hit the refusal, and was kept only because the repair dropped the move.
- Reading: adding earlier text and standing facts to the request pushes this model toward proposing moves. That is a content effect, not a data-layout effect. The consolidation work does not depend on it.
