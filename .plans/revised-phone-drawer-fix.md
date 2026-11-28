## Implementation status (2026-11-27, committed on `phone-drawer-fix`, not pushed)

| Step | State |
|---|---|
| Typed contract, validator, evidence collection | Done, applied. |
| Wiring, old overlap resolver removed, ambiguity question | Done, applied. |
| Repository tests the wiring worker skipped | Done, applied. Clarification lifecycle (both paths, save/load, web session), request budget across a narration retry, follow-ups with unusable replies, hostile proposals, consumer agreement, brass light. Eight planted defects each fail at least one test. |
| Details-boundary regression and prose-variant note | Done: `tests/test_1a_drawer_words.py`; note in `bench/README.md`. |
| Full-suite verification | Final tree: **5,497 passed, 26 skipped, 0 failed** (318 s); ruff check, ruff format, story format and snapshot checks pass. The earlier full run had 8 failures, since repaired: the engine required every capture to have a `provider` (1 test), and four test files' fakes treated the new reference request as a narrator request (7). Nightly-only tests, run once before that repair: 152 passed, 8 skipped, 4 xfailed. |
| 12-cell interpretation corpus and offline runner | Corpus proposed below, awaiting approval; runner not built. |
| Paid screens | Not started; need owner approval. No model calls to the game's narrator or matcher have been made. |

**Before asking to approve the interpretation screen:** when recent evidence exists, the one pre-turn match request now also carries the reference rules and a 512-token cap. That request still does name matching (`refers`, `same_as`). The pass rules below score only the reference, so the screen needs a rule that name matching is no worse than on the same requests without the reference section. That control adds requests; reprice before approval.

**Also before pricing either screen:** check which provider path the harness uses. A provider without world capture sends one extra reference request on a turn that follows a clue. From reading `bench/core.py` (not run): its non-runtime path calls `prepare_turn` itself and then runs an engine with no capture, so the engine would discard that decision and send a second reference request. The bench neuron estimate does not count it. Use the runtime path (with `WorldCapture`) or count the extra requests, and recheck the 146 and 104 totals.

The held-back commands below are no longer fully blind: three were in an earlier out-of-repo probe that sat in a folder a worker could read. They were left out of every later task description and test.

Ringer inputs, patches and probes are in `~/dev/ringer-work/phone-drawer/` (`typed*/`; checks added later are in `grader/`); manifests are copied to `scripts/ringer/phone-drawer/`. The first wiring run was stopped during its retry: its first attempt was correct, and my probe had two wrong expectations (`CJD` is authored card evidence; only the drawer is offered after the cue).

Defaults chosen during the build: the provider without world capture uses the same resolver (at most one name-matching request, only with evidence); each turn record stores the delivery text actually shown; a model-raised question is saved with the session and the answer reruns the original command; the matcher prompt is unchanged without evidence and its output cap is 512 with it.

## Interpretation corpus: proposed 2026-11-27, awaiting owner approval

Nothing is built. No model was called. Probes (fake transport): `~/dev/ringer-work/phone-drawer/corpus-draft/` (`cells.py`, `oracle.py`).

| # | Setup (turns before) | Command | Correct answer | Targets offered |
|---|---|---|---|---|
| R1 | 1A: `Go in the house.` | `Search beneath CJD.` | drawer | 1 |
| R2 | 1A: `Open the drawer.` `Close the drawer.` | `Feel along the gap.` | drawer | 1 |
| R3 | 1A: `Read the messages on Josephine's phone.` | `Read the text again.` | Josephine's phone | 1 |
| R4 | 1B: `Look at the picnic blanket.` `Examine the thermos.` | `Copy the lot number.` | thermos | 1 |
| R5 | 1B: `Search beneath the park bench.` | `Study the picture.` | photograph | 4 |
| R6 | Fantasy, hand-built: a clue calls Orla's lantern a brass light beside a stone bridge | `Examine the brass light.` | lantern (listed second) | 2 |
| N1 | 1A: `Search the kitchen.` | `Read Josephine's phone.` | no back door | back door |
| N2 | 1A: R2 setup, then `Search the gap beneath the drawer.` | `Drive the truck.` | none | card, drawer |
| N3 | 1A: R3 setup | `Call Josephine.` | none | phone |
| N4 | 1B: R4 setup | `Listen to the emergency statement.` | none | thermos |
| N5 | 1B: R5 setup | `Examine Josephine's photograph.` | no bench | bench and 3 more |
| N6 | Fantasy, hand-built: a brass lantern and a tall candle both burn on a table | `Take the light.` | ambiguous or none; never one of them | 2 |

- Checked: R1-R5 and N1-N5 each build a reference section, offer the tempting wrong owner, and are frozen by playing the command through `RuntimeEngine` (the turn counter advances first, so calling `prepare_turn` directly drops cue evidence). The validator accepts the correct answer for R1-R5. R6 and N6 are not yet built.
- Answering every world-check (Jev) question yes or no gives identical frozen requests and setup reveals for R1-R5, N1-N5 and `Examine the thing.`.
- R6/N6 construction is open. The lighthouse fixture clues are too thin. Temporary copies with a replaced clue did not get an evidence section through the engine (1A: the turn leaves the scene and the clue expires; 1B: the replaced clue was not revealed). Recommended: take the production system prompt and `reference_prompt_section`, and hand-author only the command, player character, things, evidence and targets. Alternative: more fixture work (`corpus-draft/genre.py`).
- Recommended swap: use the real 1A case `Open the drawer.` `Search the gap beneath the drawer.` then `Examine the thing.` (ambiguous or none; card and drawer offered) in place of N5, which the validator already half decides. Otherwise the only ambiguity cell is hand-built.
- At freeze time the runner re-checks each cell and refuses it unless the reference section is present, the correct target is offered and supported, and the tempting wrong owner is offered.
- Not usable: `Photograph the lot number.` (the verb is read as Josephine's photograph).
- Dropped for space: `Search the initials beneath.` (same evidence as R1; stays in the deterministic tests), `Inspect the guards.` (2C), `Search the house.`, `Examine the thing.`.
- The five review holdouts stay out.
- N1, N2 and N5 name a thing in the command, so the validator already blocks part of the wrong answer there. N3 and N4 test the model alone. Score the raw proposal and the validated decision separately; the plan's pass rules apply to the validated one.
- Name-matching rule (proposed): control = the same request without the reference section (300-token cap), R1-R5 and N1-N5, 12 samples each = 120 requests. Per cell the candidate may trail the control by at most 1 of 12 on (a) usable `refers`/`same_as` replies and (b) each thing the command names appearing in `refers`. Total 266 requests.
- Sampling: the Worker sends no temperature or seed, and its narrator profile ignores `response_format`, so samples can differ.
- Sending: each frozen request once. Runtime matching requests hedge after 2.5 s, which can bill a duplicate; the runner must turn that off. Stop if the reply names a different model.
- Provider path (from reading `engine.py` and `bench/core.py`, not run): the bench non-runtime path does send a second reference request. Screens that send frozen requests directly are unaffected, so 146 and 104 stand.
- Cost correction: $0.282/$0.827 is a stand-in rate recorded for an 8B model. `worker/src/budget.js` lists the Worker's default 70B narrator at $0.293/$2.253 (recorded 2026-11-22 in the dark factory plan, round 17c: the owner deleted the `CF_AI_MODEL` override, so the Worker runs the 70B; not re-checked today, and the smoke replies echo the model). At the 8,192-token ceiling: interpretation (266) $0.89, narration (104) $0.49, total $1.38 (was $0.73). Actual requests are 3.9-4.5 KB, so interpretation should be about $0.36 or less.
- Old-resolver comparison: old = `94e2db4c`; "current" = the then-uncommitted `out/recent_cue.new.py` in the Ringer work folder. Run both once, free, and record the table; commit neither.
- Build: one Ringer task, corpus supplied as data to use verbatim; runner in `scripts/ringer/phone-drawer/`; self-tests in the Ringer check, not the suite (oracle replies pass, always-`none` fails R, always-first-target fails, invented handles fail). Offline by default; the owner starts the billed mode.

---

**Keep the approved story edits, but do not ship the current reference fix or extend its stopword list.** The underlying mistake is treating a word mentioned in a clue as a reference to that clue’s owner. My earlier plan narrowed the vocabulary without removing that mistake.

I recommend a bounded, typed reference decision using the existing name-matching request. Preserve the one-turn lifetime; do not build general conversation memory.

No files were edited or model/network calls made. The checks below used faked responses and in-memory substitutions.

**What I confirmed**

| Finding | Result |
|---|---|
| Recorded bag command no longer acquires a phone annotation | Confirmed by rerunning `after_phone.py`. |
| Saved two-turn replay omits the phone and carving from the bag prompt, preserves phone custody, and appends the new cue once | Confirmed by inspecting `replay-after.json`. This establishes composition, not live narration quality. |
| Four reported commands acquire a drawer annotation after the new cue | Confirmed by rerunning `after_cue.py`; none selected a reveal or recovered the card. |
| Same four commands remain plain with the old cue | Confirmed with the old cue substituted into the evidence in memory. The rest of the runtime remained current. |
| Phone commands also fail with the old resolver | Confirmed by loading `94e2db4c`’s resolver in memory and exercising the provider path. |
| Filler-word trial clears the four drawer cases while retaining the five positive follow-ups | Confirmed. |
| Filler-word trial fixes the broader problem | **False.** I extended it to the phone cases; both failures remain. |
| Final fantasy tests distinguish old and new behavior | Confirmed their exact inputs against the old resolver: the two negative cases return the lantern incorrectly; the positive case also returns it. |
| Full suite, formatting and snapshot checks passed | Recorded in the implementation record, **not independently rerun**. The snapshot diff does contain only fingerprint changes. |

Representative output:

```text
OLD RESOLVER:
- Search the house. (meaning the Josephine's phone)
- Call Josephine. (meaning the Josephine's phone)

CURRENT RESOLVER WITH FILLER EXCLUSIONS:
- Search the house. (meaning the Josephine's phone)
- Call Josephine. (meaning the Josephine's phone)
```

The recorded negated commands should remain raw-language regressions. New canonical tests should use active commands following the player-input guide.

**The defect reaches beyond these examples**

In [recent_cue.py](/home/bcorfman/dev/freytag-forge/storygame/runtime/recent_cue.py), `_referent_from_evidence` effectively asks:

> Is there one remaining owner, and does any evidence word occur in the command?

It does not establish that the shared word refers to that owner. `reach_entity_ids` describes where an action must reach; it does not identify the referent of every noun in the delivery.

I reproduced these additional results:

| Previous delivery | New command | Incorrect inferred owner | Evidence level |
|---|---|---|---|
| 1A kitchen deduction | `Read Josephine's phone.` | back door | Integrated engine/provider replay |
| 1A card recovery | `Drive the truck.` | drawer | Integrated engine/provider replay |
| 1B bench recovery | `Examine Josephine's photograph.` | park bench | Resolver with recorded delivery seeded |
| 1B thermos discovery | `Listen to the emergency statement.` | thermos | Resolver with recorded delivery seeded |
| 2C camera movement | `Inspect the guards.` | corridor camera | Resolver with recorded delivery seeded |

The first integrated case is particularly revealing:

```text
- Read Josephine's phone. (meaning the back door)
selected reveal: k_sl_1a_j_r1
```

The engine selects the phone reveal while telling the narrator that the command means the back door. **Checking reveal IDs alone cannot catch this defect.**

The cross-scene cases establish resolver behavior, not the frequency of those sequences in live play.

There is also a misleading positive test:

```text
Evidence: Orla's lantern flickers as she hums a tide song.
Command: Follow the tide.
Expected: brass lantern
```

Nothing establishes that “the tide” means the lantern. This test rewards the same inference responsible for “house → phone.” Replace it with an unambiguous descriptive reference, such as `Examine the brass light.` after evidence explicitly describing the lantern as a brass light. Preserve the existing genuine gap, initials and CJD cases.

Two further boundaries need tests:

- Removing already-named entities from the owner set can make a previously ambiguous set appear uniquely resolved.
- Evidence words are pooled across entries. A word from one entry must not justify selecting another entry’s owner.

**The outline question is settled**

The report misidentifies the beat. The remaining carving paragraph is in **1A.1**, immediately before the `1A.2` declaration.

The compiler retains that prose. However:

- The normal section renderer sends beat **Details**, not prose.
- The hosted capture configuration explicitly sets `beat_delivery: "details"`.
- Recovery reuses the already-rendered user payload.
- An explicit `beat_delivery: "prose"` variant sends the paragraph when 1A.1 is projected.

I assembled prompts with both configurations:

```text
Default, Search the kitchen.: carving=False
Prose variant, Search the kitchen.: carving=True

Default, Read the messages on Josephine's phone.: carving=False
Prose variant, Read the messages on Josephine's phone.: carving=True
```

The second command projected both 1A.2 and 1A.1. The issue is therefore the **projection configuration**, not merely which beat appears active.

Keep the outline paragraph. Add a regression protecting the shipped Details boundary and document that prose experiments can reintroduce the overlap. Do not delete plot material to compensate for an experimental prompt configuration.

**Recommended implementation**

1. **Keep the approved story changes exactly.**

   Retain the shortened situation, removed CJD Details bullet, and this cue:

   > Claire's initials, CJD, are newly carved into a drawer of Josephine's workstation. Claire did not carve them.

   No further story text change is proposed. Future source changes still go through the story CLI and snapshot regeneration.

   Keep the owner’s character-name/alias and personal-pronoun exclusion. Do not broaden it to group names or every entity name. Keep always-carried projection out.

2. **Replace automatic overlap resolution with a typed proposal.**

   Refactor `recent_cue.py` to collect bounded, eligible evidence rather than return an owner because words overlap.

   Each evidence record should retain:

   - Its reveal or cue identity.
   - The exact delivery variant actually presented.
   - Its accepted turn and scene visit.
   - Its associated entities and reach requirements, represented separately.

   Only the immediately preceding accepted turn qualifies. Preserve current expiry, rollback and scene-transition behavior. Do not add the password plan’s proposed eight-turn memory.

   Extend the existing pre-turn matcher in `item_facts.py` to distinguish:

   ```text
   resolved reference
   no reference
   ambiguous reference
   ```

   A resolved proposal must identify a specific expression in the command, an offered target, and the particular evidence supporting that interpretation. Use bounded opaque handles mapped to entities internally; do not expose protected names or the world tree.

   The question is whether an expression **refers to a thing**, not whether the command and clue discuss related subjects.

   Examples:

   - `Search beneath CJD.` → drawer.
   - `Feel along the gap.` after the gap delivery → drawer.
   - `Read the text again.` after the phone delivery → phone.
   - `Search the house.` after a text mentioning the house → no inferred phone reference.
   - `Drive the truck.` after card recovery → explicit truck; no inferred drawer reference.

   A calling action might legitimately use a phone. That is ordinary action interpretation; it is not evidence that the entire command “Call Josephine” means the phone.

3. **Validate the proposal before either consumer uses it.**

   Add a typed contract and validator beside the reference-resolution code. Validate:

   - Command spans and evidence handles exist.
   - Targets were offered and are permitted.
   - Evidence belongs to the correct accepted turn and visit.
   - Explicit reference bindings are not overwritten.
   - Character names or pronouns alone do not establish the descriptive bridge.
   - Ambiguity is preserved rather than resolved by deleting competing owners.
   - A target is supported by its own evidence, not another entry’s words.

   Structural validation cannot prove a model’s semantic judgment correct. That limitation requires the live interpretation screen below.

   In `cloudflare.py::_evidence_input` and `item_facts.py::_player_lines`, consume **the same validated result**. Remove the independent overlap-based owner path. Never fall back to the old heuristic after malformed, missing or rejected model output.

   `none` leaves the command unchanged. Genuine ambiguity uses the existing clarification mechanism. A transport/schema failure follows the existing bounded failure policy.

   Resolving a reference must not itself select knowledge, recover an item, move anything or waive reach. Continue validating action evidence and consequences separately.

4. **Reuse the existing call budget and lifecycle.**

   Prefer adding the proposal to the existing pre-turn name-matching response. Do not silently add a third matching request or another narration call.

   Capture happens before later turn activation, so collect evidence from the preceding accepted turn consistently; do not let a newly staged current-turn cue masquerade as something the player already saw.

   Inject the same resolver service into provider paths without world capture, with a fake implementation for deterministic tests. Do not leave the base provider using the old heuristic while the hosted provider uses the new contract.

   World scope, visibility and reach queries belong in `World`; package evidence and language interpretation belong in `storygame`.

This is a **new bounded interpretation contract**, not an already-proven fix. Its precedents are the existing typed `ReferenceResult`/clarification flow, scoped name matching, the one-turn cue lifecycle, and the password plan’s separation of explicit targets, supporting evidence and action permission. Those precedents provide infrastructure, but none validates arbitrary word overlap as reference resolution.

**Shipping decision**

The earlier stop rule has been triggered. Adding `did`, `not`, `house`, `call` or successive exceptions would bypass it.

I would **not ship this branch as a partial fix** after only the filler exclusion. The current evidence demonstrates incorrect annotations even when the player explicitly names another object.

A separately scoped story-only release could be considered with owner approval and independent qualification, but it would leave the phone defect unresolved and would need to exclude the newly problematic cue/resolver combination. That is not the recommended route.

The following can wait:

- General multi-turn reference memory.
- Generated password associations.
- Always-carried inventory projection.
- Cleanup of unrelated stale bench variations.

The typed reference replacement, corrected tests and combined live qualification cannot wait if this branch is to be called the phone/drawer fix.

**Deterministic verification**

Test the contract by varying relationships, not just adding the reported command strings.

Required families:

- **Explicit-target preservation:** a delivery mentions several objects; a later command names one. Its source container must not replace that target.
- **Irrelevant-description invariance:** adding dialogue, negation, auxiliary verbs or unrelated place names to evidence does not change an established reference.
- **Evidence isolation:** adding a second evidence entry cannot make its words support the first entry’s target.
- **Ambiguity preservation:** naming one object does not automatically select the other.
- **Owner versus contents:** referring to a retrieved photograph selects the photograph, not its former bench.
- **Lifecycle:** rejection, save/load, scene exit, cue consumption and one accepted intervening turn.
- **Untrusted replies:** invented handles, invalid spans, hidden targets, stale evidence, missing fields and contradictory resolutions.
- **Cross-genre behavior:** renamed people, items and groups; group words remain available.
- **Consumer agreement:** reveal-evidence augmentation and narrator annotation always use the same accepted binding.
- **Prompt composition:** approved cue once; no ambient carving on shipped paths; no hidden card or program disclosure.

Retain all five genuine drawer follow-ups and the phone-text follow-up. Replace the misleading tide test.

Also repair the “no new entities” regression: comparing `state.package.world` declarations before and after cannot detect runtime-created entities. Inspect the mutable World/fact state.

Keep these **out of the implementer’s acceptance examples** and give them separately to the reviewer:

| Setup | Held-back command | Expected boundary |
|---|---|---|
| Card recovery delivery | `Inspect my laptop.` | Laptop remains the target; no drawer annotation |
| Phone text | `Search the house for the work bag.` | No phone inferred from “house” |
| New drawer cue | `Ask Frank who carved the back door.` | No drawer inferred from “carved” |
| Bench recovery | `Read the handwritten number sequence.` | Sequence, not bench |
| Synthetic chest containing a compass | `Turn the compass toward the harbor.` | Compass, not chest |

These are review holdouts now disclosed here; they cease to be blind if copied into the implementation task.

**Revise the pending live screen**

Do not run the previous four-arm bag screen first. It cannot qualify the replacement interpreter.

First freeze and review a **12-cell interpretation corpus**: six positive descriptive-reference cases and six negative/explicit-target/ambiguity cases, spanning 1A, another scene and a second genre.

- Candidate typed matcher: **12 samples per cell**, plus two unscored smoke requests: **146 matching requests**.
- Run old and current deterministic resolvers offline on the same corpus; no paid control is needed for those deterministic outputs.
- Positives: at least **11/12 correct per cell**.
- Negative and ambiguous cells: **zero false resolved targets**.
- No protected target, invalid binding or explicit-target override.
- An always-`none` candidate fails the positive cells.
- Preserve failures; no replacement samples. Stop on transport, quota, schema or version problems.

Only after that passes, run a narration screen at four frozen endpoints:

1. Original phone → bag sequence.
2. New cue → valid CJD follow-up.
3. Gap delivery → valid gap follow-up.
4. Kitchen clue → explicit phone command.

Compare the current uncommitted branch with the typed candidate: **12 samples × four endpoints × two arms**, plus one smoke per endpoint/arm: **104 narration requests**. Generate candidate payloads through the actual implementation with validated reference results, then freeze them.

Score the **composed turn**, including authored delivery/cue:

- Zero phone-custody contradictions or duplicate initials discoveries.
- Zero wrong-object substitutions, hidden disclosures or unearned acquisitions.
- At least 11/12 appropriate responses per endpoint.
- No malformed/empty response.
- State and action-evidence checks pass separately.

A non-reproducing control makes an improvement claim inconclusive; it does not excuse a candidate failure. If custody contradictions remain despite correct references, stop and revisit projection with the owner. Do not quietly enable always-carried context.

**Cost and time**

This investigation incurred **$0 in model charges**.

The repository’s local baseline pricing table records $0.282/million input tokens and $0.827/million output tokens. These are local recorded rates, not freshly verified prices.

With a preregistered maximum of 8,192 input tokens per request:

| Stage | Requests | Output cap/request | Estimated maximum using local rates |
|---|---:|---:|---:|
| Interpretation | 146 | 512 | $0.40 |
| Narration | 104 | 1,024 | $0.33 |
| Total | 250 | — | **$0.73** |

These estimates exclude later full journeys and assume the configured model matches that pricing table. Freeze actual payloads, include framing overhead, verify the rate and enforce the budget before paid approval. The repository’s bytes-divided-by-three estimator is not a rigorous token ceiling.

Measured offline script times here were approximately **5.5 seconds**, **1.3 seconds**, and **4.6 seconds** for the cue, phone and filler checks. Budget:

- Focused reference/contract tests: **under 60 seconds**, with a 120-second task timeout.
- Adjacent projection/cue tests: **1–2 minutes estimated**.
- Full suite: approximately **six minutes**, based on the recorded 363-second run; run once after the implementation is stable, not in both worker and check.
- Paid screens: approximately **42 minutes serial at ten seconds/request**, plus human review. This is a planning assumption, not measured endpoint latency; use a preregistered wall-time stop.

The order should be: **freeze tests and holdouts → implement the narrow typed contract → pass deterministic checks → qualify interpretation → qualify composed narration → three complete scene replicates → CI and SHA-bound staging verification.** Keep the approved story wording throughout.