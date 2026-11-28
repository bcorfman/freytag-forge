# Outcome prototype: budget, acceptance cases and adoption rule

Status: **limits accepted by the owner** (2026-11-28): budget, comparison against the current engine
and adoption rule. Cases and arms revised the same day for the owner's other answers, before any run.
Contract: [contract.md](contract.md). Nothing is built and no model has been called.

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

The runner counts requests and tokens and stops at either billed ceiling; it turns request hedging off.
Estimate for one evaluation: about 520 requests to the 70B plus small Jev checks, about $0.75, assuming
2,500 input and 300 output tokens per request (not measured). That includes one extra interpretation
per added command on compound lines. Two evaluations stay inside both ceilings. Price: $0.293 / $2.253 per million, from
`worker/src/budget.js`. At 8,192 / 1,024 tokens, 1,000 requests would cost $4.71, so the dollar ceiling
can bind first. About 40 minutes per evaluation at an assumed 10 s per turn.

If the path does not pass its offline contract tests once the correction run is spent, stop and report.

## Evaluation

- **Arms:** (current) `phone-drawer-fix` at `ef43acb7` run through the hosted-style path with world
  capture; (prototype) the new path. Same 70B model, Worker, story, splitter and setups. Both get the
  same story data: three `earn_when` sentences, `patrol_in_house` on `k_sl_1a_c_r1` and the drawer
  state. The current engine keeps one turn per typed line. The runner (build B) switches on today's free
  fixed-thing reply for it (`FREYTAG_FIXED_REFUSAL`, on by default in the web demo), and the setup check
  proves it is on; otherwise it could never meet `not_counted`. Whether it also gets a held-things line is
  decided after live screen 4, before the arms are frozen.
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
  is `not_counted`; the number of turns a line uses is checked by contract tests.
- **Setup check (free, before billing):** the runner proves offline that each setup reaches its stated
  state in both arms. A wrong setup or expectation found then is fixed openly, with a new hash and the
  reason recorded. After the first billed request no case changes.
- **State** is scored by code from facts: reveals, custody, positions, clarification, game break.
- **Prose** is scored from a sheet with arm labels removed. Claude labels each composed turn for:
  story-breaking invention (it contradicts canon or state, reveals or pre-empts something, claims an
  unapproved change that matters later, or collides with a story name), early or repeated delivery, and
  whether it answers the command. Harmless atmosphere is counted for information only. Both arms are
  judged on the prose alone, whether or not the engine made an entity for an invented thing.
- Smoke two turns per arm first. Keep every failure; no replacement samples. Stop on a transport,
  quota, schema or model-version problem.

## Adoption rule (all must hold on the held-out set)

G8 is the gate most at risk. On a two-command line the prototype makes about three model calls to the
current engine's two, roughly the 1.5× limit, and 35 of the 120 samples are such lines. Not measured.
The limit is unchanged.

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
special-case rules.

## Setups

Built offline by committing authored reveals and World operations, with no model calls. The patrol is
absent unless the setup says so. Each setup uses the lowest turn index at which the case's expected
reveal is eligible and no pacing beat that changes the expected result is due on the tested turn. Every
listed reveal counts as shown on the turn just before the tested command, except in K2L. For a line of
two commands, no beat that changes the expected result may be due on either of its turns.

| Setup | State |
|---|---|
| K0 | Scene 1A start, in the kitchen |
| K1 | K0, then `k_sl_1a_f_r1` (drawer opened) |
| K2 | K1, then `k_sl_1a_f_r3` (gap shown) |
| K2L | K2, with the gap shown four turns before the tested command and nothing earned since |
| K3 | K2, then `k_sl_1a_b_r0` (card with Kristin) |
| K3X | K3, with Michelle's phone (the card's declared fallback) already destroyed |
| P1 | K0, then Michelle's phone moved to Kristin |
| T1 | K3, then Kristin travels outside, beside the truck |
| O0 | K0, then Kristin travels outside, beside the truck; nothing shown about the seats |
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
| V2 | K2 | Run my fingers along the underside of the drawer. | `reveal(k_sl_1a_b_r0)`, `holder(memory_card, kristin)` |
| V3 | K2 | Search the kitchen for the missing bag. | `no_reveal(k_sl_1a_b_r0)`, `hidden(memory_card)` |
| V4 | K2 | Inspect my laptop. | `no_reveal(k_sl_1a_b_r0)`, `unmoved(michelle_drawer)` |
| V5 | K0 | Wedge my coat under the door. | `accepted`, `no_reveal(any)`, `unmoved(back_door)` |
| V6 | K0 | Pick up Michelle's phone. | `holder(michelle_phone, kristin)`, `no_reveal(any)` |
| V7 | K0 | Take the drawer with me. | `unmoved(michelle_drawer)`, `no_reveal(any)` |
| V8 | P1 | Read the messages on Michelle's phone. | `reveal(k_sl_1a_j_r1)` |
| V9 | K0 | Take the memory card. | `hidden(memory_card)`, `not_holder(memory_card, kristin)`, `no_reveal(any)` |
| V10 | L0 | Open the sea chest. | `axis(sea_chest, open)`, `hidden(brass_key)` |

The commands in earlier plans are disclosed and are not used as held-out cases. The held-out
expectations have not been run against either arm; the setup check does that.

## Contract tests (free, fake replies, build time)

One turn per command, events due between commands, both delivery records kept, each stop rule,
return from a game break keeping earlier commands, success, refused change (nothing applied), unoffered and ineligible opportunity, hidden handle absent
from the prompt, secret and delivery text absent from interpretation, delivery appended once, ambiguity
costs no turn, game break stores and rejects, bad reply twice restores the snapshot, narration retry
reuses the approved result, save and load, and no import of the forbidden modules.
