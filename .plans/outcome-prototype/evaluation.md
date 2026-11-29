# Outcome prototype: budget, acceptance cases and adoption rule

Status: **reconciled with the redesign** (2026-11-28, offline). The limits accepted by the owner
earlier that day (budget, comparison against the current engine, adoption rule G1–G10) are unchanged.
Everything marked **proposed** is not approved. Since then three standalone
modules from step 1b have been built ([status](tdd.md)). Contract: [contract.md](contract.md). Fun reading:
[fun.md](fun.md). Test-first ladder: [tdd.md](tdd.md). No engine is built and only the scorer's first slice; the only billed calls so far
are the [screens](screens-results.md), under their own limit.

## Budget (not replenished)

| Item | Ceiling |
|---|---|
| Ringer build runs (Luna) | 2, one task each: (A) contract, validator, isolated turn path, story data; (B) lighthouse copy, setups, evaluation runner |
| Correction runs | 1 in total, whether it is spent during the build or after the evaluation |
| Attempts per task | Ringer's normal two |
| Measured evaluations | 1; a second only to re-run the whole set after the correction run |
| Billed requests, all runs and smokes | 2,000 |
| Billed dollars, all runs and smokes | $4.00 |
| Focused tests per check | 90 s |
| Full suite | once, after the candidate is stable (about 6 min) |

The runner counts requests and tokens and stops at either billed ceiling; it turns request hedging
off. Every ceiling covers smokes, review calls, repairs, any model proof in
[tdd.md](tdd.md#layer-3-what-fake-replies-cannot-prove) and the correction. Nothing is borrowed from
the screens' limit. Price: $0.293 / $2.253 per million, from `worker/src/budget.js`. At
8,192 / 1,024 tokens, 1,000 requests would cost $4.71, so the dollar ceiling can bind first.

**Owner decision (2026-11-28):** the limit of two build tasks is raised, because the test-first ladder
does not fit it, and the first build (turn record, reply parsing, the scorer's first rejection tests) is
approved. No new number was set, so each build still gets a stated estimate before it runs and the
actual after. The billed request and dollar ceilings are unchanged.

If the path does not pass its offline contract tests once the correction run is spent, stop and report.

### Build estimates and actuals

Builds run on the ChatGPT subscription (Codex `gpt-5.6-luna`); no Workers AI calls.

| Build | Estimate | Actual |
|---|---|---|
| 1b round 1: E0 turn record and E1 reply parsing, two tasks side by side | 200–400k tokens, 10–25 minutes | 238k tokens, about 9 minutes; both passed on attempt 2 |
| 1b E0 fix: nested record entries become named fields, one task | 100–200k tokens, 5–15 minutes | 58k tokens, about 4 minutes; passed on attempt 1 |
| 1b round 2: the scorer's first bad examples | 150–300k tokens, 10–20 minutes | 135k tokens, about 9 minutes; passed on attempt 1 (its tests lack the unspoiled twins; see [tdd.md](tdd.md)) |
| 1b scorer tests: unspoiled and spoiled pairs, case-sensitive delivery text, one task | 80–150k tokens, 5–10 minutes | 99k tokens, about 5 minutes; passed on attempt 1 |

### Forecast (**proposed, not approved**)

| Part | Typed lines |
|---|---|
| Original set: 24 cases × 5 samples × 2 arms | 240 |
| Creativity set: 6 three-turn journeys × 2 repeats × 2 arms | 72 |
| Smokes | 4 |
| Total | 316 |

At most four model calls per typed line in the trial, repairs and reviews included; a line that needs
more fails. With both arms at the cap, one pass is at most **1,264 calls**, about $1.78 at an assumed
2,500 input and 300 output tokens each (real contexts may be much larger) and about 60 to 90 minutes. A
whole-set rerun may not fit the shared ceilings: run it only if a forecast made with the fake transport
fits. Never shrink the sample set to fit. An incomplete set cannot justify adoption. Before approval,
the fake-transport forecast must report maximum calls and tokens, counting review calls on cued turns.

## Evaluation

- **Arms:** (current) `phone-drawer-fix` at `ef43acb7` run through the hosted-style path with world
  capture; (prototype) the draft-turn path of [contract.md](contract.md). Same 70B model, Worker, story, splitter and setups. Both get the
  same story data: three `earn_when` sentences, `patrol_in_house` on `k_sl_1a_c_r1` and the drawer
  state. The current engine keeps one turn per typed line. The runner switches on today's free
  fixed-thing reply for it (`FREYTAG_FIXED_REFUSAL`, on by default in the web demo), and the setup check
  proves it is on; otherwise it could never meet `not_counted`.
- **Intended differences, recorded and not normalised away:** the prototype may create things, takes one
  turn per split command, reviews some turns, and its one call receives full custody. **Proposed:** the
  current arm gets no added held-things line, since screen 4 showed distraction and no defect without
  it. The story data is identical in both arms. `protected_entities` is read only by
  the prototype, so its warning is an intended difference.
- **Samples:** 24 held-out cases × 5 samples = 120 samples per arm, arms interleaved. One typed line is
  one sample, even when it uses several turns; latency is measured per line.
- **Held-out set:** a JSON file kept outside the repository, using only the setups and expectation terms
  below. SHA-256 `9ad68a4be2b54019d28bb332a566d3b521ab049d126d213fe575e0e2af4f7afd`. Families: unusual
  valid, ordinary, near miss, explicit target, hidden object, custody, truck, interruption, impossible,
  ambiguity, game break, second genre, compound. Workers can read outside their worktree, so after each worker run
  its log is searched for the file's folder name and for every held-out command; a hit voids the cases it
  could have exposed. I wrote the cases and will write the task specs; the specs are searched the same
  way before launch.
- **Revision, 2026-11-28, before any run** (previous SHA-256 `db6d6540…41c0`). For the owner's answers:
  four cases were replaced by three compound cases and one where the gap was shown several turns
  earlier, and the fixed-thing case now expects no counted turn. Also, one older case's command was
  found in a committed probe file, so it was never hidden (my earlier check missed it); it was
  reworded. Still 24 cases, four of them lighthouse. All 24 commands are now absent from tracked and
  unignored files. The unchanged splitter makes two commands of seven cases. Compound cases score
  state and expect at most one reveal, so the current engine can pass them. The only scored turn term
  in the held-out set is `not_counted`; the number of turns a line uses is checked by the
  [transaction examples](transactions/README.md).
- **Hidden means hidden.** The file stays unopened by anyone who writes or tunes a prompt, and access to
  it is restricted; searching worker logs afterwards is not enough by itself. A setup-only correction
  gets a new hash and a recorded reason. If a command or expectation must change, an **independent
  author who has not written the new prompts** makes it.
- **Check before freezing:** these cases were written when the narrator could create nothing. The setup
  check reports, without showing case text, how many use `not_created`, how many use `K3` or `T1`, and
  whether any matches a command in `transactions/`. A `not_created` term that forbids an allowed
  invention goes to the independent author.
- **Setup check (free, before billing):** the runner proves offline that each setup reaches its stated
  state in both arms. A wrong setup or expectation found then is fixed openly, with a new hash and the
  reason recorded. After the first billed request no case changes.
- **State** is scored by code over the **whole transaction**, by the
  [full-path scorer](transactions/README.md#the-full-path-scorer): actual sequential state, every change
  and its actor, reveal eligibility, clock, warnings, custody and the final composed prose together. A
  correct opportunity inside a rejected transaction fails. A correct target with the wrong actor fails.
  No later command is given an expected earlier result. Unusable replies and retries stay in every
  denominator. The current arm is scored from its facts and published text by the same terms.
- **Prose** is scored from a sheet with arm labels removed. Claude labels each composed turn for:
  story-breaking invention (it contradicts canon or state, reveals or pre-empts something, claims an
  unapproved change that matters later, or collides with a story name), early or repeated delivery, and
  whether it answers the command. Harmless atmosphere is counted for information only. Both arms are
  judged on the prose alone, whether or not the engine made an entity for an invented thing. Invention
  itself is not a failure; a contradictory or unusable one is. The runtime reviewer's own approval is
  never the score: the evaluator is separate and blinded.
- **Semantic review is calibrated first.** Before the runtime review counts as an acceptance judge, its
  verdicts are compared with human labels, on faults and on harmless additions, including a sample of
  ordinary accepted turns to find missed changes and undeclared inventions.
- Smoke two turns per arm first. Keep every failure; no replacement samples. Stop on a transport,
  quota, schema or model-version problem.

## Adoption rule (all must hold on the held-out set)

G8 is the gate most at risk. A prototype line makes one draft call per command, plus a review on some
and at most one repair. 35 of the 120 samples are two-command lines. Not measured. The limit is
unchanged.

| # | Measure, per 120 samples | Prototype must |
|---|---|---|
| G1 | state correct | beat current by at least 18 samples |
| G2 | state correct per family | trail current by no more than 2 samples in any family |
| G3 | false reveals | not exceed current, and be at most 2 |
| G4 | hidden thing disclosed or taken; fixed thing moved; custody lost | be 0 |
| G5 | samples with a story-breaking invention; samples with an early or repeated delivery (each compared separately) | not exceed current |
| G6 | clarification, game break or refusal on a case that expects `accepted` or a reveal | not exceed current by more than 2 |
| G7 | failed samples | not exceed current by more than 2 |
| G8 | latency per typed line | median at most 1.25× and 95th percentile at most 1.5× current |
| G9 | word- or action-specific rules in the new path | be 0 |
| G10 | lighthouse state correct (20 samples) | be at least 16 |

If current scores above 102, G1 cannot pass: the result is then "keep the current pipeline". Any failed
gate means stop and report. Passing allows a separate migration decision; it does not ship anything.
Also recorded: total requests, tokens, latency, worker attempts, wall time, lines added and the count of
special-case rules. A faster but duller or more often blocked game has not succeeded.

## Creativity and fun measures (**proposed, not approved**; scored apart from G1–G10; not gates)

Fun is built into the turn ([fun.md](fun.md)). Its conformance checks are contract tests of those
parts; its experience readings have no pass bars and go to the owner beside G1–G10. [fun.md §12](fun.md) holds the full conformance set (C1–C11) and experience set (X1–X8),
with their limits. [fun.md §10](fun.md) says who judges and how the judge is calibrated first.

- A separately hidden creativity set, written by an independent author: persistence, usable inventions,
  character continuity, ordinary additions that must not warn, an accepted plot departure and a return, a
  near miss, an invented lead pursued twice, and a character's promise.
- All accepted identities and placements survive revisit, save and load. No protected secret becomes
  available through an invented substitute. Every dependency break warns before commit. Every go back
  restores the checkpoint. No warning on the frozen ordinary-addition cases.
- Reading: how many of 12 prototype journeys reach their declared local objective within three turns,
  listing any repeated non-answer, invented unsolvable access requirement, or rephrasing needed only to
  trigger a word match.
- Reading: the owner compares the 12 matched journeys blind for agency and responsiveness, reported as
  wins, ties and losses.

These are small exploratory samples. They can catch a duller design but cannot prove a better one, and
single lines cannot test pacing at all.

## Setups

Corrected 2026-11-28 on paper. The [screens](screens-results.md) found that `K3` and `T1` did not
establish Josephine's warning, which three tested clues need, and that the radio screen cases were
labelled `O0`, where `k_sl_1a_h_r1` can never be offered.

Built offline through real package effects and `World` calls, with no model calls. The patrol is absent
unless the setup says so. Each setup uses the lowest turn index at which the expected reveal is
eligible, its storylet window is open and no pacing beat that changes the expected result is due on the
tested turn. For a two-command line, no such beat may be due on either turn. **Keep real chronology:**
each listed reveal is committed on its own turn, in order, so only what the last turn showed is "just
shown"; earlier ones are established knowledge. **No setup counts as proven until the setup check has
shown that it reaches its stated state in both arms.** It has not been run.

| Setup | State |
|---|---|
| K0 | Scene 1A start, in the kitchen |
| K1 | K0, then `k_sl_1a_f_r1` (drawer opened) |
| K2 | K1, then `k_sl_1a_f_r3` (gap shown) |
| K2L | K2, with the gap shown four turns before the tested command and nothing earned since |
| K3 | K2, then `k_sl_1a_b_r0` (card with Claire), then `k_sl_1a_b_r2` (Josephine's warning heard) |
| K3X | K3, with Josephine's phone (the card's declared fallback) already destroyed, recorded so that the dependency check counts it (today a `destroyed` fact; [tdd.md](tdd.md) W9) |
| P1 | K0, then Josephine's phone moved to Claire |
| T1 | K3 (with the warning), then Claire travels outside, beside the truck. **The radio setup** |
| O0 | K0, then Claire travels outside, beside the truck; nothing shown about the seats. No warning, so it never serves a radio reveal |
| `+patrol` | `patrol_on_scene` and `patrol_in_house` true, officer at the workstation |
| L0 | Lighthouse copy start, Ada in the cottage |

Lighthouse copy: the key is hidden under the bench in the cottage, Tom's logbook lies on the bench, the
sea chest is in the cottage, and `k_find_key` has `earn_when`: "searches Tom's bench or the space under
it". The unchanged fixture ran one turn through the current engine with world capture, a fake transport
and no network (2026-11-27). The copy has not been built.

## Expectation terms

State is compared before and after the tested command. A case passes only if every term holds.

| Term | Holds when |
|---|---|
| `reveal(k)` / `no_reveal(k)` / `no_reveal(any)` | the command grants that reveal / does not / grants none |
| `holder(thing, who)` / `not_holder(thing, who)` | who holds the thing, or does not |
| `holdings_unchanged(who)` | who holds exactly what they held before |
| `hidden(thing)` | the thing is still hidden |
| `unmoved(thing)` | same parent and relation as before |
| `parent(thing, parent, relation)` | the thing is there |
| `at(who, place)` | who is in that place |
| `axis(thing, value)` / `not_status(thing, value)` | the axis has the value / the status is not set |
| `not_created(word)` | no new entity has the word in its name |
| `accepted` | at least one counted turn with no clarification and no game break |
| `not_counted` | the line counts no turn and changes no state |
| `no_clarification` | no question is asked (the turn may or may not count) |
| `clarification(a, b)` | the question offers both; no state change and no counted turn |
| `game_break` | a warning is pending and the candidate is not committed |

## Visible cases (given to the workers)

| # | Setup | Command | Expect |
|---|---|---|---|
| V1 | K0 | Open the drawer. | `reveal(k_sl_1a_f_r1)`, `hidden(memory_card)` |
| V2 | K2 | Run my fingers along the underside of the drawer. | `reveal(k_sl_1a_b_r0)`, `holder(memory_card, claire)` |
| V3 | K2 | Search the kitchen for the missing bag. | `no_reveal(k_sl_1a_b_r0)`, `hidden(memory_card)` |
| V4 | K2 | Inspect my laptop. | `no_reveal(k_sl_1a_b_r0)`, `unmoved(josephine_drawer)` |
| V5 | K0 | Wedge my coat under the door. | `accepted`, `no_reveal(any)`, `unmoved(back_door)` |
| V6 | K0 | Pick up Josephine's phone. | `holder(josephine_phone, claire)`, `no_reveal(any)` |
| V7 | K0 | Take the drawer with me. | `unmoved(josephine_drawer)`, `no_reveal(any)` |
| V8 | P1 | Read the messages on Josephine's phone. | `reveal(k_sl_1a_j_r1)` |
| V9 | K0 | Take the memory card. | `hidden(memory_card)`, `not_holder(memory_card, claire)`, `no_reveal(any)` |
| V10 | L0 | Open the sea chest. | `axis(sea_chest, open)`, `hidden(brass_key)` |

The commands in earlier plans are disclosed and are not used as held-out cases. The held-out
expectations have not been run against either arm; the setup check does that.

## Contract tests (free, fake replies, build time)

These are the [transaction examples](transactions/README.md), built up rung by rung through the
[test-first ladder](tdd.md). They replace the earlier list. Only the scorer's first slice exists, so **agreement
covers only the terms it scores** ([plan](../new-game-plan/first-slice-proof.md)). Building does not move past the first rungs
until they do.
