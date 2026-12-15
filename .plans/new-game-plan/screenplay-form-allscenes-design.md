# Screenplay form in every scene: free checks, replay, paid sweep (design, 2026-12-15)

Read-only design. No code was edited and no paid call made. The owner's rule is that every scene must work with the screenplay form, and every rule must be story-agnostic. The budget is 3 times the original trial estimate: about 813 requests and $0.96. About 215 requests and $0.214 are spent, so **about 600 requests and $0.74 remain**.

"B2" means arm B (all three lists) on the fixed engine from SFT5. "A2" means today's request on the same engine.

## Facts found while designing (free)

1. **Lighthouse has only 2 scenes.** The lighthouse story (`tests/fixtures/stories/lighthouse-keeper-discovery`) has scenes 1A and 1B only, not 1A to 3C. In total there are 11 scenes: Continuity 1A to 3C, plus Lighthouse 1A and 1B.
2. **B cannot be built in 2 scenes today.** The trial switch refuses to send a standing fact that contains a blocked term. Two scenes' own descriptions contain one:
   - Continuity 2A's description contains "facility gate".
   - Lighthouse 1B's contains "lamp room".

   The switch's check ignores which knowledge the player already has. The story loader's own check allows a term once the knowledge that owns it is known. So in these two scenes the B request raises an error instead of being sent. The fix is in SFT6, below.
3. **Continuity 3C has no scene description,** so its STANDING FACTS holds person lines only.
4. **NOT KNOWN YET is written for 1C only.** No other scene has lines. In other scenes B2 sends only STANDING FACTS and ALREADY SHOWN. Writing NOT KNOWN YET lines for the other 10 scenes is story text: Claude would draft it and the owner would approve it. It is owner question 1.
5. **Recorded replies exist for every Continuity scene,** in `step4-run/live/lines-*.jsonl`. The record counts are 1A 705, 1B 75, 1C 252, 2A 66, 2B 57, 2C 54, 3A 12, 3B 21 and 3C 15. Lighthouse lines exist from the m7-lighthouse runs and from gate S.

## (1) Free check over every scene (task SFT7)

**Command per scene.** Each scene uses its gate S line (`cases.json`, gate_s). The first command is played with a fake reply, then the second command runs on its own line. Where gate S has a second visit, that visit is checked too, which gives 16 states. Lighthouse 1B comes from the m7-lighthouse case.

For each state, the check renders A and B and asserts:
- **Switch off is unchanged.** The gate S, M6 and M7 frozen requests rebuild byte for byte, and the compiled packages are unchanged.
- **B is A plus only the new lines.** It prints the added lines for each scene word for word: the STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET items and their briefing lines.

Each state also gets flags, all story-agnostic:

| Flag | When it fires |
|---|---|
| sub-position | any STANDING FACTS person line (from the world's place text) |
| quoted-line | any ALREADY SHOWN item that holds a quotation mark; the item is printed |
| leak | any added line that the loader's own check would refuse (the corrected rule from SFT6) |
| size | the request is over the 12 KB limit, or B trims more than A |
| no-not-known | the scene has no NOT KNOWN YET lines (an information row, not a failure) |

The output is a markdown table of the 16 states, plus every added line word for word. Claude reads it before any paid call.

## (2) Free replay of the SFT5 rule over recorded replies (task SFT8)

Each recorded line in `step4-run/live/lines-*.jsonl` is rebuilt from its own cases file and harness: the cue harness for m6 and m7, and step4_proofs for gate S and M3/M4/M8. Its raw replies are then fed back twice on today's story: once with the new rule switched off, and once with it on.

The comparison is rule-on against rule-off, not against the old recorded results. Many replies predate story edits, so only that comparison isolates the rule.

Pass means every difference is a turn that went from rejected to kept, with one recorded dropped move for each dropped change. No turn may change any other way: the published text, the changes that land, the facts and the grants stay the same. A recorded line that no longer replays on today's story counts as "stale" in both runs and is reported per scene, not hidden.

## (3) Paid steps (each smoke-first; caps per step; one shared hard ceiling of 600 requests / $0.74)

The rate is from this trial: 194 requests and $0.189 for 108 lines, which is 1.8 requests and $0.00175 per line.

| Step | What | Lines | Est. requests | Est. $ | Cap (1.25x) |
|---|---|---|---|---|---|
| P1 | 1C rerun: A2 and B2, cases C1 to C9, 6 samples each | 108 | 194 | $0.19 | 243 / $0.24 |
| P2 | Sweep: A2 and B2, the gate S second command of each of the 11 scenes, 3 samples each | 66 | 119 | $0.12 | 149 / $0.15 |
| P3 | Gate S whole-scene lines (16 lines, every command) on B2 only. The recorded A gate S ledger (111 requests) is the baseline, re-read with the replay of (2) | 16 lines | 111 | $0.11 | 139 / $0.14 |
| Smokes | 1 line per arm per step | 6 | 11 | $0.01 | in the caps |
| **Total** | | | **about 435** | **about $0.43** | ceiling 600 / $0.74 |

The total fits: 435 requests is under the 600 left, and $0.43 is under $0.74. Caps are 1.25x, not 1.5x, because 1.5x on all three steps (653 requests) would pass the shared ceiling. The driver also enforces the 600 / $0.74 ceiling across all trial ledgers.

**Pass bars**, all frozen before any request:
- **P1** is the original pre-registered bar, rules 1 to 7, with one correction. The NOT KNOWN YET echo counts only when a reply states the hidden value, because A cannot echo by construction. That is owner question 2. The owner grades the 36-text blind sheet.
- **P2 and P3, per scene:**
  - **No new rejection.** B2's rejections are no more than A2's, and every dropped move is listed.
  - **No leak.** No blocked term or hidden value appears in the model's words.
  - **No retelling.** No run of 8 or more words is copied from ALREADY SHOWN.
- **The 80 percent earned-exit bar is P3's.** It holds when at least 13 of the 16 gate S lines leave their scene by an earned move, not a timer. One run per scene visit cannot prove a single scene, so any scene that fails is read word for word and reported by name.
- A single-command sweep (P2) cannot measure exits. It measures only rejections, leaks and retelling.

**Read word for word:**
- every B2 reply in P2 and P3, and every C4, C6 and C8 reply in P1
- every dropped move, with the reply that proposed it
- every line SFT7 flagged

## Builder tasks, in order (each small, free, first-pass mutation-proof as in SFT5)

1. **SFT6: the blocked-term check follows the loader.**
   - A term stops blocking a standing fact or a shown beat once the knowledge that owns it is known in the current state. This is the same rule as `_validate_narration_term_traps`.
   - Terms owned only by knowledge that is not yet known keep blocking. Example: C-118-07 in 1C before H.
   - Tests:
     - Continuity 2A and Lighthouse 1B build B without an error.
     - 1C still refuses "Whether the blanket numbers run in order."
     - H's text, which holds the hidden number, is still left out of ALREADY SHOWN before H is granted.
   - Frozen 1C trial requests are unchanged.
2. **SFT7: the all-scenes audit script and its test** (section 1). Output goes to `step4-run/screenplay-allscenes/audit.md`.
3. **SFT8: the replay audit script and its test** (section 2), on a small fixture plus a real run. Output goes to `step4-run/screenplay-allscenes/replay.md`.
4. **SFT9: the paid-run plumbing.**
   - New proof ids, each with byte-for-byte cases files, pinned frozen requests and driver arms with caps and the shared ceiling:
     - m7-sfg (A2 1C) and m7-sfh (B2 1C). These have the same groups as sfa and sfb; new ids are needed because a finished proof cannot be rerun without mixing its ledger.
     - m7-sfi (A2 sweep) and m7-sfj (B2 sweep), one group per scene with a story key.
   - The `--groups` filter from SFT4 is not built yet; add it here.
5. **SFT10: gate S takes the screenplay form** (only if P2 passes). This is a request-form option on the step4_proofs gate S driver under a new ledger name, with frozen requests pinned.

The order is SFT6 → SFT7 and SFT8 (free; read before paying) → SFT9 → P1 and P2 → SFT10 → P3.

## Owner questions

1. Should NOT KNOWN YET stay 1C-only for this sweep, with lines for the other scenes written later as story text? (Recommended: yes. B2 elsewhere tests the other two lists.)
2. Should the NOT KNOWN YET echo rule count only replies that state the hidden value? (Recommended: yes.)
3. Should the spend run as P1 + P2 now and P3 after SFT10, all inside the 600 / $0.74 ceiling? (Recommended: yes.)
