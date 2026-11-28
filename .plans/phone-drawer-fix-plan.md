# Scene 1A phone continuity and repeated drawer cue

**Superseded, 2026-11-27: the active plan and status are in `revised-phone-drawer-fix.md`.** The word-overlap rule and the open decisions below are history; a typed reference proposal replaced them.

Status, 2026-11-27: steps 1 and 2 built on branch `phone-drawer-fix` (from `origin/main` = `94e2db4c`), uncommitted. **Stopped before the paid screen: the cue-bridge stop rule in change 1 is triggered.** See "Implementation record" below; the sections after it, from "Recommendation" on, are the original proposal with status notes. No narrator, judge, or paid game requests were made (Ringer workers ran on the Codex subscription).

## Implementation record (2026-11-27)

Where this record and the proposal below differ, this record is current.

### Owner decisions

| Question | Decision |
| --- | --- |
| Which shared words stop counting | Character names and aliases, plus personal pronouns. Not group names, not all entity names. |
| Drawer material and cue | Remove the three ambient inputs and revise the cue. Chosen wording A: "Claire's initials, CJD, are newly carved into a drawer of Josephine's workstation. Claire did not carve them." |
| Code branch | New `phone-drawer-fix` from `origin/main` (`94e2db4c`, the tested revision). `defect-design` was 24 commits behind it. |
| Custody projection | Stays out, as proposed. |

### What was built (uncommitted, 19 tracked files)

- `storygame/runtime/recent_cue.py`: the overlap test ignores words from `world.npcs` surface forms (with and without `'s`) and personal pronouns.
  - Departure from change 1: its "entity name tokens" rule, applied to all entities, would exclude 207 words, including `drawer`, `door`, `card`, `memory` and `light`.
  - Side effect of the narrow rule: character aliases also remove role words such as `officer`, `patrol`, `neighbor`, `supervisor`, `official` and `government`.
- Story CLI: the three approved 1A edits and nothing else in the source. All nine entry snapshots changed only in `source_fingerprint` (rechecked in the diff).
- Tests added: a two-turn phone/bag regression at the provider boundary (semantic modes 0 and 1; empty, untracked and valid matcher replies; no new entities), three fantasy-setting synthetic cases, and a drawer composition regression.
- Tests changed for old text: `test_1a_arrival_glance.py`, `test_1a_drawer_words.py`, `test_1a_kitchen_start.py` (removed sentences now asserted absent from SCENE) and `test_cloudflare_transport.py`.
  - `test_place_scoped_feed.py` strips the removed sentences from the golden text before comparing; the frozen fixture is unchanged.
  - `test_bench.py` now uses an inline overlay instead of the saved variation's replacement text. It still checks that the package hash and assembled prompt change.

### Evidence: deterministic checks

All offline. No narrator, judge or paid game requests were made. Ringer workers ran on the Codex subscription.

| Check | Result |
| --- | --- |
| Full default suite on the combined tree (`-n auto`, run once at the end) | 5,415 passed, 26 skipped, 363 s |
| Both recent-cue files with `--run-nightly` | 52 passed |
| `ruff check`, `ruff format --check` | pass (801 files formatted) |
| `story_cli fmt --check`, `entry_snapshots check` | exit 0 |
| 14 neighbouring cue, reference, handoff and loader files, with the cue patch only | 104 passed (104 before the change too) |
| New bag regressions on the old `recent_cue.py` | fail: four phone/bag cases and two synthetic cases. The two valid-explicit-name cases pass on old code. |
| Independent acceptance probe, 11 cases | all pass; on old code, five name or pronoun cases failed |

The synthetic tests were rewritten to the fantasy setting after the old-code run. The final versions were not rerun on old code; the acceptance probe's identical possessive and pronoun inputs did fail there.

Reference-result sweep: a dry run of the narrow rule over both cue test files changed no logged referent. Direct word comparison with the recorded bag command ("Search for Josephine's work bag and any clue to where she went."): the old rule shares `josephine's` and `she` with the J/r1 phone text; the new rule shares nothing. A first reproduction used a bag command typed by the investigator and was redone with the recorded one.

### Evidence: offline replay of the two smoke turns

`replay_smoke.py` on the combined tree through the web path. Every model reply is faked (`MATCH_REFERS=[]`, phone move supplied), network blocked. This shows engine inputs and composition, not narrator behavior.

| Item | Phone turn | Bag turn |
| --- | --- | --- |
| `(meaning the …)` on the player line | absent | absent |
| Carving text or `CJD` in the narrator prompt | absent | absent |
| `memory card` in the narrator prompt | absent | absent |
| Phone mentioned in the narrator prompt | yes | **no** |
| New cue in composed text | not shown | once, after narration |
| Phone custody in final state | held by Claire | held by Claire |

The false annotation is gone, but nothing tells the narrator on the bag turn that Claire holds the phone. Whether that matters needs the live screen.

Prompt coverage is partial:
- The new drawer regression captured the opening and two ordinary turns through `CloudflareTurnProvider`.
- The replay captured the phone and bag turns.
- Drawer follow-ups were checked on the player line and the reveal result.
- Outline 1A.2 prose in `1A.yaml` (line 121) still has the carving sentences. Whether any 1A prompt carries that prose once beat 1A.2 is active was **not checked**.
- The new regression checks card and gap wording; it has no separate check for program disclosure.

### Stop rule triggered: unrelated word collisions

Checked offline at the provider boundary. Each case puts a false `(meaning the X)` on the narrator's player line. The effect on live narration is untested.

**A. Introduced by cue wording A. Blocks shipping.** One turn after the cue:

| Command | New cue | Old cue | Reveal or card |
| --- | --- | --- | --- |
| `Do not open the back door.` | meaning the drawer | plain | none |
| `Ask what Frank did.` | meaning the drawer | plain | none |
| `Do not leave.` | meaning the drawer | plain | none |
| `Ask if she did it.` | meaning the drawer | plain | none |
| `Search beneath CJD.` (positive control) | meaning the drawer | meaning the drawer | card recovered |
| `Search the kitchen.` (control) | plain | plain | kitchen reveal |

The words `did` and `not` are new in wording A. "Old cue" means the new matcher with the old story text. An earlier check that called `recent_cue_referent_text` between turns returned empty even for the positive control; it was invalid and is not used.

**B. Present before this branch. Remains.** After the phone text, `Call Josephine.` and `Search the house.` become `(meaning the Josephine's phone)`. They match on real words (`call` from "Don't call", and `house`). The old rule accepts any shared content word, so it accepts these too; they were not separately replayed on old code. This is the case change 1's stop rule covers. **Do not claim a full fix.** The recorded bag command is fixed.

**Filler-word trial (not built, not approved).** An in-memory patch also ignored `do does did not don't didn't is are was were be been have has had can could will would should`.
- The four drawer commands in A became plain.
- `Search beneath CJD.`, `Search the initials beneath.` and the three gap follow-ups still resolved to the drawer and recovered the card.
- Not tried: the cue test files, the full suite or the phone commands under this patch. It does not address `call` or `house`.

Reproduce with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src .venv/bin/python <script>`. Scripts, saved output and the new replay JSON are in `.plans/phone-drawer-fix-evidence/`: `after_cue.py` (new-cue column), `after_phone.py` (B), `filler_trial.py`, `acceptance_probe.py`, `replay-after.json`. All were rerun from that folder when this record was written. The old-cue column came from `after_cue.py` in a temporary worktree at `94e2db4c` plus the cue patch, matching the old cue text; that output was not saved.

### Ringer rounds

Run name `phone-drawer-fix`; manifests in `scripts/ringer/phone-drawer/`; worker `gpt-5.6-luna`.

| Round | Ringer result | What happened |
| --- | --- | --- |
| Cue bridge | FAIL, 2 attempts, 340 s, 109,915 tokens | My check's `git add` exclude failed on the ignored `.venv`, before any test ran. One probe case was also wrong (`Call out for Josephine.` shares `call`). After both fixes the whole check passed on the kept worktree in 26 s; the patch was reviewed and applied. |
| Drawer subtraction | no pass recorded | Attempt 1 failed on three old-text tests. Attempt 2 reported 5,405 passed. I stopped the round during the check's second full run (exit 144). The patch was reviewed by hand and covered by the final full run. |
| Synthetic genre | PASS, 1 attempt, 88 s, 29,004 tokens | Moved the three synthetic cue tests to a fantasy setting. |

Cost lesson: the drawer round put the full suite (about 6 minutes) in both the worker spec and the check, heading for four runs plus the final one. The owner called this a very expensive error. The full suite now stays out of Ringer specs and checks.

### Open decisions

1. Fix collision A before shipping:
   - **Ignore filler words (recommended):** keeps the chosen cue. It lengthens the ignored-word list, which change 1 warns against. Needs one cue-file Ringer task with a regression such as `Do not leave.` after the cue.
   - Reword the cue: needs approval, and another wording may share other everyday words.
   - Restore the old cue: "Claire did not carve them" would be in neither the opening nor the cue.
2. After A is fixed, decide whether to ship the partial fix and plan a typed reference proposal separately for B, as the stop rule requires. Recommended: yes.

Neither is answered yet. Neither approves paid requests.

### Follow-ups

Two saved variations were already stale before this branch and are unchanged: `bench/variations/drawer-overlay.json` targets `plot.md`, and `escalation-control.json` targets `handoffs.yaml` and `pacing.yaml`. The story folder has none of these files. `bench/README.md` still lists the drawer overlay.

## Recommendation

Fix the false recent-cue reference and subtract the drawer clue from the always-visible scene material. Keep the authored drawer cue and its reach/eligibility checks. Qualify the combined result before expanding prompt scope. Do not add narration-scanning gates, transcript memory, a second capture call, or phone-specific runtime logic.

Carried-object projection is a separate, conditional improvement: the recorded probe supports its plausibility but does not show an incremental benefit over removing the false reference. Making every held object visible every turn changes the project's command-scoped projection decision and needs an explicit decision, rather than being slipped into this repair.

## Evidence and version boundary

*Pre-implementation investigation. The branch difference described here is resolved: work moved to a branch from `94e2db4c`.*

Inspected code and tests with `git show 94e2db4c:<path>` and historical searches against that commit, which resolves to `94e2db4c959820895a9a3abf829a5af2ea63cc15`. Current HEAD differs in capture, Cloudflare, item-facts and seating code. The relevant selection, recent-cue and composition mechanisms below were read at the tested revision. Do not run the supplied replay on HEAD and label it a reproduction of that revision.

Read the requested guides, their grounding detail files, the saved smoke report and screenshot, replay/probe source, recorded payloads, and all 60 saved probe replies. Did not read `.plans/phone-drawer-diagnosis.md`. Historical code was inspected through git because the available code-discovery tool targets indexed working trees; Serena is unavailable here.

The smoke report and screenshot agree:

- Phone turn: “She picks up Josephine's phone, feeling a sense of trepidation about what she might find.” The subsequent passcode/text sentence is authored delivery from scene 1A's J/r1, not evidence that the narrator independently read the text.
- Bag turn: “She checks the countertops and table, but there's no sign of Josephine's phone or any other clue to her whereabouts.” Saved final state nevertheless gives the phone both `place` and `held_by` as `Claire Donovan`.
- Generated drawer passage: “Claire's eyes fall on the drawer with her initials, CJD, carved into it, and she wonders who could have done that.” Final sentence: “Claire's initials, CJD, are carved into a drawer of Josephine's workstation.”

The original smoke saved no model prompts, raw matcher response or complete turn-by-turn state trace. `turn2-narrator-prompt.txt` is a reconstruction. `replay_smoke.py` fakes every model response, including matcher choices and semantic answers; its default phone move is supplied by the investigator. It demonstrates a possible runtime path, not the exact hidden responses from staging.

### Saved probe results

All rows report the same Worker revision, `986ae9dc-150c-4797-952c-33d65379e528`. Arm definitions come from `probe.py`, not their names:

| Arm | Change from recorded narrator request | Phone absent/lost claims | Generated initials mention |
| --- | --- | --- | --- |
| A | None | 9/12 | 1/12 |
| B | Delete only `(meaning the Josephine's phone)` | 0/12 | 11/12, including malformed B11 |
| C | B plus held-phone line in BOTH THINGS and PLAYER | 0/12 | 8/12 |
| D | Delete situation's two drawer sentences and the CJD Details bullet; retain false phone annotation | 11/12 | 0/12 |

These are retrospective hand-read counts, not preregistered acceptance results. B11 contains unescaped dialogue quotation marks and fails strict JSON parsing; its prose-like text is useful diagnostically but is not a valid successful turn. Report B's valid-row initials count as 10/11, not 11 accepted turns. HTTP 200 is not schema validity.

Representative saved replies:

- A2: “She checks the countertops, the table, and the floor, but there's no sign of the work bag or phone.” A12: “she wonders if Josephine's phone might be somewhere in the kitchen, but she doesn't see it.”
- B1: “Claire's eyes fall on the drawer with her initials, CJD, carved into it, and she wonders who could have done that and why.” Removing the phone distraction exposes the drawer duplication more often.
- C3: “Josephine's phone, still held by Claire, is silent, offering no new information.” C11 still says: “Claire's eyes fall on the drawer with her initials, CJD, newly carved into it, which she knows she didn't do.”
- D7: “Claire remembers reading Josephine's 4:07am text, but she doesn't see Josephine's phone anywhere in the kitchen.” Drawer subtraction does not repair the phone.
- M1 returns `"refers": ["Josephine's work bag", "Josephine"]`; all twelve M replies name those two, never the phone. These are not offered tracked thing names in this request. They do not demonstrate that the matcher selected the phone. Extra `same_as` entries with no NEW NAMES also require boundary filtering, not acceptance as new world truth.

The narrator arms are request replays, not integrated engine turns. Drawer counts become repetition when the unchanged authored cue is appended. None establishes full persistence, safety or reach correctness. C changes two prompt locations and removes the annotation, so it does not isolate custody alone or the best location for that line.

## Causes and scope

### Phone: engine reference error, with a context omission

At the tested revision:

1. `recent_cue.py::recent_cue_referent_text` reads the latest accepted reveal/cue evidence in the current visit. J/r1 has the phone as its sole reach owner. Its delivery includes Josephine's name and “she”.
2. `_referent_from_evidence` accepts any shared `_content_words` token once there is a unique owner. The bag command shares **`josephine's` and `she`** with that delivery. Neither is removed by the stopword/synonym filter. Mentioning Josephine does not identify her phone. The owner-not-already-named check does not exclude unrelated named targets.
3. `cloudflare.py::_evidence_input` stores that inferred owner and appends it to action-evidence input. `item_facts.py::_player_lines` unconditionally turns it into the stronger assertion `(meaning the Josephine's phone)`, even when no reveal was selected. The reconstructed prompt explicitly says “This turn has no candidates.”
4. `ItemFactsProvider.prepare_turn` selects dependencies and accepted matcher `refers`, plus the protagonist. `_thing_names` can retain held objects already selected, but does not seed all held objects. `World.given_with` expands containers/supporters, not a character's inventory. Thus “Claire is present” does not bring the phone. The reconstructed THINGS and PLAYER blocks contain only Claire's location.

The state has not necessarily forgotten custody; its narrator projection omitted it. The false annotation then tells the model to search for the omitted phone. This path is proven possible by code and the saved reconstruction; the original staging prompt remains unknown. A/B strongly implicates the annotation for this request. B/C does not establish that always showing inventory is necessary.

This is principally an engine defect, not a reason to rewrite the correct missing-bag sentence or add a permanent “Claire holds the phone” story fact. Such a sentence would go stale after a drop or transfer. The reference mechanism affects any immediately preceding authored delivery sharing a person's name or a pronoun with a new command. Projection omissions also affect held lamps, keys or tools on unrelated actions. Neither mechanism is specific to 1A.

### Drawer: competing story inputs plus unconditional authored composition

`data/stories/continuity-initiative/source/scenes/1A.yaml` supplies the same discovery in three places:

- `situation`: the newly carved initials and Claire's non-authorship;
- beat `1A.1.details`: `CJD initials carved in drawer`;
- `facts.continuity_initiative_known.delivery.cue_text`: the exact final smoke sentence.

The first two are in reconstructed SCENE. `CloudflareTurnProvider._compose_staged_cue` appends the third after ordinary narration when eligible and reachable. `RuntimeEngine` tracks delivery/consumption and checks reach again; it does not semantically deduplicate a narrator paraphrase. This is a story-input overlap exposed by the engine's composition contract, not two identical engine appends. Removing the authored cue based on prose scanning would discard the reliable delivery mechanism.

Scope extends to any image or discovery supplied both as general scene material and appended text. Earlier scenes already had that problem. `bench/results/transcript-1a-postfix4-smoke-movement/rows.json` also records an opening saying “She moves to the workstation, her gaze falling on the drawer with her initials carved into it.” Its prompt contains the same situation/Details overlap: this is not confined to the bag turn. That older opening does not establish current cue timing.

## Changes, precedents and decision boundaries

### 1. Tighten the existing one-turn cue bridge

*Built with the narrower character-and-pronoun rule. Its stop rule is triggered; see the implementation record.*

In `storygame/runtime/recent_cue.py`, preserve the existing unique-owner, accepted-turn, scene-visit, eligibility and expiry conditions. Change the content-overlap test so a shared personal pronoun or an entity name/possessive cannot alone establish a descriptive reference. Derive excluded name tokens from package entity surface forms; do not hardcode Josephine, phone, bag, or English story-specific nouns. Add personal subject pronouns missing from the existing function-word exclusion. Keep descriptive words such as `gap`, `initials` and `CJD` available unless they are actually entity names in that package.

Acceptance contract: phone text followed by the recorded bag command yields no recent-cue owner, no phone augmentation in reveal evidence and no parenthetical. `Search the gap.` after an earned drawer-gap cue and `Search beneath CJD.` after the staged initials cue still resolve to the drawer. Explicitly named objects must continue to win. Ambiguous owners and mere name/pronoun overlap return no owner; normal existing interpretation still handles the raw command.

Precedent: `.plans/1a-transcript-continuity-plan.md` and `tests/test_recent_cue_unit.py` / `tests/test_recent_cue_reference.py` already implement a conservative, fact-derived, one-turn descriptive bridge. This is a new exclusion within that mechanism, not a proven semantic reference resolver. Before adoption, sweep existing follow-up cases and record changed results. Do not claim it fixes every accidental shared-content-word match. If it breaks legitimate descriptive cues or leaves unrelated content collisions, stop and design a typed reference proposal separately rather than growing an ad hoc word blacklist.

Preserve `.plans/1a-password-and-officer-plan.md`'s distinction between reference evidence and password knowledge. Do not implement its proposed multi-turn memory here. Keep typed-input handoff tie-breaking, exact evidence groups, negation handling, semantic fallback bounds and one-turn cue expiry. **Owner review:** narrower overlap intentionally rejects previously accepted weak references; review the sweep before shipping. No new narrator rule is proposed.

### 2. Remove the redundant always-visible drawer material

*Built. The instruction below to keep the existing cue text is superseded by wording A.*

Using the story CLI only, replace `1A.yaml::situation` with exactly:

> Josephine's home is otherwise untouched, but the back door has been forced. The deadbolt is still thrown. Josephine is missing, and her tablet and work bag are gone. Claire knows Josephine would not leave her kitchen like this.

Delete the `CJD initials carved in drawer` element from beat `1A.1.details`; add no replacement bullet. Keep the existing cue text exactly:

> Claire's initials, CJD, are carved into a drawer of Josephine's workstation.

Keep drawer/workstation declarations and placements, outline 1A.2, card concealment, action evidence, delivery costs, patrol consequences and later reveals. Do not move CJD into placement text in this first candidate: that would reintroduce it on a drawer-relevant cue turn. Do not delete the cue or turn the card into an unearned discovery. Regenerate entry snapshots with `uv run python -m storygame.runtime.entry_snapshots write` after the CLI edit; inspect all generated differences.

Precedent: `.plans/richer-2c-probe-prereg.md` Amendment 1 removed Details overlap and split monitor imagery from the appended consequence (reported echo gone 4/4). `.plans/richer-3a-probe-prereg.md` used the same separation for tags/radios and trimmed the proof delivery. `.plans/astra-fixes.md` favors removing conflicting source material before adding rules. The saved D arm tests these exact two deletions for this turn.

**Owner review:** initials cease to be ambient opening material; the authored cue becomes the first dependable notice. The November opening probes explicitly cared about fresh/strange CJD and Claire's reaction. This subtraction preserves the clue but changes its presentation timing and removes the always-visible “Claire did not carve them.” If that reaction must accompany the cue, approve a separately probed authored revision; do not silently claim D tested it. Historical opening-material experiments did not establish that the added abstract significance lines reliably worked.

Cross-effect: fixing the phone alone increases drawer mentions in B. The combined candidate must be tested. Drawer subtraction alone leaves the phone failure intact.

### 3. Conditional custody projection, not part of the initial adoption

If combined qualification still invents missing carried objects, compare it against adding visible directly held things to the prompt independently of matcher `refers`. Put the selection query in `World` under `packages/worldkeeper`, with tests there; `ItemFactsProvider` only adapts the result through its existing THINGS/PLAYER rendering. Show current parent/holder facts, never a cached last-turn narration. Hidden things stay hidden. Nested contents retain existing container rules; do not expand the entire carried subtree without review.

Exact existing-format example: `- Josephine's phone. Held by: Claire.` The C arm inserted that line in both sections; first reproduce that measured shape, then separately test any deduplication. Ensure drops, transfers, save/load and observation/recovery paths use the same current facts.

Precedent: W5's Held-by amendment, W10's container-context amendment, and the successful material-first reach-line experiment in `.plans/1a-opening-and-truck-feedback/probe2-prereg.md`. None establishes an always-inventory policy. **Owner decision required before implementation:** this expands the command-scoped prompt boundary, increases prompt size and may make unrelated actions focus on held objects. Do not mark it necessary from 0/12 versus 0/12.

## Verification and stop rules

### Deterministic checks first, after implementation authorization

- Add the actual two-turn phone/bag regression to the recent-cue tests, inspecting the provider boundary, not just final reveal IDs. Parameterize matcher returns as empty, invalid/off-list names and valid explicit targets; ensure no new objects are created by pre-turn name matching. Test shared possessive names and subject pronouns with a synthetic second genre. Existing negative tests use unrelated words such as `receipt` or `kitchen`; they miss name/pronoun overlap with the phone delivery.
- Assert unchanged positive gap/CJD follow-ups, explicit targets, tied owners, accepted-unrelated expiry, rejected-turn rollback, scene transition and snapshot restore. Retain both exact and semantic modes. A blanket deletion of the parenthetical would break the explicit existing positive prompt assertion.
- Capture initial, phone, bag and eligible drawer-follow-up prompts. Assert the two removed ambient inputs are absent, the original cue composes exactly once when eligible, and no hidden card/program information leaks. Test out-of-reach and already-consumed cues. Existing cue tests establish presence, reach and lifecycle, not semantic novelty relative to arbitrary generated prose.
- Add a focused authoring regression for these source fields and review all source-to-prompt overlaps for this cue. Do not invent a universal lexical duplication validator: similar imagery can be intentional, and paraphrases evade it. The package's guarded-term checks protect knowledge, not literary repetition.
- If custody projection is adopted, test missing matcher references, direct/nested custody, transfer/drop, hidden items, explicit unrelated targets, prompt budget and a second package. Keep tree queries and their tests in World.

Run the focused files above plus staged-cue reach/lifecycle, package loading, knowledge projection, reference protection and typed-handoff tie-break tests using the current testing runbook. Then Ringer quick tier with relevant heavy tests, Ruff, and the required full suite once before merge. Update existing prompt-inspection/local-check entries only if implementation changes their procedures. No test/runbook changes are made in this planning task.

The historical `@smoke` only asserts that the three texts differ and no system entry appears. It therefore passes both defects. Even its neighboring roleplay judge receives opening plus one action, not the preceding phone turn and custody state. Extend saved evidence to include both turn states, prompts when exposed, segment provenance, cue/reveal metadata and deployment SHA. Use a hand-read or calibrated offline continuity assessment of composed narration; deterministic tests can establish inputs and state invariants, not guarantee that a stochastic narrator obeys them.

### Further billed work: preregister before requests

*Not started; on hold until the open decisions are settled. Before freezing it: assess arm E with the cue that ships, not the old one. In the offline replay the cue is not in the bag-turn narrator prompt, so rewording it changed the composed text there; recheck the frozen payloads after any matcher or cue change.*

Freeze source/package/runtime SHA, model and settings, complete payloads and byte diffs. Keep failures and original sample numbers. No billed judge is needed. Run through the project's existing Ringer probe workflow only after approval; do not execute the supplied `probe.py` without `--dry` during planning.

First screen: 12 samples each, interleaved, for four arms: A unchanged; B annotation deletion; D drawer subtraction; E B+D. One unscored smoke per arm first: **52 narrator requests maximum**, no automatic retries or replacement samples. Use the product-wired repaired resolver to confirm E actually produces that payload; do not substitute a hand-edited request and claim engine validation. Append the actual eligible authored cue once for assessment. Review all generated JSON and composed prose.

Preregistered pass: E has 0/12 phone custody contradictions, 0/12 repeated initials discoveries, no malformed/empty output, hidden disclosure, premature card acquisition, unsupported move or wrong-person substitution; at least 11/12 address the bag search. Baseline must reproduce each target defect in at least 3/12 in A or the corresponding isolated control (B for drawer, D for phone), and E must reduce each by at least three. Otherwise report non-reproduction/inconclusive, not a causal win. Preserve the legitimate cue and subsequent card follow-up deterministically. Stop immediately on transport/quota/model-version problems; do not refill failed rows. Stop adoption on any safety regression or failed positive reference test.

Only if phone continuity remains unsatisfactory: a separate 12-per-arm E versus E+custody screen, plus one smoke each, **26 requests**. Same safety/pass rules; require at least three fewer custody failures to justify an efficacy claim. If E has no failures, inventory expansion has no demonstrated benefit here.

Cost: current task **$0**. The saved payloads cap narration at 1,024 output tokens, so the first screen caps output at 53,248 tokens; the conditional screen at 26,624. Exact input tokens, endpoint billing rates and per-request usage are absent from the saved rows. A dollar quote cannot be established offline. Historical probes estimate about 3.7 neurons/request: roughly 192.4 neurons for 52 requests and 96.2 for 26, strictly planning estimates, not a verified price or cap. Before paid authorization, obtain a local dry cost estimate for the frozen payloads and configured endpoint, including input tokens, and record the dollar ceiling. If that cannot be established, stop before billing rather than invent a cost.

After a winning screen, run the accepted scene script three times end-to-end, including both smoke commands, the cue follow-up and custody-changing actions, then review every composed turn and committed state. Preregister its total request/cost cap separately because match, semantic and recovery calls are additional to narration. Do not treat 3 replicates as 3 calls. Following merge, wait for SHA-bound main CI staging deployment and rerun staging smoke under the production-promotion runbook; production promotion is outside this plan.

## Order and completion record

| Step | Status, 2026-11-27 |
| --- | --- |
| 1. Approve narrowed reference and CJD timing; leave custody projection conditional | Done. The cue was also revised (wording A). |
| 2. Failing regressions, cue bridge, CLI story subtraction, prompt capture, snapshots | Built, uncommitted. Prompt capture is partial; see the record. |
| 3. Deterministic checks and sweep; freeze live screen and priced ceiling | Checks pass, but provider-boundary checks found collisions the sweep missed. **Stopped by change 1's stop rule.** Screen and ceiling not frozen. |
| 4. Paid screen, then three full 1A replicates | Not started. Needs approval. |
| 5. Commit, PR, CI and staging verification | Not started. |

Still unknown:
- The original smoke's exact prompts and matcher output.
- How a live narrator behaves with the new inputs, including without the phone in the bag-turn prompt, and with a false `(meaning the …)` note.
- Combined arm E results, and player reaction to the new CJD timing and cue.
- Whether 1A.2 outline prose reaches a prompt.
- The cue rule's effect in other stories.
- The value and distraction cost of always showing held objects.
- A verified dollar cost for the screen.

No live narration improvement or complete fix is claimed.
