# Step 3: order, estimates and notes for specs

Part of [the new game plan](../new-game-plan.md). 2026-11-30. The owner agreed to step 3 in this order
("Yes I want to go ahead with your plan"): the retry rebuild first with no change in behaviour, then the
short names. TS can be approved later, as long as it is done before players move over. Limits, merging
and story data: [owner's answers](owner-start-step3.md).

## Order and estimates

Codex tokens. Estimates, not caps. Step 2's actuals ran about 0.9 to 2.6 times their top estimates, so
these start higher. Each rung grows the [scorer](../outcome-prototype/tdd.md) (E14) one term at a time;
that is inside its estimate. Rung rules are in [tdd.md](../outcome-prototype/tdd.md).

| # | ID | Work | Needs | Estimate |
|---|---|---|---|---|
| 1 | RF | Rebuild the retry code in `draft_turn.py` | | 250 to 450k |
| 2 | E2b | Short names and shown names bind | RF | 100 to 200k |
| 3 | W5 | A batch of additions | | 120 to 250k |
| 4 | W6, W10 | Descriptions, promises, the remembered detail | W5 | 150 to 300k |
| 5 | W7 | Connections to created areas | W5 | 80 to 180k |
| 6 | W8 | The rest of the save and load round trip | W5 to W7 | 40 to 100k |
| 7 | S1 | Protected list: schema, story tool, data | | 60 to 120k |
| 8 | SD | Missing discovery story data | | 60 to 150k |
| 9 | E6 | Inventions, with T24 | E2b, W5, W6 | 400 to 800k |
| 10 | TR3 | Invented places | E6, W7 | 150 to 300k |
| 11 | E7 | Warnings (ends the "refused until E7" stopgap) | S1 | 500 to 900k |
| 12 | E8 | Several commands in one line, with T14, T15, T23 and T28 | RF, E7 | 400 to 800k |
| 13 | E11 | Threads and promises | E6 | 250 to 500k |
| 14 | E12 | Fun state restored | E8, E11 | 150 to 300k |
| 15 | E13 (retired 2026-12-12) | One detour; its reply fields are written first | E6, E7, E11, W7 | 300 to 600k |
| 16 | SD-b (before step 4) | The drawer's two-value state, the second story's copy, and whether the "rest of the files" clue waits for the first read | | not estimated; outside the total |
| | **Total** | | | **about 3.0 to 6.0 million** |

TR3 was assigned to step 3 by [travel.md](../outcome-prototype/travel.md#5-rungs-order-and-estimate) but
was missing from step 3's list. It had been dropped from the Step 2 budget.

## RF: rebuild the retry code

Today `draft_turn.py` repairs by running the whole turn again with stand-in model calls.

| Rule | Detail |
|---|---|
| Target shape | The typed line owns the single repair and the four-call limit. One function does one draft-and-check pass on a copy and returns what it refused. No stand-in model calls and no replayed replies |
| Why now | E8 runs several pieces through the same retry and call count |
| Behaviour | Unchanged. So ladder rule 1 (a new test seen to fail first) does not apply |
| Proven when | Before the change, save every record, published text, model request and call log from the existing cases, repair cases included. After it, they match. The existing tests pass with no edits to what they expect |
| Cleanup | Delete the replaced code and bookmark it in [retired code](../../docs/retired-code.md) |

## E2b: short names and shown names bind

A correction to E2. It lands before E6 (a new thing must not take an authored short name) and before any
live-model proof. A name that does not bind can use up the line's only repair.

**Probe, 2026-11-30** (offline, at the nine scene starts, command "Look around."):

| Finding | Detail |
|---|---|
| Short forms | None binds, in any scene. These are the story's scene-only short names ("bench", "photo", "armrest") and the "my ..." forms. The request code reads them from the command to choose what to send; `bind_name` never reads them |
| Shown names | 25 names that the request sends do not bind: 3 in 1A, 6 in 1C, 9 in 3B, 7 in 3C. In 1A: "Claire's truck", "house gate" and "Frank Tillman", all listed under another place |
| No short name at all | "phone", "truck", "laptop" and "transit card" did not bind at the starts of 1A and 1B. Check at build time which are out of view, and which lack a short name in the story |

| Rule | Detail |
|---|---|
| Binding | A short form binds only to something the player can know. Two or more eligible things give the engine's "Do you mean X or Y?" Hidden things never bind |
| Shown names | Every name the request shows binds to the thing it was shown for. If a name must not bind, the request must not show it. First check each of the 25 for the cause, and "Frank Tillman" for a name the player should not know yet |
| New names | A new thing cannot take a short name that is in use in the scene |
| Story data | Any added short name goes in with the story tool. Today's game reads short names, so it needs a today's-game test |
| Proven when | A test at all nine scene starts binds every shown name and every eligible short form; hidden and shared cases fail first; the lighthouse story passes |

## SD: missing discovery story data

The contract's [story data](../outcome-prototype/contract.md#story-data-both-evaluation-arms) is not all
in. `k_sl_1a_h_r1`, `k_sl_1a_d_r1` and `k_sl_1a_c_r1` have no `earn_when` (checked 2026-11-30), so the
new turn never offers those three discoveries. The contract also lists `patrol_in_house` on
`k_sl_1a_c_r1` and a two-value drawer state set by the gap fact; check both at build time. The
lighthouse copy needs its sentences too. Claude writes the text; it goes in with the story tool.
**Today's game reads `earn_when`**, so this changes today's game and needs a today's-game test. It must
be in before step 4.

## S1 and E13

- **S1:** adding `josephine` to the real story's protected list was settled on 2026-11-28
  ([contract](../outcome-prototype/contract.md#protected-list)). Today's game does not read the list.
- **E13:** the detour's reply fields are not designed. They are written and added to the contract before
  any E13 code.

## Later: TS, before players move over

Locked routes for the 3B and 3C facility exits. Not part of step 3 and not approved. The design is
[travel.md D9](../outcome-prototype/travel.md#2-defects-and-gaps-cause-fix-owner-tests).

| Part | When |
|---|---|
| TS: the story tool adds a route; the lock is proven on a copy of the story (travel.md's guess was 50 to 90k; expect 100 to 200k) | Any time after its own approval. TR1, which it needs, is built |
| The real story edit, with one arrival line for each locked route | At the start of moving players over. Added earlier, today's game would answer some commands with a flat "the way is shut" line |

**Players do not move over until both are done.**

## Build record

**RF done, 2026-11-30:** `ae0d5692`. The draft turn is now `draft_turn.py` (the line level: the only
caller of the model, the one repair, the call limit), `draft_judge.py` (judges a reply already
obtained), `draft_records.py` and `draft_types.py`. Behaviour is unchanged: old and new code matched on
1,954 scripted call sequences (every first draft, review, retry and second review, call counts 0 to 4,
and lines after earlier lines). Full run: 6215 passed, 34 skipped, 4 expected failures; Worldkeeper 302;
ruff clean.

| Round | Result | Codex tokens |
|---|---|---|
| 56 | passed the check, **rejected in review**: the worker moved the long function under the one name my length rule exempted, and still re-ran the draft checks | 323k |
| 56b | failed: right shape, but behaviour differed | 231k |
| 56c | passed, with the comparison tool given to the worker; committed | 150k |
| 56d | tidy-up: no import cycle, no leftover wrapper; passed on attempt 1 | 132k |

**RF total: 836k** against 250 to 450k (1.9x; stop at 1.35M).

**E2b done, 2026-11-30:** `e9f22f1c`. Every name the request shows now binds, at all nine scene
starts, and so do eligible short forms. Cause of the 25 failures: all belonged to places other than
Kr's, which the name binder did not look at. The request and the binder now share one listing.
**Still open:** the story shows the full name "Frank Tillman" under another place at 1A's start. Whether
Kr should know it then is a story-label question for Claude to settle later. Story data added "phone", "truck", "laptop" and
"token", which today's game also reads. "Transit card" was left out: it made today's game ask a new
"which card?" question. The audit now lists five passing mentions of the truck and laptop as known.
Full run: 6237 passed, 34 skipped, 4 expected failures; Worldkeeper 302; ruff, story format and
snapshot checks clean. No new test took over 10 s.

| Round | Result | Codex tokens |
|---|---|---|
| 57 | passed on attempt 2 (attempt 1 was cut off before any work). **Review found two faults the check missed**: a listed person's withheld real name bound; the listing rules were still in two places. The spec also carried round 56d's text by mistake; its unrelated edits were reverted | 209k |
| 57b | passed on attempt 1, with checks for both faults seen to fail first | 67k |

**E2b total: 276k** against 100 to 200k (1.4x; stop at 600k).

**Today's game with the new short names** (compared offline before and after): no change in how any of
2,520 scene and command pairs resolves, and no new question. The named thing now counts as mentioned,
so in 12 of 42 sample turns the storyteller also gets background on things that had already happened.
At 1B's start, nothing sent about the hidden token changed.

**Group 1 merged, 2026-11-30:** [PR #854](https://github.com/bcorfman/freytag-forge/pull/854),
`00df18ff`. The `main` run passed, including the staging deploy and evaluation.

**W5 done, 2026-11-30:** `World.create_batch`. Rounds 58 and 58b. Review of 58
found that the save copied only a hand-written list of fact types, and that a package test built the
game's module name from two strings to get round the boundary rule (my spec's wording led there).

| Round | Result | Codex tokens |
|---|---|---|
| 58 | passed; two faults found in review | 66k |
| 58b | passed on attempt 1 | 47k |

**W5 total: 113k** against 120 to 250k.

**W6 and W10 done, 2026-11-30:** `worldkeeper/memory.py`. Round 59 passed on attempt 2, with the new
tests catching nine broken versions: **108k** against 150 to 300k.

**W7 and W8 done, 2026-11-30:** `World.add_connection`; round 60 passed on attempt 1: **77k** against
120 to 280k for the two. A connection works only from the older place to the made one, so it never opens
an authored place. Import also checks that stored connections are sound.

**S1 done and SD partly done, 2026-11-30:** the protected list (nothing reads it until E7), the three conditions,
and the patrol limit on the officers' research question. Rounds 61 (failed: one old test, and more old
setup changed than needed; 199k) and 61b (passed on attempt 1; 46k): **245k** against 120 to 270k.
Today's game changes: it reads the three conditions, and the officers' research question can no longer
come up while no officer is inside. Six old tests now set that up. Full run: 6253 passed, 34 skipped, 4
expected failures; Worldkeeper 335.

**Moved to before step 4.** The owner had chosen to write the clue data now, so this changes that
choice for two items. Both are story data for the paid comparison; step 3 does not need them.

| Item | Why it moved |
|---|---|
| The drawer's two-value state, set by the gap fact (**built 2026-12-02**, `flush` then `gapped`; 6 old tests updated) | Tried offline: today's storyteller would be told the drawer is "flush" from the start, and 26 tests fail, some on saved copies of its exact prompts |
| The second story's copy with conditions and placements (**built 2026-12-02** as `lighthouse-keeper-discovery`, one added `earn_when` line; the placements were already there) | Only the comparison uses it |

**Today's game, before and after** (offline, with the live game's storyteller class, 81 commands in
four states, and 6 more with the laptop in reach): with an officer inside, every command plays the same.
With none inside, the officers' research clue no longer comes up (6 commands about listening to them),
and the next clue takes its place in the short list. Reading the memory card picks the same clue as
before. The matching model is now asked the three new condition sentences; how it judges them is
untested (it would need a paid run).

**Fixed 2026-12-02 (owner approved):** the "rest of the files" clue (`k_sl_1a_d_r1`) now also needs
`josephine_warning_known`, so the first read always comes first. The recording-first route still reaches it;
a files-first read still closes it. One YAML line, the nine entry snapshots, `tests/test_1a_clue_order.py`,
and one old test (`test_research_fragments_then_files_can_both_be_earned`) now plays the recording first.
Ringer run `clue-order` (103k tokens, 1 attempt).

**Group 2 merged, 2026-11-30:** [PR #855](https://github.com/bcorfman/freytag-forge/pull/855),
`9e9e6404`. The `main` run passed, including the staging deploy and evaluation. The owner then said:
merge all open pull requests once their checks pass, and continue step 3 without waiting for the
staging deploy.

**E6 is split in three**, because it is too big for one task: E6a invented things (T02, T03, T07,
T09, T24); E6b people and groups, with review and the per-scene limits; E6c what the model is told
about inventing, and the scorer's new terms. Places stay with TR3. Promises stay with E11, so T08
(a person who makes a promise) finishes there.

**E6a done, 2026-11-30:** invented things. Cases T02, T03, T07, T09 and T24 pass. Today's game does
not change. Full run: 6266 passed, 34 skipped, 4 expected failures. Rounds 62 and 62b: **223k** (E6
is 400 to 800k in all).

| Round | Result | Codex tokens |
|---|---|---|
| 62 | failed only because the worker added a testing-runbook section outside its files (left out); the code passed. **Review found a bug the check missed:** the "before" world was not a copy, so putting a thing in an open drawer and shutting it was refused. It also re-coded two World rules and misjudged one nesting case | 156k |
| 62b | passed on attempt 1, with checks for all three seen to fail first | 67k |

**My rulings for E6b:** a new group counts as one of the scene's two new named people. People are
capped in the climax like any scene; only new places are barred there
([pacing review](../outcome-prototype/pacing-review.md)).

**E6b done, 2026-11-30:** invented people and groups, two per scene, always reviewed; reviews now work
without a discovery. Round 63 passed on attempt 2: **125k** (E6 so far 348k). Full run: 6274 passed.
One change not asked for was kept: after two unusable reviews the record now says why the piece failed.

**E6c done, 2026-11-30:** the request tells the model how to invent: two lines every turn, a third only
when the scene can take no new person, and the field rules in the reply format
([ruling](../new-game-plan/instruction-trimming.md#rules-for-every-line-added-later): the model decides
when to invent, so the two lines cannot depend on the command). Nothing is measured on a model. The
scorer gained `description`, `role`, `downgraded` and `no_thread`; it also no longer calls a good save
different because unordered lists come back in another order. Cases T02, T03, T07, T09 and T24 score a
clean pass. Round 64 passed on attempt 1: **117k**. **E6 total: 465k** against 400 to 800k.

**TR3 done, 2026-11-30:** invented places. One new place per scene, none in the climax, reviewed, and
reachable only from inside the ground the player can already walk. It never opens an authored place
that is out of reach. Kr can walk in, back, and in again after save and load. The four places that built
the list of review reasons are now one function. Round 65 passed on attempt 2: **169k** against 150 to
300k. Full run: 6282 passed, 34 skipped, 4 expected failures. **Group 3 changes only the new turn:**
nothing outside it imports it.

**Group 3 merged, 2026-12-01:** [PR #856](https://github.com/bcorfman/freytag-forge/pull/856),
`f97260b2`.

**E7 is split in two.** E7a: what needs review, a repair or a warning. E7b: the warning itself, saved
while it waits, with continue and go back.

**E7a done, 2026-12-01:** changes that touch a story need or a protected entity are reviewed; harm to a
protected entity by anyone but the player character is repaired; T30 and T31 pass. Rounds 66 (passed on
attempt 2; **review found two faults the check missed:** the held case was marked as undoing the whole
line, and the story's own events at the start of a turn counted as the reply's doing) and 66b (passed
on attempt 1). **278k** (E7 is 500 to 900k). Full run: 6287 passed.

**E7b done, 2026-12-01:** the waiting warning ([draft_pending](../../storygame/runtime/draft_pending.py)).
It survives save and load; continue adopts the saved candidate and runs only the last step; go back
restores everything. The live game's `RuntimeState` gained one field, left out of saves when empty, so
today's saves are unchanged. Rounds 67 (passed on attempt 2; **review found the record after continue
left out progress, others' moves, story beats and scene changes,** so a turn that moved the story on
would count as a stall) and 67b (passed on attempt 2). **334k.** E7 so far 612k of 500 to 900k. Full
run: 6292 passed. **Left for E7c:** the scorer's warning terms, and cases T19, T20 and T29.

**E7 done, 2026-12-01.** E7c added the scorer's warning terms; T19, T20 and T29 score a clean pass.
Rounds 68 (failed on 1 of 18 hidden cases: "pending" read the saved copy of the record; 132k) and 68b
(67k). **E7 total: 811k** against 500 to 900k. Full run: 6294 passed. T10 has a promise, so it
finishes with E11.

**E8 is split:** E8a the line itself; E8b the stored question and its answer; E8c the scorer's terms.

**E8a done, 2026-12-01:** a line of several commands, with one repair and four calls for the line, the
stop rules, a whole-line restore, and one publish of text and state together. A warning partway through
a line needed no extra code. T14, T15, T17, T21, T22, T23, T27 and T28 run as written. Rounds 69
(passed on attempt 1; **review found a serious fault the check missed:** the final safety check
swallowed every error and let a one-command line through, to hide that it was also reading refused
text) and 69b (passed on attempt 1): **180k.** Full run: 6307 passed.

**E8b done, 2026-12-01:** a "which one?" question is saved with its command, and an answer reruns only
that command, with one new instruction line that is sent only then. It uses the field today's game
already has, so saves do not change; today's reference code gained one public function. Rounds 70
(passed on attempt 2; **review found the check missed** that the choices were guessed again from the
first change only) and 70b (passed on attempt 1): **296k.** E8 so far 476k of 400 to 800k. Full run:
6311 passed.

**E8 done, 2026-12-01.** E8c added the scorer's line terms (round 71, passed on attempt 2: **116k**).
All nine multi-command cases score a clean pass, so E9 is now fully proven too (T23 and T28 were
waiting on E8). **E8 total: 592k** against 400 to 800k.

**Group 4, today's game:** the nine scene-start saves have the same content as on `main`, with no save
version change. In `tests/test_draft_turn.py`, `payload()` now leaves the stored question out of every
comparison in that file.

**Not wired, and needed before players move over:** nothing outside the tests answers a held warning
or a stored question (the web layer only knows today's warning). The new turn also writes the question
field that today's engine reads; that is safe only while one engine runs a session.

**For E11:** a harmful act the player chose to continue is not yet something the remembered detail can
bring back ([fun.md section 8](../outcome-prototype/fun.md#8-warnings-that-do-not-break-the-spell)).

**Group 4 merged, 2026-12-01:** [PR #857](https://github.com/bcorfman/freytag-forge/pull/857),
`f8ecfc66`.

**E11a done, 2026-12-01:** promises and relationships are reviewed and stored, all or none. Round 72
(passed on attempt 2): **225k.** Review found no fault. T10 scores a clean pass. One new instruction
line, always sent: "List every lasting promise or relationship in the commitments field.", with its
reply-format part. It is untested on a model. Full run: 6325 passed.

**E11 split** ([rulings](../outcome-prototype/contract.md#e11-rulings)): E11b thread state and events,
E11c the closing cue, E11d the open-threads and remembered request parts.

**For E12:** pursuit counts and cue history come from the turn records the caller passes in. Thread
facts survive save and load; the counts do not unless the records are saved too. E12 must save the
records or move the counts into facts.

**E11b done, 2026-12-01:** threads open, are pursued, pay off, close, lapse and survive go back and
save and load; T08, T09 and T10 score clean passes. Rounds 73 (passed on attempt 2; **review found
five faults the check missed:** a second promise about a thing opened nothing, a deadline could be 4
turns, plain things depended on old turn records, a last-turn thread was never marked left open, and a
held warning saved every earlier turn record) and 73b (passed on attempt 1): **275k.** E11 so far
500k against 250 to 500k, with E11c and E11d left.

**E11c done, 2026-12-01:** a thread pursued twice, or a promise past its deadline, gets the closing
line on a command's last piece while the thing is in view. Rounds 74 (failed: **review found** a
second thread for one promise and a needless wrapper; the check's own complaint was a renamed test)
and 74b (check passed after generating the missing test-timing entry): **270k.** No new instruction
text beyond the closing line already worded in E10b. Kr is always in view, so Kr's own promises are
cued at their deadline unless a story beat holds the cue; only another person's promise is likely to
lapse. Full run: all pass. E11 so far 770k against 250 to 500k, with E11d left.

**E11d and E11 done, 2026-12-01:** the request lists up to three threads in view and, on a scene's
first turn, one earlier thing or promise, with the line "Use the remembered detail only when it fits."
(untested on a model). The world model gained one public lookup of a commitment. Round 75 (passed on
attempt 1): **106k.** **E11 total: 876k** against 250 to 500k (stop limit 1.5M).

**Not built:** [fun.md section 6](../outcome-prototype/fun.md#6-remembering-made-visible)'s second
choice, a past player choice from a ledger the scene reads. No such ledger exists, so a harmful act
the player chose to continue cannot come back this way.

**E12 done, 2026-12-01:** a go back, a lost line and a save and load return the counts, threads and cue
history. The turn records are now in the game's own save (`draft_log`, left out when empty; about
1.7 KB a turn, without raw replies and private draft text). `state.py`, today's file, gained that one
field; the nine scene-start saves and scene-start snapshots are unchanged. T20 scores a clean pass.
**Faults found:** a closing cue on a warned turn the player continued never counted as sent (from
E11b), and an undone turn's record still fed the goal-cue, pressure and hint counters (from E7).
Round 76 (E12a, passed on attempt 1: 98k) and rounds 77 and 77b (E12b: 173k; 77b strengthened a weak
saved test). **E12 total: 271k** against 150 to 300k.

**E13a done, 2026-12-01:** off route, the model may propose one detour; the engine checks it, starts it
as story facts and says it in one plain sentence. Also fixed (from E7): the turn that leaves the route
now records that fact, and the "can no longer finish" sentence is said once. The world model gained
`is_fixed`. Rounds 78 (review found the warned-offer, repeated-sentence, second offer rule and split
rules faults) and 78b (check passed after two saved tests were corrected by hand): **328k.**
Three new instruction lines, sent only with an offer, untested on a model.

**E13b and E13 done, 2026-12-01:** a detour ends won, left, out of time (the stake is destroyed, unless
it has since become needed or protected) or because the planned route is open again. **Review found
what the checks missed:** every ordinary turn could take the story off its route with no warning;
leaving rewrote the detour's scene; winning on a return dropped a sentence; another thing was
suggested when the detour's own were out of view; and the saved tests never played a turn. Rounds 79
(215k), 79b (160k) and 79c (84k). **E13 total: 787k** against 300 to 600k (stop limit 1.8M). The
Opus designer used about 197k Claude tokens, not counted in Codex totals.

**Step 3 is built.** Codex: RF 836k, E2b 276k, W5 113k, W6 and W10 108k, W7 and W8 77k, S1 and SD
245k, E6 465k, TR3 169k, E7 811k, E8 592k, E11 876k, E12 271k, E13 787k: **about 5.63 million**
against 3.0 to 6.0 million. No task passed 3x its top estimate.

**Request growth over step 3**, measured offline on 27 scene-start requests against `892fe523`
(before step 3): **3 more instruction lines on each** (13 to 22 lines now becomes 16 to 25, depending
on the scene and command; the lowest was 12, now 15) and **about 1,420 more bytes** (23 to 29%), about
1,240 of them in the reply format (the additions and commitments parts). Trim candidates, none
reworded because no paid run is approved to test it: "List each one you add in the additions field.",
"List every lasting promise or relationship in the commitments field.", the place line and those two
format parts.

**E14 is not complete:** of the 16 [bad examples](../../tests/fixtures/draft_turn/scorer-bad-examples.json),
B05, B08, B10, B13 and B15 have no scorer test. It was not a step 3 item.

