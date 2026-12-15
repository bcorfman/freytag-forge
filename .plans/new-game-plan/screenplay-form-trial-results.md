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

## Fix and rerun on every scene (2026-12-15)

**The move rule (SFT5).** A person's move to a name the world does not have, or to a thing in her place that cannot hold her, is dropped on the first pass, recorded as `dropped_moves` in the turn record, and the rest of the turn is kept (`World.unplaceable_move_reason`, worldkeeper). Free replay of all recorded replies, rule off against on, every scene: 695 same, 18 improved (16 on 1C, 2 on 1A), 0 worse; 124 diverged and 420 stale rows (older code versions) count as no evidence.

**1C rerun on the fixed rules, 6 samples per case (proofs m7-sfg = today's request, m7-sfh = B2).**

| Case | Today's request | B2 (all three lists) |
|---|---|---|
| C6 pallet command | 6 of 6 turns through | 6 of 6 (was 0 of 6) |
| C5 clue check | 6 of 6 granted | 1 of 6 granted |
| C8 hidden-number command | 0 of 6 granted (correct) | 0 of 6 (1 echo flag) |

**Why C5 failed.** B2's drafts hedged ("notices the sequence starts with a 'C'...") and the game refused the clue. Diagnostic arms (m7-sfk = without the NOT KNOWN YET list and its briefing; m7-sfl = list kept, first briefing line only), 6 per case: C5 granted 6 of 6 (k) and 3 of 6 (l). No arm leaked the hidden number, today's included, so the list protects nothing the leak guard does not.

**B3 (B2 without NOT KNOWN YET), all nine 1C cases, 6 samples (m7-sfm), plus 8 more samples on C1 and C3 for both arms (m7-sfn, m7-sfo).** Grants on C1 to C5: 30 of 30 (and 28 of 28 on the extra C1 and C3 lines, both arms). Wrong grants and refusals: none more than today's. First drafts valid: 54 of 54 against 53 of 54, and 27 of 28 against 28 of 28 on the extra lines. Retelling: 0 in both. Hidden-value echo: one flag (C3, "her face still hidden in the shadows of her hood", no number stated, and B3 has no such list), benign. Handover told before the game's text: B3 12 of 12 against 9 of 12 on the first lines, and 28 of 28 against 25 of 28 pooled with the extra lines (two-sided chance about 0.24, not significant, but the form did not reduce this known flat spot either).

**All 11 scenes, one command each, 3 samples per arm (proofs m7-sfi = today's request, m7-sfj = B2).** Turns committed 33 of 33 in both arms across 10 scenes; Lighthouse 1B 1 of 3 (today) against 2 of 3 (B2), the rest being the game's refusal of "Look around the lamp room" in a scene with no lamp room, in both arms. The scorer flags 2C and Lighthouse 1B for "leak" in both arms equally (scene terms such as "broadcast uplink", "cart tags", "lamp room"). Lists copied into a reply: 0 of 66. Retelling: 0 of 66. Dropped moves: none outside the pallet command. Audit of 17 request states in all 11 scenes: 0 errors; the form builds in every scene after SFT6 (the blocked-term check now follows the story loader).

**Decision under the design's rules.** Go needs all rules to pass. Rule 6 (handover told no more often than today) is a literal miss, the one allowed adjust round is used, and the lists show no gain on any measure, so the three lists are not adopted. The game's requests stay as they are today. Kept: the move rule (a real fix for every scene), the consolidation tooling (SF1 to SF6), the data and results. Retired: the trial switch (SFT14; see `docs/retired-code.md`).

**Spend.** Trial 194 requests / $0.189; first diagnostic 21 / $0.025; rerun, sweep, adjust arms and extra samples 515 / $0.494 (estimates: 194 + 119 + 85 + 95 + 51 = 544 / about $0.54). Total about 730 requests / $0.71 against the owner's ceiling of 813 / $0.96 (3x the original estimate). Not run, for budget: whole-scene lines for the 80% earned-exit bar across scenes.
