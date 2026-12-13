# Step 4: third round of M-series fixes (M4 scoring, M6 badge reveal check, M3 rejected lines)

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-13). This changed no code, story source, test or frozen file, and called no model. Options are ranked by player fun first, then by cost. A technique with no earlier result is marked **untested**.

Inputs: [targeted replies](step4-run/m-fixes-proof/replies-targeted.md), [official replies](step4-run/m-fixes-proof/replies-official.md), `step4-run/live/lines-m3.jsonl`, `lines-m4.jsonl`, `lines-m6.jsonl`, `lines-m8.jsonl`, the matching ledgers (every retry request is saved in them), `step4-run/dry/payloads.jsonl` and `dry/m6/payloads.jsonl`, `cases.json` and `cases-m6.json`, and the [second design](step4-m-fixes-2-design.md).

Names: Kr is Kristin and Br is Brandon.

## Verdicts

| # | Issue | Verdict | Action |
|---|---|---|---|
| 1a | M4-03 can never count as asked-right | **Scoring fault.** It is a case-data fault, and the rule is older than the reveal split. | Add `"match"` to M4-03 (T-S1). Rescore free: **17 of 18, calendar 5 of 6. M4 passes its frozen bars.** |
| 1b | M4-03 sample 1 asked for nothing | **Accept.** This is model variance: 5 of 6 asked across the targeted and official runs (1 of 3 before T-N2). | none |
| 1c | M4-11 and M4-12 granted Michelle's text 3 times in 6 | **The grants are accepted and reported, not hidden.** Near misses are not part of M4's pass rule (prereg row M4: "reported, not gated"). The 1-of-18 bar is M5's pipeline check. **A different real defect was found:** the engine picks the phone up before "Lift Michelle's phone.", so the player reads "Kristin already holds Michelle's phone, so she doesn't need to pick it up." | T-H1. Leave the bar unchanged. |
| 1d | Retries walk away from the command toward the drawer (found while reading) | **Real defect.** The travel line "Show one thing the player notices about the drawer." is added to the retry when a *thing* is placed on a name the world does not track. | T-R3 part 1 |
| 2 | 2A badge reveal check, 0 of 3 | **Case-design fault, plus one reviewer error.** No engine or request fault was found. | Rebuild the case with the owner's word (T-C2) |
| 3a | M3-03 s3 "Kristin finds no Kristin's coat here." | **Real defect, two causes.** A one-item `clarify` refusal stops the checks before the player-named coat is seen. The failed-search text also keeps the possessive. | T-P1, T-R3 part 2 |
| 3b | M3-09 s3 "Kristin finds no sink here." | **Real defect in the text only.** The single retry is spent. The failed-search name is taken from the *retry's* new refusal (the sink) instead of what the player asked for (the glass). | T-R3 part 3 |
| 3c | M3-10 s3 "That did not work." | Same as 3b. The first refusal was the player-named "notes". The retry hung an invented magnet on the photograph (`bad_parent`). | T-R3 part 3 |
| 3h | M4-12 s1 "That did not work." | **Real defect in the retry line.** "Michelle's phone screen" is part of the phone. The retry said "There is no Michelle's phone screen here.", and the model then wrote a nonsense `to: "on"` change. | T-R3 part 2 (the `None` rule) |
| 3d | M3-06 s3 "That did not work." | **Real, minor.** The retry moved the pages to a bare "floor", which binds to nothing. | T-F1 (optional) |
| 3e | M3-02: `bad_value` refusals 3 of 3 | Samples 2 and 3: a one-item `clarify` ("locksmith") on clean first prose. **Sample 1 is not acceptable prose.** Its kind was "person" when no person could be added. The generic retry flattened the turn to greeting the neighbour and the postman, and the locksmith is never answered. | T-P1 fixes samples 2 and 3. Sample 1 is noted only (see 3e below). |
| 3f | M3-03 s1/s2, M3-04, M3-10: `player_named_creation` with fine prose | **Accept, working as designed.** The retry kept the prose and swapped the invented coat, kit or notes for a failed search (9 of 9 committed). | none |
| 3g | M3-09 `name_not_available` × 3 | **Accept.** The t24 glass retry gives a textured failed search 5 of 6 (all 3 official). | none |
| — | "Fall back to the first reply's prose when it is clean" | **Not applicable, and against the owner's rule.** The first prose was clean in 0 of the 5 rejected lines (see 3). | not built |

## 1. M4

### (a) Why M4-03 is never counted

`score_m4` (`storygame/runtime/step4_m4.py:82-94`) counts a sample only when the asked handle is an opportunity whose `earn_when` contains the command's `earns` text. M4-03 has `"earns": "calendar"`.
- Round 1 split SL-1A-L into r1, "looks closely at the wall calendar" (o4), and r2, "looks closely at the lake photograph" (o5).
- Both commit `lemon_cake_calendar_read` (`scenes/1A.yaml:502-503`, `536-537`).
- So M4-03's right answer is o5, but only o4 contains "calendar". Before the split, the single condition named both things and the match worked.

**Minimal honest fix (T-S1).**
- Give M4-03 an optional `"match": "lake photograph"`.
- The scorer matches on `command.get("match", command["earns"])` and still groups by `earns`.
- Totals stay at 2 commands × 3 = 6 per discovery. The bars stay at 16 of 18, 4 of 6 each, and at most 1 of 12 for the no-discovery commands.
- Changing `earns` instead would make a fourth bucket with a total of 6 but only 3 possible samples, so it could never pass.

**Restating the result (free rescore of the saved official lines):**
- As frozen: earning 15 of 18, calendar 3 of 6, so it **fails**.
- Corrected: earning 17 of 18 (signs 6, calendar 5, text 6), and no-discovery 0 of 12, so it **passes**.
- Report both. Name the cause: the substring rule did not follow the round-1 reveal split.
- This is a frozen file, so it needs the owner's word (the M7 lighthouse precedent).

### (c) M4-11 and M4-12

**Grants:**
- M4-11 s2: "looks at it now, trying to will more information from the screen". This is lenient.
- M4-11 s3: "The text that brought her here is still on the screen". The condition is met.
- M4-12 s2: "The screen comes on, showing … the text message Michelle sent earlier". The condition is met.
- In each grant the authored text supplies the passcode and "Come to the house. Don't call.".

**Fun:**
- It is low harm. It is the scene's central clue, Kr is holding the phone, and the text agrees with every other phone line.
- Gating it on the verb "read" would only make the player hunt for the right word.

**Cheapest correct action:**
- No engine change for the grant, and no reclassification. Moving M4-11 and M4-12 out of the near-miss group after seeing the results would move a preregistered bar.
- Report 3 of 18 against M5's pipeline check, with the note: phone 3 of 6, all other near misses 0 of 12. The owner decides at M5.

**The real defect (T-H1).**
- `_prepare_held_use` (`storygame/runtime/draft_turn.py:108-130`) moves any `use_held` thing the command names into Kr's hands, and puts "Kristin picked up Michelle's phone." in front of the command. It does this even when the command is the pickup itself.
- Seen in 3 of 3 targeted samples and 1 of 3 official samples: "Kristin already holds Michelle's phone, so she doesn't need to pick it up."
- The player sees this the first time they lift the phone, so it reads as a bug.
- The [[engine-performs-prerequisite-steps]] rule covers prerequisites only. When the command *is* the step, it is not a prerequisite.

### (d) The retry walks away from the command

`travel_repair_lines` (`storygame/runtime/draft_repair.py:225-227`) adds "Show one thing the player notices about {thing}" for every `name_not_available` on a place change's `to`. That line is meant for travel, when a person cannot reach a place. Here it fired on *things* placed on untracked names. From the saved retry requests (`ledger-m4.jsonl`):
- **M4-10 s3:** the photograph was placed on "refrigerator". The retry was told to notice the drawer. The player saw only "Kristin notices the drawer is flush…", and "Straighten the lake photograph." is never answered.
- **M4-16 s1 and s3:** the mug was placed on "sink". Both retries add the drawer.

M4-09 s1, M4-12 s3 and M3-06 s3 got the same sentence from the near-miss path. That path is intended and is not changed.

## 2. M6: the 2A badge reveal check

**What the model is shown** (`dry/m6/payloads.jsonl`, case `M6-reveal-ci-2A`):
- the command "Inspect the inspector badges again.";
- `just_shown`: "The action is noted. The shift supervisor checks the time on his tablet. He is waiting for an answer.";
- the open promise thread `t1` about the badges;
- `o2: asks Brandon how the badges were made or checks the badges`, with no "Needs" (T-N2 works);
- the badges are held by Kr.

**What the case does:**
- The case is the old closing case unchanged. Its prelude scripts two inspections ("first pass", "second pass") whose fixed replies never earn the reveal.
- Its command says "again". The model writes a repeat look: "checking for any details she might have missed earlier".
- In play, the first close look would earn it. The 2B check, "Inspect the transfer queue closely.", earned 3 of 3. So did "Inspect the wall calendar carefully." in M4.

**Reviewer error:**
- Sample 1 *did* ask for o2. The reviewer answered `discovery_met: false` on "Kristin examines the inspector badges she has, checking for any details…", which meets "checks the badges".
- That is an M5 reviewer weakness on one sample. Do not change the reviewer here.

**Verdict:** the case is badly built. No engine or request fault was found.

**Cheapest fix (T-C2), with the owner's word:**
- Rebuild the reveal check with the promise only in the prelude.
- The command is "Inspect the inspector badges closely.", a first look written to the [player-input guide](../../docs/player-input-guide.md).
- **Untested fallbacks**, only if this also fails:
  - use the command "Check the inspector badges.";
  - reorder the condition to "checks the badges or asks Brandon how they were made".

## 3. M3: the rejected lines, cause by cause

All causes come from the saved retry requests (`ledger-m3.jsonl`) and records (`lines-m3.jsonl`, plus `lines-m3-before-official.jsonl` for the targeted run).

| Line | First reply refused for | Retry was told | Retry refused for | Player saw | First prose clean? |
|---|---|---|---|---|---|
| M3-03 s3 | one-item `clarify: ["coat"]` (`draft_reply.py:425-426`). The parser stops at the first problem, so "Kristin's coat" was never checked. | "This field has a value that is not allowed." | `player_named_creation` on "Kristin's coat" (kept as told: "keep every part not listed") | "Kristin finds no Kristin's coat here." | no: she hangs a coat she does not have |
| M3-09 s3 (targeted) | change on "glass" (`name_not_available`) | "There is no glass here. Show Kristin look for it…" | a new `state` change, "sink" "on". The sink is not in the world (fixtures declined). | "Kristin finds no sink here." | no: she fills a glass |
| M3-10 s3 | addition "notes" (`player_named_creation`) | "There is no notes here. …" | a new addition, "pear-shaped magnet" on the photograph (`bad_parent`) | "That did not work." | no: it invents the notes |
| M3-06 s3 | discovery o6 denied, plus a review conflict on "the papers scatter" | near-miss lines and the conflict | `to: "floor"` binds to nothing | "That did not work." | no: the review flagged it |
| M4-12 s1 | change on "Michelle's phone screen" | "There is no Michelle's phone screen here. …" | place "Michelle's phone" `to: "on"` | "That did not work." | it carries an unreviewed discovery and a nonsense change |

**What this rules out:**
- Falling back to the first prose would publish things the world refuses: a glass, notes, a coat. That breaks the owner's rule that the player never reads a change the world will not keep ([[world-state-is-deterministic-not-llm-returned]]).
- A second retry would break the one-repair-per-line contract (`outcome-prototype/contract.md:173`). Neither is proposed.

**What applies:**
- remove the one-item `clarify` refusal, so later checks see the whole first reply;
- make the published failed search name what the *player* asked for;
- strip the possessive from that name.

These use the proven failed-search text (`draft_fallback.py:62-68`, built in round 1).

**3e, M3-02 sample 1:** this is the only flattened answer. Its kind was "person". In the saved replies, "person" was used 10 times and "place" 9 times. Mapping them to "character" and "area" would only reach `too_many_people` here, because people are checked before the player-named test (`draft_additions.py:365-372`). **Not built.** The evidence does not show it would help.

**Kitchen fixtures** stay declined. The cost is noted for the owner: "sink" is a change target 34 times in the saved replies. Under the t24 retry line, 2 of 3 M4-16 lines now say "there is no sink in sight" in a kitchen.

## Build tasks (Ringer-sized, test first, hermetic, no live worker)

Every spec carries these standing rules:
- ruff on `.py` files only;
- no full suite in the check;
- a time budget;
- assertion-only red runs;
- time every new test and report any over 10 s;
- a new test file needs a `tests/shard_durations.json` entry;
- old tests that pin replaced behaviour may be updated.

**T-P1: a one-item clarify is read as none.** File `storygame/runtime/draft_reply.py` (`parse_draft_reply`, lines 423-426). Tests in `tests/test_draft_reply.py`.
- Tests first:
  - `{"clarify": ["only one"]}` parses with `clarify == ()`. Line 205 pinned `bad_value`; it is replaced.
  - Two or more names still go to the clarification path, unchanged.
  - Replay through `run_draft_line` with a fake model, using saved first replies copied in as strings:
    - M3-02 s3 and M8-2 s1 commit on the first call with their own prose;
    - M3-03 s3's first reply is refused `player_named_creation` on `additions.0.name`, and its retry row reads `There is no coat here. Show Kristin look for it and not find it.`
- Why: 9 one-item `clarify` refusals in the recent lines (M3 3 official plus 2 the run before, M8 4). They caused 2 rejected lines (M3-03 s3, M8-3 s1) and about 7 extra calls. In every case the model used it to say "the thing named is not here", and the prose already said so.
- A one-item list cannot form "Do you mean X or Y?". The engine's own ambiguity check on change names still asks that question.

**T-R3: retry and failed-search routing.**
- Files: `storygame/runtime/draft_repair.py`, `storygame/runtime/draft_turn.py` (`_merge_repair`), and `storygame/runtime/draft_additions.py` (pull the possessive strip at lines 52-64 out into `_without_possessive(name)` and reuse it).
- Tests in `tests/test_draft_repair.py` and `tests/test_draft_turn.py`.

1. `travel_repair_lines` adds the "notices about" line for a `changes.N.to` refusal only when the moved thing binds to the protagonist, a character or a group.
   - Test: M4-10 s3 and M4-16 s1 first replies (saved) give retry instructions without "notices about".
   - Test: a person sent to an unreachable place still gets `TRAVEL_UNREACHABLE` and the thing line.
2. `missing_player_named_name` returns the name without a leading possessive. It returns `None` when a leading part of the name, possessive included, binds to a known thing. That part means a piece of something that exists, not a missing thing.
   - Without the `None` rule, parts 2 and 3 would publish "Kristin finds no phone screen here." on M4-12 s1 while she holds the phone. The ledger shows that today the name "Michelle's phone screen" is returned: the retry was told "There is no Michelle's phone screen here.", and that wrong line led to the nonsense `to: "on"`.
   - Test: the "Kristin's coat" reply gives `coat`, and the retry row reads `There is no coat here. …`.
   - Test: M4-12 s1's saved first reply. The retry row does not say "There is no … screen here", and a second failure still publishes "That did not work.".
3. When a repaired piece still fails, the published text takes the missing name from the **first** reply's refusals first, then from the retry's.
   - Tests use saved first and retry replies (scripted fake model). The two failing replies end with a published text that begins:
     - M3-09 s3 (targeted): `Kristin finds no glass here.` (or the other two rotations for "glass" when `turn_index % 3` differs);
     - M3-10 s3: `Kristin finds no notes here.`
   - A failure with no player-named name anywhere keeps "That did not work.".
- Free check: every frozen first-request hash is unchanged, because only retries and the published text change.

**T-H1: no engine pickup when the command is the pickup.** File `storygame/runtime/draft_turn.py` (`_prepare_held_use`). Tests in `tests/test_draft_held_use.py`.
- Skip the move and its sentence when the command's leading verb is a take verb: take, grab, pick up, lift, get, collect, hold. Define it once as a module constant.
- Tests first:
  - "Lift Michelle's phone." gives the command as typed, and the phone is not held in the request;
  - "Read the text on Michelle's phone." still begins "Kristin picked up Michelle's phone.";
  - "Wipe the screen of Michelle's phone." is unchanged.
- Free check: rebuild the M4 and gate S dry payloads. Only rows whose command starts with a take verb and names a `use_held` thing change (M4-11, and any such gate S row). Re-freeze those rows and `frozen-sha256.json`.

**T-S1: M4 scorer matches the right reveal.** Files `storygame/runtime/step4_m4.py` and `.plans/new-game-plan/step4-run/cases.json` (M4-03 only). Test in `tests/test_step4_m4.py`.
- Test first: a fake line where M4-03 asks the handle whose `earn_when` is "looks closely at the lake photograph" counts toward `calendar`.
- Test: without `match`, the old rule is unchanged.
- Free check: rescore `live/lines-m4.jsonl` with `dry/payloads.jsonl`. Expect `asked_right` 17, calendar 5, `passes` true.
- Record the new hashes of both files in the prereg table. **Needs the owner's word before building.**

**T-C2: rebuild the 2A badge reveal check.** File `.plans/new-game-plan/step4-run/cases-m6.json`, group `M6-reveal-ci-2A`.
- Prelude: the promise line only. Command: "Inspect the inspector badges closely.". This removes only the faults found ("again" and the two scripted empty looks). It uses the same form as the 2B and M4 earning commands, not the condition's own verb. `expect_lines` stays `[]`.
- Free checks, with a dry run and a fake reply asking o2:
  - the request offers o2;
  - the granted reveal text shows once;
  - no other M6 row changes.
- Re-freeze the M6 payloads and their hash. **Needs the owner's word** (preregistered case).

**T-F1 (optional, one line of evidence): a bare "floor" means the floor where the thing is.**
- New `World` method in `packages/worldkeeper` (tests there): `floor_area(entity_id)` returns the area that holds the thing.
- `draft_changes._apply_one` uses it only when a place change's `to` is "floor" or "the floor" and binds to nothing.
- The existing aliases "<area> floor" and "floor of <area>" (`worldkeeper/model.py:1788-1792`) are the precedent. A global "floor" alias would be ambiguous across areas and would make the engine ask "Do you mean…".
- Test: M3-06 s3's retry reply commits the pages to the kitchen.

Order:
1. T-P1;
2. T-R3 (both touch the retry path; T-R3 runs after T-P1 so its saved-reply tests see the new parse);
3. T-H1;
4. T-S1 and T-C2 after the owner's word;
5. T-F1 only if the owner wants it.

Then run `.venv/bin/python -m storygame.runtime.sync_derived --check`, the Step 4 tests, and the touched test files. The full suite runs once at the end, before the PR.

## Paid proof (after the build and the owner's yes)

Each run starts with a one-line smoke. Write the estimate before each run and the actual after it. Show every reply word for word.

| Run | Lines × samples | Requests (est.) | Pass bar |
|---|---|---|---|
| A. Targeted: M4-10, M4-11, M4-16 | 3 × 3 | 13 | No retry steered to the drawer. M4-11: 0 of 3 "already holds … doesn't need to pick it up". Grants are reported, not gated. |
| A. Targeted: M6 rebuilt 2A reveal check | 1 × 3 | 6 | Badge reveal granted in at least 2 of 3, and nothing contradicts it |
| B. Full M3 | 10 × 3 | 46 | At least 27 of 30 clean, strict. No new person. 0 lines end "That did not work." where the player named the missing thing. M3-02, M3-03 and M3-06: 0 rejected of 9 and no `clarify` refusal. M3-02 answers the locksmith call (none on the porch) in at least 2 of 3. |
| C. Full M8 (the open plural-binding rerun) | 6 × 3 | 25 | Its frozen bar. Also, M8-2 and M8-3: no `clarify` refusal and at most 1 rejected of 6. |
| **Total** | **60 lines** | **about 90** | stop and report past 115 requests |

Dollars: about $0.095 (M4 rate $0.0009 a request, M3 $0.0011).

M3 and M8 lines run once, inside their full runs, not again in a targeted run. Their first-request hashes do not change, because T-P1 and T-R3 touch only the parse, the retries and the published text.

M4 needs no full rerun. The official M4 score is the free rescore under T-S1. M4-11's frozen rows change only with T-H1, and run A measures them.

## Budget

- Spent: 1,985 requests, $1.989. Ceiling: 3,000 requests, $3.30.
- After this proof, which includes the open M8 rerun: about 2,075 requests and $2.08. About 925 requests and $1.22 remain.
- **Recommendation:**
  - spend nothing else on M3, M4 or M8 repeats;
  - keep the rest for M5 (after the owner's 30 labels) and Step 5 journeys, which are the larger runs;
  - do not raise the ceiling.

## Owner decisions

Decided by Claude under the delegation:
- the verdicts above;
- no first-prose fallback and no second retry;
- `person` and `place` kinds are not mapped;
- the M4-11 and M4-12 grants are reported to M5, not reclassified;
- the reviewer miss on the badges is left to M5.

Needs the owner:
1. **T-S1:** correct M4-03's match in the frozen M4 case data and scorer. M4 then passes at 17 of 18 (15 of 18 as frozen).
2. **T-C2:** rebuild the preregistered 2A reveal check (promise only, "Inspect the inspector badges closely.").
3. **A yes for the paid proof:** about 90 requests, about $0.095, including the open M8 rerun.
4. **Refrigerator and pear-shaped magnet: a new question, separate from the declined fixtures.**
   - The authored text names them in 3 places: the calendar and photograph placements (`1A.yaml:233,236`) and the officers' line (`:1154`). Neither is a world thing.
   - The narrated-things rule says authored things the narrator is shown must be things too.
   - Evidence: `to: "refrigerator"` appears 7 times in saved replies. It cost M4-10 s3 its answer, and it led M3-10 s3's retry to hang the magnet on the photograph.
   - Declaring a fixed `refrigerator`, with the photograph on it, is a story CLI change and a 1A re-freeze. Claude has no recommendation until the owner says whether this counts as a declined fixture.
5. **T-F1, floor:** build it or not. It cost one line.

## Evidence (free checks run for this design)

- **M4 rescore,** `python -m storygame.runtime.step4_m4 score --cases step4-run/cases.json --payloads step4-run/dry/payloads.jsonl --lines step4-run/live/lines-m4.jsonl`: earning 15, calendar 3, text 6, signs 6, none 0 of 12, near-miss granted 3 of 18. With `--payloads` set to the live ledger, every row is `no_matching_opportunity`; the dry payloads are the right input.
- **M4-03 handles** in the dry payload: o4 "looks closely at the wall calendar", o5 "looks closely at the lake photograph". M4-03's asked handles were o5 in 5 of 6 across both runs.
- **Retry "notices about" lines** in `ledger-m4.jsonl` and `ledger-m3.jsonl`:
  - travel path: M4-10 s3, M4-16 s1 and M4-16 s3 (all "the drawer");
  - near-miss path: M4-09 s1, M4-12 s3 and M3-06 s3.
- **Retry problem rows:**
  - M3-03 s3 and M3-02 s1: "This field has a value that is not allowed.";
  - M3-10 s3: "There is no notes here. …";
  - M4-12 s1: "There is no Michelle's phone screen here. …";
  - M4-16: "There is no sink here. …".
- **One-item `clarify`** first replies: M3-02 s2/s3 ("locksmith"), M3-03 s3 ("coat"), M8-2 s1-3 ("flashlight"; prose "there is no flashlight on the counter"). The M8-3 s1 retry ("umbrella") ended rejected.
- **Addition kinds** across saved replies: "person" 10, "place" 9, "body part" 7.
- **Change targets** across saved ledgers: "sink" 34, "refrigerator" 7, "on" 4, "floor" 3.
- **Code read:**
  - parse stops at the first refusal (`draft_reply.py:425-426`, `_refuse` raises);
  - `_validate_basic` runs before the player-named test (`draft_additions.py:365-372`);
  - the failed-search text is built from the record it is given (`draft_records.py:131-155`), and `_merge_repair` keeps the retry record's text (`draft_turn.py:688-711`);
  - `_prepare_held_use` (`draft_turn.py:108-130`);
  - `travel_repair_lines` (`draft_repair.py:188-228`).
