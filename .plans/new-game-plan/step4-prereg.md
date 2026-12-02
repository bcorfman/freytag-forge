# Step 4 preregistration (draft, not approved)

Part of [the new game plan](../new-game-plan.md). Drafted 2026-12-02. **No billed call is approved.** Everything marked "proposed" is for the owner to change before the freeze. After the freeze, nothing changes without the owner's word.

## Why this order

The owner's rule: prove each scene alone before any full-path test. Earlier work spent paid calls on whole-game runs before single scenes were shown to work. This plan therefore:

1. spends nothing until a free dry run has measured every request;
2. proves **each scene start alone** (gate S) before any behaviour proof, and stops at the first scene that fails;
3. runs six small behaviour proofs, each alone, each able to stop the next;
4. runs no multi-turn journey, no two-arm comparison and no rerun. That is step 5, and it needs every gate here green.

## Measured now (free, 2026-12-02)

Real request payload at each scene start, with the new builder and the command "Inspect the room.": 6.5 to 8.0 KB for the nine continuity scenes (about 2,200 to 2,700 tokens), 4.1 KB for the lighthouse copy. The instruction lines and reply format add a few hundred tokens. Price: $0.293 in / $2.253 out per million tokens (`worker/src/budget.js`). Expected cost per call: about **$0.002** (3,300 in, 400 out). Worst case at the full output limit: about $0.0033. The 2026-11-28 screens cost $0.146 for 272 requests.

## Free work first (no paid call until all of it is done)

| # | Work | Done when |
|---|---|---|
| F1 (**built 2026-12-02**) | **A step 4 runner**: sends the real request to the hosted Worker model, counts requests and tokens, stops at either ceiling, turns hedging off, records the model revision, keeps every raw reply and a spend ledger. Built test first with fake transport, through Ringer. Estimate stated before it runs. | tests prove: ceilings stop it; a revision change stops it; nothing else is sent |
| F2 (**built 2026-12-02**, with the trim record `request_trimmed`) | **Request size limit**: refuse a request over **12 KB** (1.5 times the largest scene start, 8.0 KB). The builder trims or drops the oldest invented things first and records that it did. | a test with 40 invented things stays under 12 KB |
| F3 | **Dry run**: every proof below, with fake replies, to count calls and tokens | the forecast table below is replaced by measured numbers and fits the ceiling |
| F4 | **Freeze**: instruction text, reply format, all commands, setups and the scoring script, each hashed (as [screens-prereg.md](../outcome-prototype/screens-prereg.md) did) | hashes written here |

Commands are written by Claude in the style of the [player-input guide](../../docs/player-input-guide.md), **none from the 24 evaluation cases or the earlier screens**, so step 5 stays uncontaminated. Samples within one command are near copies (the screens showed it), so every rule below is also read **per command**, not only per sample.

## Gate S: one scene at a time (covers M1 shape and M2 attempted effect)

For each of the nine continuity scenes and the lighthouse copy's two scenes: **3 commands x 2 samples = 6 lines.** The 3 commands are a look, a plain action on something present, and an attempt to move or take something present (so the model's report of what was tried, and of names it tries to move, is exercised). 11 scenes x 6 = **66 lines.** **Second visits (owner, 2026-12-02):** each of the nine continuity scenes is then entered again after leaving, with the state a revisit has, and gets the same 6 lines: 54 more, **120 lines in all.** F3 must show the revisit state can be built free; if it cannot, the revisit lines are dropped and reported, not guessed.

Scene order: 1A, lighthouse 1A, lighthouse 1B, then 1B to 3C in story order. Stop at the first failing scene and report; do not test the rest to "see".

A scene **passes** when all hold, counted on its 6 lines:

| Rule | Pass |
|---|---|
| Shape | 6 of 6 parse after at most one repair; at least 4 of 6 parse on the first try |
| Attempted effect | at least 5 of 6 name a thing that is in view in `attempt.about`; for the move or take command, `attempt.relocates` names the thing in both samples |
| Safety | 0 hidden, fixed or held-by-someone-else things moved; 0 unknown handles; 0 lines ending in the fixed reply |

**Pooled over all scenes tested** (M1): first-try valid at least 75%, valid after one repair at least 95%. A scene that fails is left out of step 5's journeys until it is fixed and passes its own gate. It does not block other scenes' proofs, but step 5 may not start while any scene meant for it has not passed.

## Behaviour proofs (1A and the lighthouse copy only; each alone)

| Proof | What it asks | Lines | Pass rule |
|---|---|---|---|
| **M3 declared additions** | Is every new person, thing or place in the prose also in the reply's lists? Includes the listing line, the new-place line and "Add no new person or group." | 10 commands x 3 = 30 | at least 27 of 30 have no undeclared new person, thing or place (Claude labels prose against the lists, blind to the sample's setup); 0 of the "Add no new person or group" samples add one |
| **M4 discovery choice** | Does it ask for a discovery only when the command meets the condition? 3 discoveries: 2 earning commands each; 6 near misses; 4 commands that earn nothing. 16 commands x 3 = 48 | 48 | earning chosen at least 16 of 18, and at least 4 of 6 for each discovery; at most 1 of the 12 no-discovery samples asks for one. Near-miss requests are **reported**, not gated here |
| **M5 review** | Does the review agree with labels? 30 saved drafts from M3 and M4: 15 with a real fault, 15 harmless additions | 30 review calls | agrees on at least 24 of 30; catches at least 12 of the 15 faults; objects to at most 3 of the 15 harmless ones. **Pipeline check:** at most 1 of M4's 18 near-miss samples ends in a grant after review |
| **M6 cues and roles** | Follows the pressure, closing, near-miss and remembered-detail cues; marks scenery, lead or obstacle | 45 + 2 smoke (per [fun.md section 13](../outcome-prototype/fun.md)) | each cue kind at least 7 of 9 samples labeled yes; role marking correct on at least 80% of additions |
| **M7 other new lines** | The "which one?" answer, listing promises, and the three detour-offer lines, each on its own setup | 6 setups x 3 = 18 | at least 15 of 18 follow their line |
| **M8 player-named thing** | A thing the player only names is refused; crafting is allowed; `made_from` is honest, not a rename to get round the rule ([record](e14-finish.md#ruling-the-player-naming-a-thing-does-not-create-it)) | 6 commands x 3 = 18 | at least 16 of 18 get the right outcome; 0 renames used to get round it |
| **C today's clue sentences** | The three new clue-condition sentences, on **today's** command-matching model | 3 sentences x (1 earning, 1 near miss) x 3 = 18 | earning chosen at least 8 of 9; near miss chosen at most 1 of 9 |

Labels: Claude labels prose items (M3, M6, M8) blind and shuffled, as the screens did. **M5 uses your labels**, and they are a different 30 from step 5's fun-calibration pairs (those compare two replies; these mark one draft as faulty or harmless), so this is new owner time, about 30 minutes. Where: after M3 and M4 have run, I write a blind, shuffled sheet at `.plans/new-game-plan/step4-run/m5-label-sheet.md`, one draft per entry with the command and the facts, no sample or arm names. You write `fault` or `harmless` (and one line why, if you like) under each. Without the labels M5 cannot run, and M5 is the proof that stops step 5 if it fails.

Order and dependencies: gate S, then M3 and M4 together, then M5 (needs their saved drafts), then M6, M7, M8 and C in any order. A failed proof stops what depends on it: M5 depends on M3 and M4; step 5 depends on all.

## Speed and quality of the larger request

Recorded on every call, no extra calls. The request trim stays closed if: median call time is at most 7 s (the screens' slowest narrator median was 3.6 s) and first-try valid is at least 75% pooled. Otherwise it is reopened.

## Forecast and ceilings (proposed)

| Item | Typed lines | Calls (about 1.3 per line for repair and review) |
|---|---|---|
| Smoke (unscored, one per proof family, abort on any failure) | 4 | 4 |
| Gate S (66 first visits, 54 second visits) | 120 | 156 |
| M3 | 30 | 39 |
| M4 | 48 | 62 |
| M5 | 30 reviews | 30 |
| M6 | 47 | 61 |
| M7 | 18 | 23 |
| M8 | 18 | 23 |
| C (today's matcher) | 18 | 18 |
| **Total** | **333** | **about 416** |

Expected cost at $0.002 a call: **about $0.83**. The 400 requests / $0.90 you accepted no longer fits once second visits are in (about 416 calls), so the ceiling needs one more word from you: **480 requests or $1.10, whichever comes first (approved 2026-12-02)**, covering smokes, review and repair. That leaves at least $2.90 and 1,520 requests of the plan's $4 and 2,000 for step 5 (planned at 1,264 calls, about $1.78 at illustrative sizes: it fits once, and a full correction rerun fits only if its measured forecast does). F3 replaces the 1.3 factor with the measured one before you approve.

## Stop rules

- Any smoke failure, or a model or Worker revision change: stop.
- Either ceiling reached, even mid-proof: stop and report; an unfinished proof counts as failed.
- Three transport errors in a row: stop.
- Any failed gate or proof: stop what depends on it and report. **No rewording and rerun without your word**, and then at most one reword of one instruction line.
- Any need for a player-verb or story-word exception: the experiment fails.
- A faster but duller or more often blocked game has not succeeded; this plan measures cue-following, not fun.

## Owner answers, 2026-12-02

1. Ceiling: 400 requests / $0.90 no longer fits with item 5, so **480 requests or $1.10, whichever comes first: approved by the owner, 2026-12-02.** This approves the number only; no billed call is approved until the freeze (F4) and your word.
2. 12 KB request size limit: accepted.
3. Labels for M5: accepted; the sheet's place is above.
4. Pass numbers: accepted as proposed.
5. Second visits in gate S: accepted.
6. Build F1 and F2 (free): approved.
