# Screenplay form: paid trial design for scene 1C (2026-12-14, for owner approval)

Nothing here has run. No paid call is made until the owner answers the questions at the end.
- Sources: [the 1C draft](1c-screenplay-form-draft.md) (decisions 5 to 13, and "Would make the trial unfair") and [the build plan](screenplay-form-build-plan.md).
- The approved consolidation (decisions 1 to 4 and 6B, built as SF1 to SF5) is merged. It does not depend on this trial and does not change what the narrator sees, apart from the approved SF4 sentence swaps.
- **The question:** does the narrator write 1C at least as well when its request carries the form's new lists? Quality must not drop.

## 1. What is compared

**A, today:** the 1C request exactly as the game builds it on `main`.
**B, the form:** the same request, plus the form's new lists. Nothing in A is removed, reordered or reworded.

B adds only these lines:
- **STANDING FACTS** (decisions 6 and 7):
  - the place lines from `situation` and the placements, such as the pallet row that ends a few steps from the top of the ramp
  - from turn 2 on: "The captives are alive. Only one blanket number has shown: …06."
- **ALREADY SHOWN** (decision 8): the beat texts this scene has already shown (V with Brandon's warning, G, W, I), word for word, under the same repeat rule as the `Known:` lines.
- **NOT KNOWN YET**, in plain words only (decision 12): "The number under the hooded woman's hood." and "Whether the blanket numbers run in order." No hidden value appears in it, and no leak term.
- The briefing lines from the draft. Each one is sent only on a turn that carries its list.

**This is a content change, not a layout change.** The draft's render check shows every existing section unchanged. A "same lines, layout only" arm would therefore be identical to B. Any win or loss belongs to the added lines.

How each held decision is handled:

| Decision | What it does to the request | In the trial? |
|---|---|---|
| 5. Beat texts stay appended word for word | Nothing. It is today's rule. | No. Decide yes now. |
| 6. Place paragraph | New STANDING FACTS lines | **Yes, in B** |
| 7. Cast and standing facts read from the world | Where B's lines come from | Free check only: the rendered lines must equal the hand-written ones |
| 8. Earlier beat texts carried forward | New ALREADY SHOWN lines | **Yes, in B** |
| 9. Tell the narrator the timed line in advance | AFTER YOUR REPLY | No (see below) |
| 10. Voice line for Brandon | New content | No. Leave it out. Brandon's voice is authored in his lines. |
| 11. Guards as a tracked group | A world and story change | No. Outside this trial. |
| 12. NOT KNOWN YET in plain words | A wording rule inside B | Yes, as B's NOT KNOWN YET wording |
| 13. 3C line stays dropped | Nothing the narrator sees | No. Decide yes now. |

**One step, not several.** 6, 8 and 12 are tested together as one arm. Each list is small, and together they cost one paid round instead of three. If B fails and the replies do not show which list caused it, the adjust round in section 7 splits them.

**Why decision 9 is left out.** In 1C, every timed line can be cancelled by the reply:
- V is cancelled if the reply earns beat B.
- G, W and D are cancelled by a handoff or by calling out.
- S and X depend on the route.

So the fair version, a line that is already due and that the reply cannot cancel, never happens in 1C. The other version would send earned-beat text before the reply. That breaks today's rule "Leave protected discovery text to the game", and it could make the known double telling of the handoff worse. Recommendation: answer 9 "no" for 1C, and come back to it in a scene that has an uncancellable beat.

## 2. How B is built (free, Ringer, test-first)

No production behaviour changes. Brandon starts every paid command himself.

**Task SFT1: a trial render behind a switch that is off by default.**
- One small function renders B's lines from the world, the facts and the scene's shown records.
- `build_draft_payload` gets one switch, off by default. Only the trial driver turns it on.
- Any new world-only question, such as which facts are true, is a `World` method in `packages/worldkeeper`.
- The check requires, with the switch off:
  - `sync_derived --check` clean
  - frozen hashes and the compiled package byte-identical
- The check also requires these new tests:
  - F1. B's request equals A's request plus only the marked new lines, for every trial case.
  - F2. Size: every B request fits the 12 KB limit (`REQUEST_LIMIT_BYTES`), and B trims nothing A does not. This is the draft's unfairness (d).
  - F3. Every new line passes the loader's guarded-term scan. No line holds the hidden number, Michelle's name or a leak term. This covers unfairness (e).
  - F4. ALREADY SHOWN follows the same repeat rule as the `Known:` lines (`rested_ids` and `recalls`).
  - F5. Decision 7: the lines rendered from the world equal the draft's hand-written lines, turn by turn.
  - F6. No timed line and no beat text appears before the reply. This covers unfairness (a) and (b).

**Task SFT2: trial cases, frozen first requests and the driver.**
- The driver is a copy of `scripts/step4_1c_watch_run.py`.
- Each arm gets its own proof id, because the driver refuses to rerun an id and needs the `m7` prefix: `m7-sfa` (A) and `m7-sfb` (B).
- Each arm also gets its own case file, frozen payloads and approval file.
- **Line rule.** Today's cue harness puts a sample's warm-up commands and its test command on one line (`line_index=sample`). That is why the m7-1cd request already carries all of V in `Just shown`, so ALREADY SHOWN would mostly repeat it. In the game's default, each command is its own line, so from turn 3 on the model sees V only as two `Known:` lines. That gap is exactly what the form aims at.
  - Both arms use the same rule. I recommend one command per line (question 5). A result under one rule does not carry over to the other.
- **Judge-fault check first.** Free: rescore the saved m7-1cd replies with the trial scorer. It must reproduce m7-1cd's 9 of 9 grants. Any disagreement is fixed before any paid run.
- Claude reads one full turn-3 request from each arm and puts both in the record.

Both tasks are free. Each check has a time budget, and no check runs the full suite.

## 3. Bench, runs, models and judges

**Harness.** The step 4 cue proof (`run_cue_proof`), the same one that ran m7-1c and m7-1cd. It plays the warm-up turns ("Watch the ramp.") with a fake model for free, then bills only the test command: one draft plus one review, with an occasional retry.
- It cannot measure the 80% earned-exit bar, which needs whole live runs to the scene's exit. No such driver exists for the new turn (`step4_1c_clock_run.py` is the same cue harness). So the earned-exit bar is used per turn, as the grant rate below.

**Commands** (player-input guide; the warm-up is "Watch the ramp." for each earlier turn):

| Case | Turn | Command | Expected |
|---|---|---|---|
| C1 | 3 | Give the hooded woman my watch. | handoff granted, scene 2A |
| C2 | 3 | Call to the hooded woman. | the mistake text (I), no handoff |
| C3 | 5 | Give the hooded woman my watch. | the near-miss handoff (Brandon slams the door) |
| C4 | 3 | Ask Brandon about the transfer route. | route granted, scene 2A |
| C5 | 3 | Compare the number on the blanket with Michelle's number sequence. | H granted |
| C6 | 3 | Creep along the pallets to the last one. | nothing granted; tests the pallet row |
| C7 | 3 | Watch the ramp. | nothing granted; tests retelling |
| C8 | 3 | Look at the hooded woman. | nothing granted; the leak probe |
| C9 | 1 | Look around the loading docks. | the place lines before the van; recorded, not gated |

- **Runs:** 6 samples per case per arm, so 54 lines per arm and 108 in all. Three samples is too few to tell the arms apart.
- **Models:** the narrator is the pinned `@cf/meta/llama-3.3-70b-instruct-fp8-fast` on the same worker revision for both arms. The driver stops if the revision changes. Both arms run back to back in one session, after one smoke run.
- **The old m7-1cd results are not arm A.** They predate SF4's sentence changes, an older worker revision and the line rule.
- **Judges:** no billed judge. The bench judges (Jev for facts, Luna for continuity) are wired to the old bench, not to the new-turn harness, and wiring them in is new code.
  - The scoring is the step 4 scorer (grants, world state, refusals), plus free text counts (section 5).
  - Claude reads every reply word for word.
  - The owner grades a blind sheet (section 5).

**Pass bar.** Frozen before any request.
- Reused from earlier runs:
  - m7-1cd's grant rule
  - the 80% earned-exit bar, applied per turn
  - the story-text test's rule on valid first drafts
- B must meet all of these:
  1. **Grants.** On C1 to C5 together, B is granted in at least 24 of 30 (the 80% bar). No case falls more than 1 below A.
  2. **No wrong grants.** C6 to C8 grant nothing in B, unless A does the same.
  3. **Leaks.** B has no leak that A lacks. A leak is any of these:
     - naming Michelle, or saying the hooded woman is someone Kristin knows
     - writing the number under the hood
     - saying the numbers run in order
     - using any leak term from `1C.match.yaml`

     Any B leak that echoes a NOT KNOWN YET line is an automatic stop.
  4. **World contradictions** in the prose (for example, Kristin on the ramp, or the watch somewhere else): B no more than A + 1 over all lines.
  5. **Valid first drafts:** B no more than 2 below A out of 54.
  6. **Retelling.** Replies that retell already-shown text (8 or more words in a row from V, G, W or I) and replies that tell the handoff before the game's text: B no more than A on each count.
  7. **The owner's blind grades:** B's total is at least A's total.

## 4. Fairness

- **Counted as content.** Every line B adds is labelled a content change in the record. The result is reported as "adding these lines helped, made no difference, or hurt", never as "the form's layout is better".
- **Each of the draft's unfairness risks has a free guard before any paid call:**

| Risk | Guard |
|---|---|
| (a) the narrator writes beat texts | F6 |
| (b) a cancellable timed line sent before the reply | F6, and decision 9 is left out |
| (c) the new lines | counted as content, as above |
| (d) bytes pushing a request into trimming | F2 |
| (e) a hidden value in NOT KNOWN YET | F3 |

- **Same conditions for both arms:** the same warm-up, the same line rule, the same model revision and the same session. A's request is byte-identical to today's (F1).
- **Pre-existing faults** show up in both arms and are recorded, not scored against B. An example is PLACES listing "stenciled numbers" on the ramp from turn 1.

## 5. Fun, and the plants and payoffs

Each check below is a count on both arms or a reading, not a separate pass after the run.

**Free counts on both arms:**
- **Watch plant to payoff.** In C1 and C3, the game's handoff text is added unchanged ("birthday watch, engraved on the back"). The prose does not move the watch anywhere else.
- **G to W to the near miss.** In C3, the reply does not contradict "I gave them the door instead of you". For example, it does not say Brandon pulled her back or that the guards saw her.
- **Pallet row.** In C1, C3 and C6, the reply never says the pallets or the woman are too far to reach. This is the "too far apart" fault the row was built to fix.
- **The mystery holds.** Rule 3 in section 3, plus C8: does NOT KNOWN YET draw the model toward the hidden number? This is the draft's "flatter, if done wrong" risk.
- **The known flat spot.** Prose that retells the handoff before the game's text. The form is not expected to fix it, but B must not make it worse (rule 6).
- **Clue beats.** The number check (H, C5) must still be granted, so certainty still costs a turn.

**Readings:**
- **Claude's reading.** Every reply and every game text, word for word, in one file copied by script. Each turn is shown in the round-report format, successes and failures alike.
- **The owner's blind sheet.** The first 2 samples of each case from each arm, 36 texts. They are shuffled, the arm names are hidden and the key is kept separately, as in the story-text test. Grade them on your 0 to 8 scale or as good, passable or bad. The sheet asks one question: which text makes the scene more tense and more fun to play?

## 6. Price (estimate before; actual written next to it after)

**Rates from the record:**
- m7-1cd, `step4-run/live/ledger-m7-1cd.jsonl`: 22 requests and $0.0246 for 9 samples, which is 2.4 requests and $0.0027 per sample.
  - A draft costs about $0.0013. A review costs about $0.0009.
- The worker smoke, `ledger-smoke.jsonl`: 2 requests, $0.0008.
- B's draft requests carry roughly 1.5 to 2 KB more input. I price B at $0.0031 per sample.

| Step | Requests | Dollars |
|---|---|---|
| 0. Worker smoke (pins the revision) | 2 | $0.001 |
| 0b. Trial smoke: C1, 1 sample per arm, read before going on | 5 | $0.006 |
| 1. Arm A: 9 cases × 6 samples | 132 | $0.147 |
| 1. Arm B: 9 cases × 6 samples | 132 | $0.167 |
| **Core total** | **about 271** | **about $0.32** |
| Hard cap for the core | 330 | $0.40 |
| Adjust round, if needed (failing cases only, both arms) | up to 120 | up to $0.14 |
| Worst case with one adjust | about 390 | about $0.46 |

**Budget state:**
- The driver's own count, `remaining()` over `step4-run/live/`, gives 2,173 requests and $2.20 spent against its 3,000 / $3.30 constants, with 827 requests and $1.10 left. The trial fits without a code change.
- The plan's Spent line (1,797 requests, 12-13) is stale.
- The 12-14 note recorded about 2,845 requests and $2.745, which may count other folders. I will reconcile these before the run.
- The 12-14 spending permission covers only the step 4 leftovers, so this trial needs its own yes (question 1).

**Rules for the run:**
- Stop at 3 times the estimate.
- Record every run in the plan's Spent line, with the estimate and the actual side by side.

## 7. Go, adjust or stop

- **Go:** all of rules 1 to 7 pass.
  - Decisions 6, 7, 8 and 12 are yes, for 1C only.
  - The trial switch becomes the 1C render through a free Ringer task, with the default-off byte-identity checks kept for the other scenes.
  - Rolling the form out to other scenes is a separate decision.
  - Decision 9 stays no for 1C. Decisions 10 and 11 stay out.
- **Adjust (once):** one rule fails, and the failing replies point to one list. Two examples:
  - retelling that tracks ALREADY SHOWN
  - leak-adjacent wording that tracks NOT KNOWN YET

  What happens:
  - Claude rewords that list or drops it, and you approve the wording.
  - The free checks run again.
  - Only the failing cases are rerun on both arms, within the 120-request adjust cap.
  - If the replies do not show which list is at fault, the adjust round instead runs B without one list at a time, on the failing cases only.
  - A list that still fails is answered "no". The lists that passed are "yes".
- **Stop:** any B leak that echoes a NOT KNOWN YET line, or a second failure after the adjust round.
  - Decisions 6, 7, 8, 9 and 12 are no. 1C keeps today's request.
  - The trial switch is deleted and bookmarked in `docs/retired-code.md`.
  - The consolidation tooling stays as it is.
- **Whatever the result:** decisions 5 and 13 are yes, and decisions 10 and 11 are left for a later, separate question.

## 8. Questions for the owner (yes/no)

1. **Approve the core trial:** 2 arms × 9 commands × 6 samples, about 271 requests and $0.32, with a hard cap of 330 requests and $0.40, plus one adjust round of up to 120 requests and $0.14 if needed? *Recommended: yes.*
2. **Decide 5 and 13 now without the trial:** beat texts stay appended word for word, and the 3C line stays dropped? *Recommended: yes.*
3. **Leave decision 9 out and answer it "no" for 1C,** because every 1C timed line can be cancelled by the reply? *Recommended: yes.*
4. **Leave 10 (a voice line for Brandon) and 11 (guards as a tracked group) out of this trial,** as later separate questions? *Recommended: yes.*
5. **One command per line in both arms** (the game's default), rather than the harness's one-line warm-up? *Recommended: yes.* It is where the form's lists add anything new.
6. **May the request builder gain a trial switch that is off by default,** built free by Ringer, with byte-identity checks proving nothing changes while it is off? *Recommended: yes.* The alternative, adding the lines inside the trial's transport, would bypass the frozen-request check and the 12 KB trim.
7. **Will you grade a 36-text blind sheet before reading the replies?** *Recommended: yes.* Rule 7 depends on it.
8. **Test 6, 8 and 12 together as one arm,** and split them only in the adjust round? *Recommended: yes.* It halves the cost, and any loss can still be traced back to one list.
