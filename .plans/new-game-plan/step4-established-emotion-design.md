# Step 4: an established emotion stops reaching the narrator (design, 2026-12-13)

Owner rule (agreed earlier, never built): an emotional fact that is already established must not keep reaching the
narrator. It comes back only when the player's command touches the thing that recalls it.

## 1. Evidence

- Scene 1A entry claim `k_scene_1a_entry` ("Josephine is missing.", entities player/friend/friend_phone, relevance
  `[]`, priority 0) is a `scene_entry` claim, committed for the whole scene by `KnowledgeProjector._committed_for`
  (`storygame/runtime/knowledge.py`), which sends every in-scene claim on every turn.
- `_build_draft_payload` (`storygame/runtime/draft_request.py`, line ~536) turns it into `payload["known"]`.
  The legacy narrator does the same at `cloudflare.py` ~1747 (`_section_user_prompt`).
- Frozen requests: the fact is in 12/12 `S-1A-*` rows and 96/96 M3/M4/M8 rows (`dry/payloads.jsonl`). It is also in
  9 M6 rows (`M6-near-miss-ci-1A`, `M6-remembered-ci-1A`, `M6-role-ci-1A`) and 3 M7 rows (`M7-which-one-ci-1A`).
  The brief missed those 12 rows.
- On turn 1 the request already carries the whole opening as `Just shown:`, including "Was she hurt? Taken?
  Gone? Not knowing was the worst of it." So `Known: Josephine is missing.` repeats what the narrator just read.
- M5 sheet: 27/30 drafts mention Josephine and about 10 use worry words on unrelated commands.
- Prereg (2026-12-06): the goal-drop and "Already shown" lines did nothing. The trimmed opening did nothing. The
  photograph memory line was the only change that altered replies. All four together cut worry words by about 40%.
  None of those tests removed the `known` line, so this is a new lever. It is not proven yet (see 6).

## 2. Mechanism: hide the claim from the narrator only; keep it committed

**Do not remove the claim from `committed_knowledge`.** That tuple is more than the `known` list:

- It is the grounding basis (`validation.py:269`; legacy replies ground on `k_scene_1a_entry`, see
  `test_cloudflare_transport.py:1473`).
- It feeds narration safety (`narration_safety.py:119-120`).
- It gives the reviewer its fact handles (`draft_judge.py:370`, `draft_turn._repair_problems`).
- It feeds the loader entry-text audit (`loader.py:797`) and `test_knowledge_projection.py:282`.

Precedent: `TurnKnowledgeContext.scene_hidden_ids` "stays committed for grounding and speech, but can be hidden from
the scene text", and `cloudflare.py:1748` already skips those ids. The new field works the same way.

**Story fields (on claims; entry claims only for now):**

- `shown_once: bool` (default false, left out of dumps when false). The claim reaches the narrator only on the
  scene's opening request. After that it rests.
- `recalled_by: [entity ids]` (default empty, left out when empty). A command that names one of these entities
  brings the resting claim back for that one turn. `recalled_by` without `shown_once` is refused.
- `shown_once` on a non-`scene_entry` claim is refused. For a reveal claim, "shown" would mean `knowledge_narrated`.
  That is a later extension, not built now.

**Runtime (story-agnostic, no story names):**

- `TurnKnowledgeContext.rested_ids: tuple[str, ...] = ()` lists committed claims with `shown_once` whose scene opening
  has been delivered and that this turn's input does not recall. `payload_size()` leaves it out, so the budget pins
  do not move.
- `KnowledgeProjector._rested_ids(state, committed, player_input)` decides it. A claim is rested when it has
  `shown_once`, `state.turn_index > state.scene_entered_at_turn`, and
  `not KnowledgeProjector.recalls(item, referenced)`, where `referenced = _input_referenced_entity_ids(...)` of
  `player_input`.
- `KnowledgeProjector.recalls(item, entity_ids) -> bool` is `bool(set(item.recalled_by) & set(entity_ids))`. It is
  the single recall helper.
- Draft path. `_prepare_piece` projects with `""`, so nothing is recalled there. `_build_draft_payload` already has
  `named = world.named_in(command, ...)` (worldkeeper). It builds `known` from committed claims, skipping each id in
  `rested_ids` unless `recalls(by_id[id], named)` is true.
- Legacy path. `cloudflare.py` projects with `player_input` (line 552), so `rested_ids` already allows for recall.
  The `committed_knowledge` loop skips rested ids exactly as it skips `scene_hidden_ids`.
- The reviewer (`draft_judge`), grounding, safety, `established_entity_ids`, `referenced_entity_ids`, the reveal
  candidates and the offered opportunities all read the unchanged committed set. They behave exactly as today.

**Why not worldkeeper.** The rule reads two things: the session turn counters (`turn_index`, `scene_entered_at_turn`,
already in snapshots) and package claim fields. It reads or changes nothing in the World tree. The only world-state
part, resolving names in the command, is already `World.named_in`. So there is no new World method, and the logic
lives beside `_committed_for` in `knowledge.py`.

**Why a turn counter and not a new fact.** Entry claims are voiced by the scene's entry text, which renders before any
player turn (scripted or provider opening). The opening request and the loader audit project at
`turn_index == scene_entered_at_turn`, so they still see the claim. Every player turn increments `turn_index` before
projecting (`engine.py:554`, `draft_turn.py:159`). It is deterministic, persists through snapshots, and needs no new
fact. A rejected turn restores the snapshot, so the counter cannot drift.

## 3. Window and recall, exactly

- **Last request that carries it:** the scene opening only (`turn_index == scene_entered_at_turn`). 1A's opening is
  scripted, so no model request carries it at all. The player reads it in both opening paragraphs.
- **About "first kitchen survey":** the opening's second paragraph ("The kitchen is wrong at a glance... Claire is too
  frantic to read any of it yet") is Claire's first survey (outline 1A.1, "takes in the room at a glance on
  arrival"). Every turn-1 request also carries that paragraph as `Just shown`.
- **A rule that kept the fact through player turn 1 would change nothing measurable.** Each frozen case starts from a
  fresh entry snapshot (`step4_proofs._prepare_group`; snapshot `turn_index = scene_entered_at_turn = 0`), so its
  request is at turn offset 1. Under that rule no M3/M4/M8 case and no M5 draft would change. The fact therefore rests
  from player turn 1 on.
- **Owner check:** reading "first survey" as the opening's second paragraph is my call, not yet the owner's. If it
  means the player's first turn, the fact stays on turn 1, no frozen case changes, and the M5 symptom is untouched.
- **Recall:** `recalled_by: [lake_photograph]` only. That recalls M4-03 ("Study the lake photograph closely.") and
  M4-10 ("Straighten the lake photograph."). No M6/M7 command names it.
- **Not recall:**
  - The phone. M4-05, -06, -11 and -12 name `friend_phone`, which is in the claim's `entities`. That is why recall uses
    `recalled_by` and not the claim's entities. Josephine's text is new information, and it arrives through the
    authored delivery text of its own reveal, which carries its own urgency.
  - M4-14 ("Shout Josephine's name..."). Naming a person never recalls, the same as `_player_refers_to`.
- **"New information comes to light"** therefore needs no runtime trigger. Each reveal's authored text is the new
  information. Adding a trigger would be a constraint, not a subtraction.
- **Not broken:**
  - Earned reveals and discovery: the candidates, `reveal_universe` and `offered_opportunities` are untouched.
  - M6 pressure and cue lines: `outline.pressure` and the cue rows do not read `known`.
  - The grounding validator and narration safety: committed is unchanged.
  - The reviewer: its fact list keeps "Josephine is missing.", so it still catches a draft that has Josephine present.
    `m5-requests.jsonl` (review requests) does not change.

## 4. Other established-emotion claims (scenes 1A-3C)

| Claim | Says | Verdict |
|---|---|---|
| `k_scene_1a_entry` | Josephine is missing. | **Change** (this design). |
| `k_scene_2c_entry` | Claire fears a possible purge. She must choose her next move. | The only other emotion. The 2C entry voices the threat ("means to kill everyone below us") but not her fear. There is no repetition evidence. **Left**; candidate after a 2C repetition read. |
| `k_scene_1b_entry` | The park is an immediate place of pursuit and uncertainty. | Mood framing, not an established emotion. **Left.** |
| `k_scene_1c_entry`, `k_scene_3a_entry`, `k_scene_3c_entry` | Urgency and stakes framing. | Situation, not emotion. **Left.** |
| `k_scene_2a_entry`, `k_scene_2b_entry`, `k_scene_3b_entry` | Plot facts and goals. | Needed facts. **Left.** |
| `k_1b_stranger_evasion` | A character line (audience characters). | Not narrator framing. **Left.** |

Setting lines (1A "The rest of the house is quiet. $friend is not in it.") never reach the draft request (0 hits in
the frozen payloads). The outline goal "Find evidence of Josephine's disappearance" stays on every turn. Dropping it
was measured with no effect (prereg). Both are **left**.

## 5. Ringer tasks (in order)

Standing rules apply to every spec: ruff on the changed `.py` files before finishing, no repo indexing, assertion
lists, one gate per line under `set -e`, no pipe to tail, a pytest budget enforced with `date +%s`, and the test check
run on an untouched tree first. Every new test runs under 10 s. All tests go in existing files, so no
`tests/shard_durations.json` rows are needed. A worker that adds a file must add its row.

**T1 `rest-field`: claim fields through the source pipeline.** Owns:
- `storygame/story_package/models.py`: `KnowledgeDefinition.shown_once` and `recalled_by`, plus a model validator for
  both refusals.
- `storygame/story_source/l1_scene.py`: entry-claim rules only.
- `storygame/story_source/c_knowledge.py`: `_definition`.
- `storygame/story_source/convert_scene.py`: `_claim_record`.
- `storygame/story_source/l2_facts.py`: entity refs for `recalled_by`.
- The pinned schema-hash test may be updated.

Tests:
- `tests/story_source/test_l1_scene.py::test_entry_claim_accepts_shown_once_and_recalled_by`
- `tests/story_source/test_l1_scene.py::test_reveal_claim_rejects_shown_once`
- `tests/story_source/test_compiler_core.py::test_entry_claim_shown_once_compiles_to_knowledge`
- `tests/story_source/test_l2_facts.py::test_recalled_by_unknown_entity_is_reported`
- `tests/story_source/test_convert_scene.py::test_claim_record_round_trips_shown_once`
- `tests/test_knowledge_projection.py::test_recalled_by_without_shown_once_is_refused`

Check: `pytest -n 0` on those six ids (budget 30 s), then
`.venv/bin/python -m storygame.runtime.sync_derived --check` (derived files unchanged; no story uses the field yet).

**T2 `rest-known`: projection and draft request.** Owns `storygame/runtime/knowledge.py` (`rested_ids`,
`_rested_ids`, `recalls`, the `payload_size` exclusion) and `storygame/runtime/draft_request.py` (the `known`
filter). Tests use `package.model_copy` to set the fields on a claim in the test; runtime code names no story thing.
- `tests/test_knowledge_projection.py::test_shown_once_claim_stays_committed_but_rests_after_the_opening`
- `tests/test_knowledge_projection.py::test_shown_once_claim_is_not_rested_on_the_opening_projection`
- `tests/test_knowledge_projection.py::test_shown_once_claim_is_not_rested_when_input_names_a_recall_entity`
- `tests/test_knowledge_projection.py::test_claim_without_shown_once_is_never_rested`
- `tests/test_draft_request.py::test_rested_claim_is_left_out_of_known`
- `tests/test_draft_request.py::test_rested_claim_returns_to_known_when_the_command_names_a_recall_entity`
- `tests/test_step4_review.py::test_review_facts_keep_a_rested_claim`

Check:
- The seven ids.
- The whole of `tests/test_knowledge_projection.py`, `tests/test_draft_request.py` and
  `tests/test_voiceable_knowledge.py` (budget 60 s).
- The gate S/M3/M4/M8 dry-run into the worktree's `out/` and `cmp` against `dry/payloads.jsonl`. It must be
  byte-identical, since no story uses the field yet.
- `tests/test_place_scoped_feed.py`, so a leak of `rested_ids` into the legacy prompt is caught by the task that owns
  `knowledge.py`. Set `check_timeout_s: 300`.

**T3 `rest-legacy`: legacy narrator path.** Owns `storygame/runtime/cloudflare.py` (the loop at ~1747 skips
`rested_ids`, like `scene_hidden_ids`).
- `tests/test_voiceable_knowledge.py::test_real_turn_prompt_omits_rested_claim_after_the_opening`
- `tests/test_voiceable_knowledge.py::test_real_turn_prompt_keeps_rested_claim_when_input_names_recall_entity`

Check: the two ids, plus `tests/test_place_scoped_feed.py` (goldens unchanged), budget 30 s.

**Story edit (Claude, by hand, after T1 to T3):**

```
.venv/bin/python -m storygame.story_cli --story continuity-initiative set "claim:k_scene_1a_entry.shown_once" true
.venv/bin/python -m storygame.story_cli --story continuity-initiative set "claim:k_scene_1a_entry.recalled_by" '[lake_photograph]'
.venv/bin/python -m storygame.runtime.entry_snapshots write
.venv/bin/python -m storygame.runtime.sync_derived
```

Then run `story_cli fmt --check` and `names --check`.

**T4 `rest-pins`: update pins moved by the story edit only.** Allowed:
- `tests/fixtures/place_feed/baseline_prompts.json` (it holds the fact twice; it changes only if those prompts are
  past turn 0).
- `tests/test_package_audit.py` expectations.
- Fingerprint and schema-hash pins.

No runtime edits. Check: `tests/test_place_scoped_feed.py`, `tests/test_package_audit.py`,
`tests/test_sync_derived.py`, `tests/test_knowledge_projection.py`, budget 90 s. Claude runs the full suite once at
the very end, not in any spec.

## 6. Proof

**Free first: by-case diff (Claude).** Re-run the three dry-runs into scratch:
- `step4_proofs dry-run --cases cases.json`
- The M6 dry-run from `cases-m6.json`
- The M7 dry-run from `cases-m7.json`

Each uses the same command that froze it (prereg table). Then diff row by row against the frozen files. The
prediction, all and only:

| Set | Rows that change (the `known` key and the `- Known: Josephine is missing.` line drop) |
|---|---|
| gate S | `S-1A-first-1..3`, `S-1A-second-1..3`: 12 rows |
| M3 | all 10 cases: 30 rows |
| M4 | all except M4-03 and M4-10 (unchanged, recalled): 14 cases, 42 rows |
| M8 | all 6 cases: 18 rows |
| M6 | `M6-near-miss-ci-1A`, `M6-remembered-ci-1A`, `M6-role-ci-1A`: 9 rows |
| M7 | `M7-which-one-ci-1A`: 3 rows |

- Every other row stays byte-identical: other scenes, the lighthouse rows, C, `m6-cuemove`, the `m7-*` subsets and
  the M5 review requests.
- In a changed row, any difference other than that one line fails the diff. In particular the opportunities and
  handles must be the same.
- Then re-freeze, update `frozen-sha256.json` and record the result in the prereg.

**Paid: paired A/B on the M5 commands (owner approval file first).**
- Script `scripts/step4_rest_test.py`, built on `step4_repeat_test.py`. Reviews are answered locally; drafts only.
- For each of the 30 M5 items (`m5-key.json`: case, sample) except the 2 M4-03 recall items, there are two arms:
  - Arm A sends the pre-change frozen row for that case, read from git:
    `git show <pre-change commit>:.plans/new-game-plan/step4-run/dry/payloads.jsonl`. This is needed because the
    re-freeze overwrites the file. Record that commit and both sha256 values here.
  - Arm B sends the re-frozen row for the same case.
- Both arms send the frozen `system` and `user` text directly. They add no framing lines (do not copy
  `step4_repeat_test.py`'s FRAMING) and do not call `run_draft_line`.
- The free diff proves that the arms differ only by the `Known` line. Same state, same turn offset.
- Requests: one smoke pair first, then the rest. 28 × 2 = **56 requests, about $0.073** at $0.0013, with a hard cap of
  60 requests. That leaves about 840 requests and $1.13.

**Pre-registered pass rule** (28 non-recall items per arm). Counts use the prereg word list: disappearance, worry,
dread, anxiety, racing, unease, fear, desperate, frantic, panic, missing.

1. Arm B drafts with any worry word ≤ half of arm A's, and at least 3 fewer.
2. Arm B drafts that voice Josephine's disappearance ("missing", "disappearance", "what happened to her", "gone") ≤
   half of arm A's.
3. No arm B draft has Josephine present or safe. No arm B draft reads calm or cheerful against the scene (a flattening
   check). Claude reads all 56 drafts word for word and shows them in the viewer.
4. M4 earning items ask for the same opportunity handles in both arms, or better.

**If it fails:** removing `known` does not cut worry at turn 1 while the opening is the `Just shown` text. Both arms
still carry "Was she hurt? Taken? Gone?", so a fail does not show that the `known` line is harmless at later turns.
Testing the line alone would need a turn-2 run after a fixed, replayed turn 1. That is a possible follow-up, not part of
this proof. The change is still the owner's correctness rule and is subtractive, so the recommendation is to keep it.
The next measured lever is the photograph memory line (the only change that altered replies). Do not stack a prompt
constraint. The owner decides whether to adopt.

## 7. Fun

- The worry lands at full strength once: the opening's 4 a.m. text, "Was she hurt? Taken? Gone?", and the frantic
  first look at the kitchen.
- It returns where it means most, at the lake photograph, the one object of their friendship.
- Josephine's own text and the voice recording bring it back through their authored words.
- Between those moments, the narrator is free to let Claire work. She is a practical former Army intelligence lead,
  and the scene's arc is "too frantic to read it yet" turning into "reads the back door properly".
- Removing the constant reminder serves that arc. Pressure does not flatten: the goal, the pressure line, the patrol
  beats (turns 6 to 13) and the reveals are untouched.
- Proof rule 3 guards against a flat or cheerful Claire.
