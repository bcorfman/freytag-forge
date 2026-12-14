# Screenplay form: build plan for the approved consolidation pieces (2026-12-15)

This plan follows [the 1C screenplay-form draft](1c-screenplay-form-draft.md).

**Status (2026-12-15):**
- T1 (SF1) is done, committed on branch `screenplay-form` (`5c3f25ee`).
- T2 (SF2) is running under Ringer.
- The builders for the other tasks are ready:
  - `scripts/ringer/mfix_builders/sf3.py`, `sf3b.py`, `sf3c.py`, `sf4.py` and `sf5.py`
  - their manifests, `scripts/ringer/mfix-sfN-manifest.json`, all lint clean
- SF3c and SF5 can run as soon as SF2 is applied.

**What the owner approved (2026-12-15):**
- decisions 1, 2, 3, 3b and 4
- the goal: fewer files and places to change on each story update, with no loss of quality
- later the same day:
  - 6 = **6B**: unify the 9 hide-and-show sentences into 3 term parts (`marking`, `cover`, `reveal`)
  - 7 = yes: a catalog `terms:` section, never compiled
  - 8 = `captive_numbers`
  - 9 = yes: the item's shown name becomes a term part
  - 10 = yes: `new clue` leaves the golden to `sync_derived`
- The owner's yes also approves the [6B phrasings](#6b-phrasings-approved-2026-12-15). There is no separate prose gate.
- Added goal: one edit per change inside a file, too.

**On hold:** decisions 5 to 13 of the draft. They change what the model sees and wait for the trial design.

Every task below is free and written test-first. Each task's check proves what it changes:
- T1 to T3b and T5 keep both the frozen requests and the compiled story package byte-identical.
- T3c is identical after the id is substituted back.
- T4 is identical except for the listed, approved sentence replacements.

## Order, and why it differs a little from the guess

The guessed order was: derived files first, then the derived lists, then the shared text, then the 1C scene section. I agree with that order, with two corrections that come from reading the code.

1. **Decision 4 (derived lists) belongs in the story CLI, not the compiler.** The CLI should keep the lists for the author at edit time. Compile-time derivation would be riskier, for three reasons:
   - The scene `items` list is read at runtime:
     - `knowledge.py:113` and `:200`
     - `item_facts.py:1061`
     - `narration_safety.py:390`
     - the old path in `cloudflare.py:1118`
   - The order of `items` matters on the old path.
   - The compiled order of `order.knowledge` decides the order of the `Known:` lines in every request. 1C's list (a, b1, b2, c_reach, c_route, d, ...) is not the match-file order (... d, e, f, g, c_reach, c_route ...). Deriving it from the match file would reorder the requests.

   If the CLI keeps both lists instead, the compiled package does not change at all. The saving is the same: the author never edits the list by hand. `story_cli new item` already appends to `items` today. Two paths are missing and are added in T2:
   - placing an existing item with `set`
   - `new claim`, which does not append to `order.knowledge`
2. **Decisions 1 and 2 share one mechanism, and decision 2 saves less than the draft said.** The source compiler already resolves `$id.part` variables, recursively, before compile (`story_source/variables.py`). A scene-scoped `lines:` block, referenced as `$lines.<id>`, compiles to exactly today's package. T3 builds that block; T4 moves 1C's shared phrases into it. Two counts come out of this:
   - Under the no-quality-loss rule, the blanket-to-wristband edit drops from 21 records to 19, not to 9. The 9 assumed the brief, outline and notes would be generated from a scene section. That would replace authored text, so it is not offered.
   - The real saving from decision 2 is the phrases that are word-for-word shared today:
     - Brandon's warning, used in 3 records
     - the van-unload body (V and B-r1)
     - the 06 stumble clause in both B `says`

**Added 2026-12-15 (owner): one edit per change inside a file, too.** Three tasks are added:
- T3b: role-named term blocks, such as the number carrier
- T3c: a one-time rename of content-named ids to role ids
- T5: `story_cli new clue`

Order and parallelism:

| Task | Runs after | Can run beside | Why |
|---|---|---|---|
| T1, T2 | none | each other | They own disjoint files (now running). |
| T3 (scene lines) | T2 | T5, T3c | It owns `variables.py`, `l1_scene.py`, `l1_root.py` and `cmd_drop`/`cmd_impact`/`cmd_rename`. |
| T5 (`new clue`) | T2 | T3, T3c | It owns only `cmd_new.py` (after T2's edit there) and `tests/story_source/test_cmd_new_clue.py`. Golden and order handling come from T1 and T2. It does not need T3. |
| T3c (role-id rename) | T1 | T3, T5 | Story CLI only. It needs T1's `sync_derived` steps to regenerate the snapshot and schema pin. |
| T3b (term blocks) | T3 | none | Same files as T3 (`variables.py`, `l1_root.py`). |
| T4 (1C adoption) | T3b, T3c | none | It uses lines, terms and the new id. It is the only task that rewrites 1C prose references. |

Each parallel run gets `-n 16/k`, where k is the number of concurrent runs.

## Before / after: hand edits for the realistic 1C edits

A hand edit is one story-CLI call, or one file a worker must touch by hand. Regenerated files come from one `sync_derived` run in every column.

The blanket-to-wristband row is recounted from the occurrence list in [the T3b count](#the-blanket-count-2026-12-15). The earlier 21 included three records that only mention the grey blankets as clothing. Those stay in a wristband swap, so the real figure today is 23 records: 18 in `1C.yaml`, 4 match claims and 1 catalog item. Tests are counted separately.

| Edit (1C) | Today | After T1 | After T2 | After T3+T4 | After T3b+T3c+T4 | After T5 |
|---|---|---|---|---|---|---|
| Reword Brandon's warning | 3 | 3 | 3 | **1** | 1 | 1 |
| Blanket to wristband: records | 23 | 23 | 23 | 22 (the van-unload line merges V and B-r1) | **1**: one edit to the carrier term block (7 parts), now that 6B is settled. | same |
| Blanket to wristband: tests to edit (player commands and one outline-detail pin) | 5 | 5 | 5 | 5 | 5 | 5 |
| Add a clue: new placed item, fact, storylet and claim | 8 | **7** (golden in sync) | **6** (order kept by `new claim`) | 6 | 6 | **2** (`new clue`, then a new test) |
| Place an existing catalog item in 1C | 2 | 2 | **1** | 1 | 1 | 1 |
| Change a timed beat's text | 1 | 1 | 1 | 1 | 1 | 1 |
| Add a nudge line | 1 | 1 | 1 | 1 | 1 | 1 |

The five tests are:
- `test_1c_clock.py`, `journey_prefix.py` and `test_1c_reading_pointer.py`: player commands that say "blanket".
- `test_delivery_echo.py`: pins the outline-detail text.
- `test_richer_1c.py`: pins the item name.

The two id pins (`test_richer_1c.py`, `test_late_scene_repro.py`) are edited once, by T3c.

Two kinds of files the form cannot reach:
- The derived files: the fingerprint, 9 snapshots, frozen requests and their hashes, the schema pin, the coverage ledger and shard durations. T1 adds the golden to the one command that regenerates them.
- The 7 proof payloads. T1 retires them as pinned records: they are never rebuilt, and a check fails if one changes.

---

## T1. Derived files: golden into `sync_derived`; proof payloads pinned as records (decisions 3, 3b)

**Goal.**
- `sync_derived` regenerates `tests/golden/continuity_universe.json`.
- `sync_derived` refuses any change to the 7 finished-proof payload files, which are now pinned as records.

**Files it owns:**
- `storygame/runtime/sync_derived.py`
- `scripts/story_golden.py`
- `tests/test_sync_derived.py`
- `tests/test_story_golden.py`
- `.plans/new-game-plan/step4-run/frozen-sha256.json`
- `docs/contributor-guide.md`, lines 31 and 32

**Why retire rather than rebuild the proof payloads.** All 7 ran live. `step4-run/live/` holds a `ledger-`, `lines-` and `report-` file for each of:
- `m6-cuemove`
- `m7-1c`, `m7-1cb`, `m7-1cc`, `m7-1cd`
- `m7-lighthouse`
- `m7-nudge`

The payloads are the record of what was paid for. Rebuilding them would detach them from those results.

`frozen-sha256.json` already pins one such record, `m5-requests.jsonl`. `write_frozen_hashes` rewrites only its 3 keys and keeps every other key.

**New tests** (all in `tests/test_sync_derived.py`; each should run under 5 s):
- `test_story_golden_step_writes_the_same_bytes_as_story_golden_write`
  - Assert `sync_derived._story_golden(tmp_path)` returns exactly one path, `tmp_path / "tests/golden/continuity_universe.json"`.
  - Assert its bytes equal `(json.dumps(story_golden.compute(Path("data/stories/continuity-initiative")), indent=2, sort_keys=True) + "\n").encode("utf-8")`.
  - Assert they also equal the committed `tests/golden/continuity_universe.json`.
- `test_sync_check_reports_a_stale_golden_and_writes_nothing`
  - Write a golden with `"storylet_count": 70` under `tmp_path`.
  - Assert `run(tmp_path, check=True, steps=(<the story_golden step>,)) == 1`.
  - Assert stdout starts with `"story_golden: STALE 1 file(s): "`.
  - Assert the file still holds 70.
- `test_proof_records_step_passes_when_every_record_matches_its_pinned_hash`
  - Monkeypatch `sync_derived.PROOF_RECORDS = (".plans/x/payloads.jsonl",)`.
  - Under `tmp_path`, write that file and a `.plans/new-game-plan/step4-run/frozen-sha256.json` holding its sha256.
  - Assert `run(..., check=True)` returns 0 and prints exactly `"proof_records: unchanged\n"`.
- `test_proof_records_step_fails_and_names_the_changed_record`
  - Same setup, but the file bytes differ from the pinned hash.
  - Assert `run(...)` returns 2.
  - Assert stdout equals `"proof_records: error: proof record changed: .plans/x/payloads.jsonl; proof records are never rebuilt\n"`.
  - Assert the file is unchanged.
- `test_proof_records_step_fails_when_a_record_is_not_pinned`
  - Leave the record key out of `frozen-sha256.json`.
  - Assert the return is 2 and stdout contains `"proof record is not pinned: .plans/x/payloads.jsonl"`.
- `test_every_proof_record_is_pinned_in_frozen_sha256`
  - Assert `sync_derived.PROOF_RECORDS` equals this tuple of the 7 literal paths, in this order:
    - `dry/m6-cuemove`
    - `dry/m7-1c`, `dry/m7-1cb`, `dry/m7-1cc`, `dry/m7-1cd`
    - `dry/m7-lighthouse`
    - `dry/m7-nudge`

    Each path is `.plans/new-game-plan/step4-run/` + the name above + `/payloads.jsonl`.
  - Assert each path is a key of the real `frozen-sha256.json`, and its value equals the file's sha256.

**Old tests it changes:**
- `test_sync_steps_run_in_the_documented_order`. The new tuple is:
  - `"story_fmt"`, `"story_names"`, `"entry_snapshots"`
  - `"frozen_requests"`, `"frozen_hashes"`, `"proof_records"`
  - `"schema_hash"`, `"story_golden"`
  - `"coverage_ledger"`, `"shard_durations"`
- `test_sync_never_touches_the_matcher_hash`. It gains a record key, `".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl": "record"`, and asserts the value is kept.

`scripts/impact_scan.py` finds only these two tests (`STEPS`, `write_frozen_hashes`), plus `tests/test_story_golden.py` through `compute`. `test_story_golden.py` keeps passing unchanged if `--write` uses the new shared helper `golden_bytes()`.

**Pinned and derived files it changes:**
- `frozen-sha256.json` gains 7 keys.
- Nothing else. The golden is already current: `story_golden.py --check` reports unchanged.

**Story CLI.** No change. No story source is touched.

**Free proof that nothing else changes.** The check requires all of the following:
- `sync_derived --check` exits 0 and prints `story_golden: unchanged` and `proof_records: unchanged`.
- `git status` shows no change under `data/`, `step4-run/dry/` or `tests/golden/`.

**Time budget:**
- new tests: about 10 s in all
- `sync_derived --check`: about 55 s (measured 53.7 s today)
- the whole check: at most 1100 s

**Mutation gate.** No exemption is foreseen. Every new branch has a test: matching, changed, unpinned, golden stale, golden fresh.

**Quality risk.** None to the story. The one silent risk would be a proof record regenerated by hand later. `proof_records` catches that in every `sync_derived --check`.

**Hand-edit saving:** 1 per structural edit (the golden). It also removes the ambiguity of the 7 stale-looking proof files.

## T2. The story CLI keeps `items` and `order.knowledge` for the author (decision 4)

**Goal.** The author never hand-edits a scene's `items` or `order.knowledge`:
- `set` that creates a placement for a catalog item appends that item to the scene's `items`.
- `new claim` appends the claim to `order.knowledge` when the scene has one.

**Files it owns:**
- `storygame/story_cmds/cmd_set.py`
- `storygame/story_cmds/cmd_new.py`
- `tests/story_source/test_cmd_new.py`
- `tests/story_source/test_cli_edit_addresses.py`

There are no new test files, so `shard_durations.json` is untouched and T1 can run at the same time.

**New tests:**
- `test_new_claim_appends_to_the_scene_knowledge_order_when_the_scene_has_one`
  - On a copied source tree, take a 3C variant with no claim. 3C has `order.knowledge` with 17 ids.
  - Run `new claim 3C <reveal> <variant> new_resolution_claim --says "A new public fact."`.
  - Assert `order["knowledge"][-1] == "new_resolution_claim"` and the length is 18.
  - Assert `fmt --check` is clean and `check_source_tree(root) == []`.
- `test_new_claim_leaves_a_scene_without_a_knowledge_order_alone`
  - The same command on a 3A variant. 3A has no `order` block.
  - Assert `"order" not in` the updated 3A document.
- `test_new_claim_keeps_the_compiled_claim_order`
  - Compile the copied tree before and after the 3C claim.
  - Assert the 3C claim ids are the old 17 in their old order, followed by `new_resolution_claim`. Appending to the list is behaviour-neutral by `_reorder` in `c_scene.py`.
- `test_setting_a_new_placement_adds_the_item_to_the_scene_items`
  - Pick an item the source already defines but 1C does not list. Find it by reading the catalog: an `items` key that is in neither 1C `items` nor 1C `placements`.
  - Run `set scene:1C.placements.<id> '{parent: loading_docks, text: on the dock}'`.
  - Assert `items[-1] == <id>`, that it appears exactly once, and that `check_source_tree(root) == []`.
- `test_setting_a_placement_for_a_listed_item_does_not_duplicate_it`
  - Run `set scene:1C.placements.coded_clue '{parent: player, text: in her pocket}'`.
  - Assert `items.count("coded_clue") == 1`.
- `test_setting_a_placement_for_a_group_does_not_touch_items`
  - Run `set scene:1C.placements.captives.text 'on the ramp'`.
  - Assert the 1C `items` list equals the original.

**Old tests to check.** `impact_scan` finds no test that names `_make_claim` or `_append_record`. The worker greps `tests/story_source` for `order` and `items` and updates only tests that pin the old "list unchanged" result.

**Story CLI rules:**
- `fmt` is unchanged.
- `drop scene:<S>.placements.<id>` does not remove the id from `items`. The item may still be named elsewhere, and the loader already accepts an unplaced listed item.
- Say this in the docs paragraph under "Story CLI" in `docs/contributor-guide/runtime-and-authoring-boundaries.md`. That file is T2's, too.

**Free proof.** The check requires:
- no change under `data/`
- `sync_derived --check` clean
- the compiled-package dump of the real story byte-identical to HEAD's. The check takes it with `git archive HEAD`, then `load_story_package(...).model_dump_json()` under each tree. This dump is path-independent; I checked a copy in `/tmp`, and it gave the same hash.

**Time budget.** Each test copies the source tree, about 1 to 3 s. The check must finish within 1100 s.

**Mutation gate.** Foreseen exemption: none. The "already listed" and "is a catalog item" branches each have a test.

**Quality risk.** None. The compiled order is unchanged, which `test_new_claim_keeps_the_compiled_claim_order` proves.

**Saving:**
- 1 hand edit per new claim in a scene with an order list. Those scenes are 1C, 2A, 2B, 2C and 3C.
- 1 hand edit per placement of an existing item.

## T3. Scene-scoped shared lines: `lines:` with `$lines.<id>` (the mechanism for decisions 1 and 2)

**Goal.** A scene file may hold a `lines:` map of id to text. Any string in that scene's `<S>.yaml` or `<S>.match.yaml` may use `$lines.<id>`. The compiler resolves it before compile, so the compiled package is byte-identical to writing the text inline.

**Files it owns:**
- `storygame/story_source/variables.py` (per-scene values in `resolve_source_files`)
- `storygame/story_source/l1_scene.py` (a `"lines": _rule("mapping")` entry plus a check: string values only, single-line, ids matching `^[a-z][a-z0-9_]*$`)
- `storygame/story_source/l1_root.py` (reserve the catalog id `lines`)
- `storygame/story_cmds/cmd_drop.py`, `cmd_impact.py` and `cmd_rename.py` (refuse a line id)
- `storygame/story_source/convert.py`, if its scene key order must list `lines`
- a new `tests/story_source/test_scene_lines.py`, plus its row in `tests/shard_durations.json`
- the story-source authoring doc under `docs/markdown-story-authoring/`, one paragraph

**Exact behaviour:**
- `$lines.<id>` resolves only inside the same scene's two files.
- Anywhere else, compile fails with `unknown story variable $lines.<id>`.
- An unknown id fails the same way.
- A line may use catalog variables (`$theorist`, `$designation_group`) and other lines of the same scene. A cycle fails.
- The `lines` block itself is not compiled into `SceneMetadata` or any other package field.

**New tests** (in `test_scene_lines.py`; each under 5 s):
- `test_scene_line_compiles_to_the_same_package_as_inline_text`
  - In a copied tree, add `lines: {warning_x: '$theorist says, "Wait."'}` to 1C.
  - Set `beat:transfer_nudge_1c.say[0].text` to `'A siren. $lines.warning_x'`.
  - Compile it, and compile a second copy with the text inline: `'A siren. $theorist says, "Wait."'`.
  - Assert the two `model_dump_json()` strings are equal.
- `test_scene_line_resolves_inside_text_with_exact_spacing`
  - Assert `story_text("beat:transfer_nudge_1c.say[0].text", package=...)` equals `'A siren. Brandon says, "Wait."'`, resolved exactly.
  - Assert `story_text(..., source=True)` still contains `$lines.warning_x`.
- `test_scene_line_resolves_in_the_match_file`
  - Put `$lines.term_x` in a 1C claim's `leak_terms`, where `term_x` is `blankets in order`.
  - Assert the compiled claim's leak terms contain `blankets in order`.
- `test_scene_line_is_unknown_in_another_scene`
  - Use `$lines.warning_x` in 2A.
  - Assert compile raises with the text `unknown story variable $lines.warning_x`.
- `test_unknown_scene_line_is_refused`
  - Use `$lines.missing` in 1C.
  - Assert the same error.
- `test_scene_line_cycle_is_refused`
  - Write `a: '$lines.b'` and `b: '$lines.a'`.
  - Assert compile raises `VariableError`.
- `test_guarded_term_inside_a_scene_line_is_still_refused`. This is the leak guard.
  - Pick a term the loader's guarded-narration check refuses when written inline in 1C's entry text. Assert that first.
  - Put the same term in a line and the line in the entry text.
  - Assert the loader refuses with the same message.
- `test_names_check_flags_a_literal_name_inside_a_scene_line`
  - Write a line that contains Michelle's first name as a literal.
  - Assert `names --check` returns non-zero and names `scene:1C.lines`.
- `test_set_creates_and_show_reads_a_scene_line`
  - Run `set scene:1C.lines.warning_x '...'`; it returns 0.
  - Assert `show scene:1C.lines.warning_x` prints the resolved text.
  - Assert `fmt --check` is clean and the `lines` key keeps its position.
- `test_drop_refuses_a_scene_line_that_is_in_use`
  - Assert `drop scene:1C.lines.warning_x` returns 2, prints the address that uses it, and changes no file.
- `test_impact_lists_every_record_that_uses_a_scene_line`
  - Assert the output names each address that contains `$lines.warning_x`.
- `test_rename_refuses_a_scene_line_id`
  - Assert the return is 2, with the message `scene lines cannot be renamed yet; set a new line and drop the old one`.
- `test_lines_is_a_reserved_catalog_id`
  - Assert a catalog `names: {lines: {name: x}}` gives an L1 diagnostic.

**Old tests to check.** `impact_scan` finds no test that names `resolve_source_files`, `_catalog_values` or `_resolve_string`. `tests/test_scene_field_registry.py` may pin the scene key set; the worker updates only that pin.

**Free proof.** The check requires:
- no change under `data/`
- `sync_derived --check` clean
- the real story's compiled-package dump byte-identical to HEAD's
- the full `tests/story_source/` folder passing, with `-n 8`

**Time budget.** New tests under 40 s in all. The check must finish within 1100 s.

**Mutation gate.** Foreseen exemption: an equivalent mutant on the default (`{}` vs `or {}`) when a scene has no `lines`. Exempt it only with that reason.

**Quality risks, and the test that catches each:**
- A line resolved with changed spacing or punctuation, which silently alters an approved text: caught by the first two tests.
- A guarded term hidden inside a line: caught by `test_guarded_term_inside_a_scene_line_is_still_refused`.
- A literal name hidden inside a line: caught by the names test.

## The blanket count (2026-12-15)

**(1) Does the resolver work in match files and in the catalog `names` list? Yes, in both.** Evidence:
- `resolve_source_files` walks every string of every source file. The only strings it skips are character `name` and `nickname`.
- `1C.match.yaml` already resolves `$friend_designation` in its leak terms and `$friend.nickname` in its action evidence.
- Free experiment, on a scratch copy:
  - I added the catalog `names` entry `test_role: {name: "number on $designation_group cloth"}`.
  - I added `$test_role` to a 1C leak-term list.
  - The compiled claim held `number on C-118 cloth`. Nested variables resolve.
- **But** a `names` entry is compiled into `world.names`, and the loader reads that at `loader.py:446-451`. So putting role terms in `names` changes the package. T3b therefore adds a separate catalog section, `terms:`, which is resolved like `names` but never compiled.

**(2) The count, by occurrence.** The grep counted lines: 23 lines in `1C.yaml` mention "blanket", which holds 32 occurrences. Each occurrence below is labelled with the line it sits on.

| Kind | `1C.yaml` occurrences (line) | `1C.match.yaml` | `catalog.yaml` | A wristband swap needs |
|---|---|---|---|---|
| **The number carrier as a plain noun** ("blanket number", "whose blanket reads", "one readable blanket", "the blankets run in order", "against the blankets") | 12: lines 53, 74, 156, 359, 363 ×2, 373, 399, 781, 783, 787, 791 | 8: evidence `blankets` (36) and `blanket numbers` (232); 6 leak terms `blankets in order` / `blankets in sequence` (43, 48, 74, 79, 184, 189) | 1: alias `blanket numbers` (518) | only the carrier word: **one block edit** with `$number_carrier.one` / `.many` |
| **The grey blanket as clothing** ("sedated captives in grey blankets", "grey blankets, hoods up") | 7: lines 72, 78, 118, 196, 209, 388, 414 | 0 | 0 | nothing. The captives still wear blankets; the number moves to the wrist. |
| **How the number sits, is hidden and is shown** (stenciled a hand high across the upper back; the raised hood folds down over it; her hood slides off and her blanket spreads flat under the floodlight; her own number under the fold) | 9 "blanket" occurrences: 53, 78 ×2, 190, 209 ×2, 388 ×2, 414. Plus the hood, fold and stencil words in the same sentences (lines 73, 78, 190, 209, 340, 388, 414). | 1: evidence `stencils` (234) | 2: item name `stenciled numbers` (514), alias `stencils` (517) | **real rewrites**: a wristband is hidden by a long sleeve and shown when the sleeve rides up. Records: brief, outline detail 73, outline prose 78, placement 190, the van-unload line (V and B-r1, one edit after T4), B-r2 text, B `pressure_role` 340, the catalog item record, and the H evidence claim. **9 records.** |
| **Content-named id** `blanket_stencils` | 4: lines 28, 188, 801, 804 | 0 | 1 (513) | the one-time rename to a role id, **T3c** |

The `picnic_blanket` in the catalog is 1B's and is not part of this.

**What a swap still needs after T3b, T3c and T4:**
- 1 carrier-block edit, which changes 21 occurrences.
- 9 rewrites of the sentences that hide and show the number.
- 5 tests: 3 hold player commands that say "blanket", 1 pins the outline detail, and 1 pins the item name.

**Getting the 9 rewrites down to the block (decision 6).** The 9 hide-and-show sentences use 12 distinct exact wordings:
- 2 for where the number sits: "stenciled a hand high across the upper back" and "stenciled across the upper back"
- 7 for what covers it: "every raised hood folds down over it", "the raised hood folds down over it", "sit under the folds of their hoods", "hidden under raised hoods", "under the fold", "stays under her hood" and "the hood goes back over it"
- 3 for the reveal: "her hood slides off, and her blanket spreads flat across her shoulders", "her hood slides off and her blanket spreads flat" and "her blanket lies flat"

Each exact wording can become its own part of the carrier block. The swap is then one block edit of about 14 parts, still byte-identical today. The cost is that prose such as "Each $number_carrier.one has a number $number_carrier.marking, and $number_carrier.cover_every." is harder to read in source, although `show` prints it resolved. A cleaner route is first to unify the wordings into 3 parts (marking, cover, reveal). That is a prose change: Claude writes it and the owner approves the text.

## T3b. Role-named term blocks: catalog `terms:` with `$<role>.<part>`

**Goal.** The catalog may hold `terms:`, a map of role id to a map of part to text, for example:

```yaml
terms:
  number_carrier:
    one: blanket
    many: blankets
```

Any source string in the catalog, a scene file or a match file may use `$number_carrier.one`, case forms included (`.cap`). It resolves exactly like a catalog `names` value. It is never compiled into the package, so a story that uses it compiles byte-identical to the inline text.

**Files it owns:**
- `storygame/story_source/variables.py`: `_catalog_values` loads `terms`, each part a form, with no `default`. A bare `$number_carrier` fails as unknown.
- `storygame/story_source/l1_root.py`:
  - `terms` is an id map.
  - Each value is a map of part name to single-line string.
  - Part names match `^[a-z][a-z0-9_]*$` and are none of `cap`, `title`, `lower`, `upper`, `a`, `noun`, `plural`, `full`, `first`, `last`.
  - A term id must not repeat a character, item or names id. Add `terms` to the `seen_variable_ids` sections.
  - `lines` stays reserved (T3).
- `storygame/story_cmds/cmd_drop.py` and `cmd_impact.py`: a term part in use cannot be dropped, and `impact` lists its users.
- `storygame/story_cmds/cmd_names.py`, only if `names --check` does not already scan `terms`.
- `tests/story_source/test_catalog_terms.py`, which is new, plus its row in `tests/shard_durations.json`.
- one paragraph in the authoring doc under `docs/markdown-story-authoring/`

The CLI edits terms through the existing commands:
- `set catalog:terms.number_carrier.one wristband` edits a part.
- `set catalog:terms.number_carrier '{one: blanket, many: blankets}'` creates the block.
- `show catalog:terms.number_carrier.one` reads a part.

If `set` cannot address `catalog:terms...` today, T3b adds that address kind to `cmd_set._locate`. The existing address `catalog:story.protected_entities` shows the pattern. `rename` refuses term ids with the message `catalog terms cannot be renamed yet; set a new term and drop the old one`.

**New tests** (in `test_catalog_terms.py`; each under 5 s; all on a copied source tree):
- `test_term_compiles_to_the_same_package_as_inline_text`
  - Add `terms: {number_carrier: {one: blanket, many: blankets}}`.
  - Set `claim:k_sl_1c_b_r1.says` to `Guards walk living, sedated captives down the dock ramp; one stumbling captive's $number_carrier.one reads $designation_group-06.`
  - Assert the compiled `model_dump_json()` equals the untouched tree's dump.
- `test_term_resolves_in_a_match_file_leak_term`
  - Replace leak term `blankets in order` in `k_sl_1c_b_r1` with `$number_carrier.many in order`.
  - Assert the package dump is unchanged.
- `test_term_resolves_in_a_catalog_alias`
  - Replace the `blanket_stencils` alias `blanket numbers` with `$number_carrier.one numbers`.
  - Assert the package dump is unchanged.
- `test_term_case_form_resolves`
  - Set `entry` text to contain `$number_carrier.one.cap`.
  - Assert `story_text("scene:1C.entry", package=...)` contains `Blanket`.
- `test_one_term_edit_changes_every_use`
  - With three uses (a `says`, a leak term and a catalog alias), run `set catalog:terms.number_carrier.one wristband`.
  - Assert all three compiled strings now read `wristband`, and no compiled string of those three records contains `blanket`.
- `test_bare_term_id_is_refused`
  - Assert `$number_carrier` alone fails compile with `unknown story variable $number_carrier`.
- `test_unknown_term_part_is_refused`
  - Assert `$number_carrier.few` fails with `unknown story variable $number_carrier.few`.
- `test_term_id_may_not_repeat_another_variable_id`
  - Assert `terms: {designation_group: {one: x}}` gives an L1 diagnostic naming `terms.designation_group`.
- `test_term_part_may_not_use_a_reserved_word`
  - Assert `terms: {number_carrier: {cap: x}}` gives an L1 diagnostic.
- `test_terms_are_not_compiled_into_the_package`
  - Assert the dump contains no key `terms`.
  - Assert `"number_carrier"` does not appear in the dump of a tree that uses it.
- `test_guarded_term_inside_a_term_part_is_still_refused`
  - Do the same as T3's leak-guard test, but through a term part.
- `test_names_check_flags_a_literal_name_inside_a_term_part`
- `test_drop_refuses_a_term_part_in_use` and `test_impact_lists_every_record_that_uses_a_term_part`
  - Drop returns 2, prints a using address, and changes no file.

**Old tests to check.** `impact_scan` finds no test that names `_catalog_values`. A registry pin of the catalog sections, if one exists, is updated only for `terms`.

**Free proof.** The check requires:
- no change under `data/`
- `sync_derived --check` clean
- the real story's compiled-package dump byte-identical to HEAD's
- `tests/story_source/` passing, with `-n 16/k`

**Time budget.** New tests under 40 s in all. The check must finish within 1100 s.

**Mutation gate.** Foreseen exemption: the reserved-word tuple itself. A mutant that removes one word is caught only for the words tested. Test `cap` and `noun` by name, and exempt the others with the reason "same branch; two members tested". No other exemption is expected.

**Quality risks:**
- A part that resolves inside a leak term weakens a guard only if it resolves wrongly. `test_term_resolves_in_a_match_file_leak_term` proves the term is unchanged.
- A part used for a character's name would bypass `names --check`. The names test catches it.

## T3c. One-time rename of the content-named id `blanket_stencils` to the role id `captive_numbers`

**Goal.** The thing that carries the captives' numbers gets a role id that survives a blanket-to-wristband swap. This is done once, through the story CLI.

**Files it owns:**
- `catalog.yaml` and `scenes/1C.yaml`, written only by `story_cli rename entity:blanket_stencils captive_numbers`
- `entry/1C.json` and `entry/fingerprint.json`, regenerated
- `tests/test_package_view_scope.py` (the schema pin), regenerated
- `tests/test_richer_1c.py` (lines 18 and 60) and `tests/test_late_scene_repro.py` (lines 145-147): the id literal only

Each regenerated file is written by `sync_derived`.

**Already proven free, on a scratch copy:**
- `story_cli rename entity:blanket_stencils captive_numbers` returns 0. It rewrites catalog line 513 and the 4 lines of `1C.yaml`. (`item:` is not a valid address; `entity:` is.)
- The compiled package dump, with `captive_numbers` substituted back to `blanket_stencils`, equals today's dump exactly.
- `captive_numbers` does not occur in today's dump.
- The id keeps its place in the one sorted list that holds it, 1C's `mentioned_item_ids`: it stays between `air_vents` and `coded_clue`.

**New test.** None. This is a migration. The id pins are updated in place.

**Free proof.** The check requires:
- dump(new tree) with `captive_numbers` replaced by `blanket_stencils` equals dump(HEAD)
- `captive_numbers` is absent from dump(HEAD)
- all frozen requests byte-identical (names are shown, ids are not)
- `entry/1C.json` equal to HEAD's after the same substitution
- every other snapshot byte-identical
- `sync_derived --check` clean after the regenerate
- `fmt --check` and `names --check` clean

**Time budget.** At most 600 s.

**Mutation gate.** Not applicable: no code changes.

**Quality risk.** None to text. Only an id changes, which the substitution proof checks.

## T5. `story_cli new clue`: one call for a new placed clue

**Goal.** One command creates everything a simple optional clue needs, in the shape of SL-1C-E ("Water at the Dock"):
- the catalog item
- its placement and scene `items` entry
- the fact
- the single-variant reveal, with its claim
- the match claim
- the `order.knowledge` entry, when the scene has an order list

The author's hand edits for a clue drop from 6 to 2: this command, then the new test. After T1, the golden is written by `sync_derived`, not by the command. See decision 10.

**Command.** One command line:

```
story_cli new clue <scene> <item_id> --name TEXT --parent PLACE --placement-text TEXT --fact FACT_ID --purpose TEXT --reveal REVEAL_ID --title TEXT --pressure-role TEXT --from-outline OUTLINE_ID --window E/T/L --intent TEXT --says TEXT --text TEXT --earn-when TEXT --evidence "w1,w2" (repeatable, one group each) --must-convey "a,b" (repeatable) [--available-while FACT=true|false (repeatable)] [--alias TEXT (repeatable)] [--noun TEXT]
```

It writes:
- catalog `items.<item_id>`: `name`, plus `noun` when given
- `scenes/<S>.yaml`:
  - `items` gains `<item_id>`
  - `placements.<item_id>` gets `{parent, text}`
  - `facts.<FACT_ID>` gets `{purpose, on_assert: []}`
  - one reveal record:
    - `id`; `storylet_id` = `SL-<S>-<REVEAL_ID suffix upper>`
    - `title`
    - `guidance`: `pressure_role`, `window`, `available_while`, `boundaries` copied from the scene's other reveals when they all agree
    - `from_outline`
    - `variants.r1`:
      - `realization_id`, `intent`, `commits: {FACT_ID: true}`, `helps_exit: []`, `from_outline`, `claim_id: k_<REVEAL_ID>_r1`, `says`
      - `entities: [player, <item_id>]`, `reach: [<item_id>]`, `relevance: {entity_ids: [<item_id>], priority: -1}`
      - `audience: public`, `voiceable: false`, `repeatable: false`
      - `when` = `available_while`
      - `text`, `earn_when`
  - `order.knowledge` gains the claim, via T2's rule
- `scenes/<S>.match.yaml` `claims.<claim_id>`:
  - `aliases`: the `--alias` values, or `[says]` when none are given
  - `action_evidence`: the `--evidence` groups
  - `must_convey`: the `--must-convey` groups

All prose comes from the flags. The command writes no text of its own. It is atomic: on any refusal no file changes, which is the pattern `new item` already uses. After writing it runs the same tree check as `set`.

**Files it owns:**
- `storygame/story_cmds/cmd_new.py`: a new `clue` subparser that reuses `_make_item`, `_make_fact` and `_make_claim`
- `tests/story_source/test_cmd_new_clue.py`, which is new, plus its `shard_durations.json` row

**New tests** (each under 5 s; on a copied source tree):
- `test_new_clue_writes_every_record_in_one_call`
  - Run `new clue 1C dock_ledger ... --fact dock_ledger_read --reveal sl_1c_j ...`.
  - It returns 0.
  - Catalog `items.dock_ledger.name` equals the flag.
  - 1C `items[-1] == "dock_ledger"`, and the placement equals `{parent, text}`.
  - `facts.dock_ledger_read.purpose` equals the flag.
  - The reveal `sl_1c_j` holds `storylet_id == "SL-1C-J"`.
  - Variant `r1` holds `commits == {"dock_ledger_read": True}`, `claim_id == "k_sl_1c_j_r1"`, and `says`, `text` and `earn_when` equal to the flags.
  - Match `claims.k_sl_1c_j_r1` holds the given evidence and must-convey groups, in order.
  - 1C `order.knowledge[-1] == "k_sl_1c_j_r1"`.
  - `fmt --check` is clean, and `check_source_tree(root) == []`.
- `test_new_clue_compiles_and_is_offered_on_its_condition`
  - Compile the tree.
  - Assert `k_sl_1c_j_r1` is a knowledge entry available in 1C, with `earn_when` equal to the flag.
  - Assert the package dump differs from the untouched tree's only by records whose ids contain `dock_ledger`, `sl_1c_j` or `SL-1C-J`, plus 1C's `item_ids`, `mentioned_item_ids` and `item_placements`. Check this by dropping those keys and comparing.
- `test_new_clue_refuses_an_existing_item_id_and_changes_nothing`
  - Use `water_pallets`. It returns 1, and every source file's bytes are unchanged.
- `test_new_clue_refuses_an_existing_fact_or_reveal_id_and_changes_nothing`
- `test_new_clue_refuses_a_bad_window`
  - `--window 4/2/1` returns 2 and leaves no change.
- `test_new_clue_without_aliases_uses_the_says_text_as_its_alias`

**Old tests to check.** `test_cmd_new.py`'s subcommand-list or help pins, if any. `impact_scan` on `cmd_new.py`.

**Free proof.** The check requires:
- no change under `data/` (the tests use copies)
- `sync_derived --check` clean
- real story package dump byte-identical to HEAD's

**Time budget.** New tests under 30 s. The check must finish within 1100 s.

**Mutation gate.** Possible exemption: the storylet-id upper-casing of an already upper-case suffix is an equivalent mutant. Exempt it with that reason only.

**Quality risk.** The command could invent text. The spec forbids default prose, and `test_new_clue_writes_every_record_in_one_call` asserts every prose field equals its flag.

## 6B phrasings (approved 2026-12-15)

The phrasings were written by Claude and approved by the owner's yes to 6B.

**The term block** (catalog `terms:`; every part is one line):

```yaml
terms:
  number_carrier:
    one: blanket
    many: blankets
    marking: stenciled a hand high across the upper back
    cover: under the fold of the raised hood
    reveal: her hood slides off, and her blanket spreads flat across her shoulders
    shown_name: stenciled numbers
    short_name: stencils
```

**Which of the 12 wordings each part keeps:**
- **`marking`** keeps "a hand high". Of the two wordings it is the more concrete, and it gives the size.
- **`cover`** is prepositional, so it fits every position: after a number, after "sits" and after "stays". It keeps "fold" and "raised hood".
  - It loses the motion verb of "every raised hood folds down over it".
  - Each of the 7 cover wordings was a different grammatical shape. One clause shape cannot fit them all without awkward joins.
  - Where a second cover would sit two sentences after the first, the text says "hidden the same way" instead. This avoids reading "under the fold of the raised hood" twice in three sentences.
- **`reveal`** keeps the fullest wording, "spreads flat across her shoulders". The short "her blanket lies flat" in B-r2 becomes this.

A part cannot use `$number_carrier.one` inside itself (the resolver refuses self-reference), so `reveal` writes "blanket" literally. A swap edits the whole block anyway.

**Shown to the player word for word:**
- V (`van_arrives_1c`, a verbatim beat)
- the B-r1 and B-r2 storylet texts, which the game appends after the reply

These are marked ⚑ below. Everything else is author-facing or narrator-facing:
- The placement text is shown to the narrator under THINGS, when the player stands on the dock ramp.
- The item name and aliases are shown in PLACES and THINGS, and are unchanged when resolved.

| # | Record | Today | After (source) | After (as read) |
|---|---|---|---|---|
| 1 | brief, "Hidden canon" | Her blanket is stenciled $friend_designation. | Her $number_carrier.one carries $friend_designation, $number_carrier.marking. | Her blanket carries C-118-07, stenciled a hand high across the upper back. |
| 2 | outline 1C.2 detail [2] | stenciled numbers hidden under raised hoods | numbers $number_carrier.marking, $number_carrier.cover | numbers stenciled a hand high across the upper back, under the fold of the raised hood |
| 3a | outline 1C.2 prose | Each blanket has a number stenciled a hand high across the upper back, and the raised hood folds down over it, so from behind the water pallets $player can read none of them. | Each $number_carrier.one has a number $number_carrier.marking, $number_carrier.cover, so from behind the water pallets $player can read none of them. | Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood, so from behind the water pallets Kristin can read none of them. |
| 3b | outline prose | Her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: $designation_group-06. | $number_carrier.reveal.cap under the floodlight: $designation_group-06. | unchanged |
| 3c | outline prose | A guard hauls her up and the hood goes back over it. | A guard hauls her up, and the number is hidden again. | same |
| 3d | outline prose | Her own number stays under her hood, and her face never shows. | Her own number stays hidden the same way, and her face never shows. | same |
| 4 | placement `captive_numbers` text | stenciled a hand high across the upper back of each captive's blanket, where the raised hood folds down over it | on each captive's $number_carrier.one, $number_carrier.marking, $number_carrier.cover | on each captive's blanket, stenciled a hand high across the upper back, under the fold of the raised hood |
| 5 ⚑ | V and B-r1 (`$lines.van_unload_1c`) | Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number under the fold. | Each $number_carrier.one has a number $number_carrier.marking, $number_carrier.cover. At the top of the ramp one captive stumbles; $number_carrier.reveal under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number hidden the same way. | Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood. At the top of the ramp one captive stumbles; her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: C-118-06. Right behind her walks a hooded woman, head down, her own number hidden the same way. |
| 6 ⚑ | B-r2 text | Their stenciled numbers sit under the folds of their hoods. Near the top one captive stumbles, and for a moment her blanket lies flat under the floodlight: $designation_group-06. | Each number sits $number_carrier.cover. Near the top one captive stumbles. For a moment $number_carrier.reveal under the floodlight: $designation_group-06. | Each number sits under the fold of the raised hood. Near the top one captive stumbles. For a moment her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: C-118-06. |
| 7 | B `pressure_role` | ...one stenciled number laid bare by a stumble... | ...one number laid bare by a stumble... (no part needed: carrier-free) | same |
| 8 | catalog `captive_numbers` | name `stenciled numbers`; aliases `stencils`, `blanket numbers`, `numbers` | name `$number_carrier.shown_name`; aliases `$number_carrier.short_name`, `$number_carrier.one numbers`, `numbers` | unchanged |
| 9 | H evidence (`k_sl_1c_h_r1.action_evidence[1]`) | ... `blanket numbers`, `numbers`, `stencils` | ... `$number_carrier.one numbers`, `numbers`, `$number_carrier.short_name` | unchanged |

**What a player reads that changes:**

- **⚑ V and B-r1.**
  - "a hand high" is added. That makes it more concrete.
  - "every raised hood folds down over it" becomes "under the fold of the raised hood". The motion verb and "every" are lost. "Each blanket" at the start of the sentence still says all of them are covered.
  - The reveal gains "across her shoulders". That makes it more concrete.
  - The hooded woman's "her own number under the fold" becomes "her own number hidden the same way". This loses the tactile "fold". It avoids repeating the cover phrase, and it keeps the point: her number is hidden by the same means. The text is about 8 words longer.
- **⚑ B-r2.**
  - "Their stenciled numbers sit under the folds of their hoods" becomes "Each number sits under the fold of the raised hood". The plural becomes singular so that the part fits.
  - The stumble is split into two sentences, to avoid "stumbles, and for a moment her hood slides off, and...".
  - The stumbling captive's hood now visibly slides off here too. That is new in B-r2, and it agrees with V.
- **Nothing that is a plant, a payoff or a clue is lost.** These survive in every version:
  - the 06 shows
  - the hooded woman's number stays hidden
  - the floodlight
  - "head down"

**What the swap to a wristband becomes:** 1 block edit of the 7 parts, and no other story-text record. The clothing phrase "grey blankets" stays, by design. The 5 tests listed earlier remain: player commands that say "blanket", and pins.

**Changes to frozen requests and pins (re-pin scope):**
- **Synced frozen requests** (`dry/payloads.jsonl`, `m6`, `m7`): **no change.**
  - Their only mention of the carrier is the item name "stenciled numbers", which resolves the same.
  - No S-case reaches V or B, and none stands on the dock ramp, where the placement text would show.
- **Proof records (m7-1c*):** unchanged. They are pinned history and are not rebuilt, so their copies of the old V text stay as the record of what was paid for.
- **`entry/1C.json`:** changes. It holds the placement text ("stenciled a hand high across the upper back of each captive's blanket"). `sync_derived` regenerates it.
- **Fingerprint:** changes. Regenerated.
- **Golden, ledger, schema pin and shard durations:** no change.
- **Tests:**
  - `tests/test_delivery_echo.py:59` pins the old outline detail and is updated to the new one.
  - No test pins the V, B or placement wording; tests read those by address.
- **The compiled package** differs from today's only in the sentences above: rows 1, 2, 3a, 3c, 3d, 4, 5, 6 and 7, as read. Rows 3b, 8 and 9 resolve unchanged.

## T4. 1C adopts shared lines, the carrier term (with the 6B phrasings) and the role id, through the story CLI only

**Goal.**
- 1C's word-for-word shared phrases live once, in `lines:`.
- Every carrier mention uses catalog `terms.number_carrier`. That covers the 21 plain-noun mentions and the 9 hide-and-show records, which are rewritten to the approved 6B phrasings.
- Every other 1C text resolves to exactly today's text.

**Files it owns:**
- `scenes/1C.yaml`, `scenes/1C.match.yaml` and `catalog.yaml`, written by the story CLI only
- `entry/1C.json` and `entry/fingerprint.json`, regenerated
- `tests/test_delivery_echo.py` (the outline-detail pin)
- `tests/test_richer_1c.py` (the new tests)

**Steps:**
1. Create the term block with `set catalog:terms.number_carrier '<the 7-part block above>'`.
2. Create the scene lines with `set scene:1C.lines.<id> '<text>'`:
   - `warning_1c`: Brandon's warning, byte for byte.
   - `van_unload_1c`: from "A transfer van backs up to the top of the dock ramp." to "$player checks her watch without thinking.", with row 5's "After (source)" sentences in place of today's.
   - `stumble_06_1c`: "one stumbling captive's $number_carrier.one reads $designation_group-06"
3. Set V to `An engine growls beyond the loading docks, and $theorist pulls $player down behind the water pallets. $lines.van_unload_1c $lines.warning_1c`.
4. Set B-r1 to `$lines.van_unload_1c $lines.warning_1c`.
5. Set B-r2 to its body with row 6's sentences, ending ` $lines.warning_1c`.
6. Set the B `says` with `$lines.stumble_06_1c`.
7. Set rows 1 to 4 and 7 to 9 exactly as in the table. Match lists are set as whole lists.
8. Replace every remaining plain-noun "blanket"/"blankets" with `$number_carrier.one` / `.many`. Leave the clothing phrase "grey blankets" literal.
9. Run `entry_snapshots write`.

**New tests** (in `tests/test_richer_1c.py`):
- `test_1c_shared_lines_resolve_to_the_texts_they_replaced`
  - V ends with the resolved `warning_1c`.
  - The B-r1 text equals `van_unload_1c + " " + warning_1c`.
  - The source of `1C.yaml` holds `$lines.warning_1c` exactly 3 times.
- `test_1c_hide_and_show_texts_read_as_approved`
  - The resolved V, B-r2, placement and brief texts each contain the exact "After (as read)" sentences of rows 1, 4, 5 and 6.
- `test_1c_has_no_literal_carrier_word_outside_the_clothing_phrase`
  - In the raw source, `1C.yaml` contains "blanket" only inside "grey blankets".
  - `1C.match.yaml` contains no "blanket" and no "stencil".
  - The catalog `captive_numbers` record contains neither word.
- `test_one_carrier_edit_rewrites_every_carrier_text`
  - On a copied tree, set the 7 parts to wristband values:
    - one: wristband; many: wristbands
    - marking: printed along the inside of the band
    - cover: under the cuff of the long sleeve
    - reveal: her sleeve rides up, and her wristband shows
    - shown_name: printed numbers; short_name: bands
  - Compile.
  - Assert that none of the resolved V, B-r1, B-r2, outline prose, outline details, placement, brief, item name, item aliases, H evidence or B leak terms contains "stencil", or "blanket" outside "grey blankets".
  - Assert that V contains "wristband".

**Free proof.** The check:
- builds the HEAD package dump
- applies the approved "as read" replacements (rows 1, 2, 3a, 3c, 3d, 4, 5, 6 and 7) as literal string swaps
- requires the result to equal the new dump

It also requires:
- the synced frozen requests byte-identical
- every snapshot except `1C.json` byte-identical
- `sync_derived --check` clean
- `fmt --check` and `names --check` clean

**Time budget.** The check must finish within 1100 s. New tests under 20 s.

**Fun lens.**
- Brandon's warning and the van scene can no longer drift apart.
- The reveal is stronger in B-r2.
- One verb of motion is lost in V. It is flagged above.

---

## What could silently lower quality, and what catches it

| Risk | Task | Caught by |
|---|---|---|
| An approved text changes by a space or a word when a line replaces it | T3, T4 | the compiled-package byte-identity check; `test_scene_line_resolves_inside_text_with_exact_spacing`; `test_1c_shared_lines_resolve_to_the_texts_they_replaced` |
| A guarded or leak term hides inside a line and passes the loader | T3 | `test_guarded_term_inside_a_scene_line_is_still_refused` |
| A literal character name hides inside a line | T3 | `test_names_check_flags_a_literal_name_inside_a_scene_line` |
| Leak-term lists in `1C.match.yaml` lose a term | T4 does not touch them (lists cannot use lines) | the package byte-identity check |
| A proof record is rebuilt and detached from its paid results | T1 | `proof_records` in `sync_derived --check` |
| The `Known:` line order changes | T2 | `test_new_claim_keeps_the_compiled_claim_order` and the byte-identity check |
| A term part resolves wrongly inside a leak term or alias | T3b, T4 | `test_term_resolves_in_a_match_file_leak_term`, `test_term_resolves_in_a_catalog_alias`, and T4's byte-identity check |
| The id rename changes anything but the id | T3c | the substitute-back dump equality, plus byte-identical frozen requests |
| `new clue` writes prose of its own | T5 | `test_new_clue_writes_every_record_in_one_call` (every prose field equals its flag) |

## Owner decisions still needed

**Before T1:**
1. Should the 7 finished-proof payload files be pinned as records and never rebuilt, rather than rebuilt by `sync_derived`? (Recommended: yes. They are the record of paid runs.)
2. Is it fine that `sync_derived` now rewrites the story golden file itself, so a count change shows up as a git diff to review rather than as a failing test? (Recommended: yes.)

**Before later tasks** (each a yes/no question):
3. T2: should the CLI keep `items` and `order.knowledge` up to date at edit time, rather than the compiler deriving them? Deriving them in the compiler would change runtime order. (Recommended: yes.)
4. T3: should shared lines be a scene-level `lines:` block written `$lines.<id>`, rather than going into the catalog's `names` list? (Recommended: yes. `names` compiles into `world.names` and is meant for nouns.)
5. T4: decision 2 saves 2 of 21 edits for the wristband change, not 12, because no authored text is generated. Go ahead anyway? (Recommended: yes. It is small, provably safe, and it is the base the trial needs.)

Decisions 1 to 5 were approved on 2026-12-15. **Decisions 6 to 10 were settled on 2026-12-15:** 6 = 6B (unify into 3 parts), 7 = yes, 8 = `captive_numbers`, 9 = yes, 10 = yes. The questions as they were asked:
6. Should each exact hide-and-show wording become its own part of the carrier block (about 14 parts), so a wristband swap is a single block edit? (Recommended: no for now. Unify the wording into 3 parts first, as a prose change Claude writes and the owner approves. Then make those the parts.)
7. Should role terms live in a new catalog `terms:` section that is never compiled, rather than in `names`, which is compiled into `world.names`? (Recommended: yes.)
8. Is `captive_numbers` the right role id for `blanket_stencils`? (It keeps the id's position in the one sorted list that holds it.)
9. Should the item's shown name, "stenciled numbers", become a term part too? It shows in requests ("Things: stenciled numbers"), so a swap must change it. (Recommended: yes, as part of decision 6.)
10. Should `story_cli new clue` leave the golden file to `sync_derived` rather than write it itself? The CLI would then write only story source. (Recommended: yes. The golden is a derived file.)

---

## T1 Ringer spec, ready to paste into a builder (`scripts/ringer/mfix_builders/sf1.py`)

```python
from common import *
FILES = ["storygame/runtime/sync_derived.py", "scripts/story_golden.py"]
SPEC = r'''TASK SF1 (owner-approved 2026-12-15, screenplay-form consolidation, decisions 3 and 3b): make `.venv/bin/python -m storygame.runtime.sync_derived` (1) regenerate the story golden file tests/golden/continuity_universe.json and (2) refuse any change to the seven finished-proof payload files, which become pinned records. No story file, frozen request, entry snapshot or golden VALUE may change in this task.
CHANGES:
1. scripts/story_golden.py: add `golden_bytes(story_root: Path) -> bytes` returning `(json.dumps(compute(story_root), indent=2, sort_keys=True) + "\n").encode("utf-8")`; make `--write` use it. `--check` behaviour and messages stay exactly as they are.
2. storygame/runtime/sync_derived.py:
   - add a module constant PROOF_RECORDS, a tuple of these seven paths in this order:
     .plans/new-game-plan/step4-run/dry/m6-cuemove/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1c/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cb/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cc/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-lighthouse/payloads.jsonl
     .plans/new-game-plan/step4-run/dry/m7-nudge/payloads.jsonl
   - add a build function `_story_golden(root)` returning `{root / "tests/golden/continuity_universe.json": story_golden.golden_bytes(STORY_ROOT)}`.
   - add a build function `_proof_records(root)` that reads `root / ".plans/new-game-plan/step4-run/frozen-sha256.json"`. For each path in PROOF_RECORDS:
     - if the key is missing, raise RuntimeError(f"proof record is not pinned: {path}")
     - if the sha256 of `root / path` differs from the pinned value, raise RuntimeError(f"proof record changed: {path}; proof records are never rebuilt")
     - otherwise include `{root / path: <its current bytes>}` in the result, so the step reports "unchanged". It never writes a record.
   - STEPS becomes, in this order: story_fmt, story_names, entry_snapshots, frozen_requests, frozen_hashes, proof_records, schema_hash, story_golden, coverage_ledger, shard_durations.
3. .plans/new-game-plan/step4-run/frozen-sha256.json: add the seven PROOF_RECORDS paths as keys, each set to the sha256 of the committed file. Keep every existing key and value. Keep the file's existing format (2-space indent, sorted keys, newline at the end). Do not change any other file under .plans.
4. docs/contributor-guide.md, lines 31-32 only. Say that sync_derived also refreshes the story golden, so a count change shows as a git diff to review. Say that it checks the seven proof payloads, which are pinned records and are never rebuilt.
OLD TESTS TO UPDATE (only these):
- tests/test_sync_derived.py::test_sync_steps_run_in_the_documented_order: the new ten-name tuple above.
- tests/test_sync_derived.py::test_sync_never_touches_the_matcher_hash: add the key ".plans/new-game-plan/step4-run/dry/m7-1cd/payloads.jsonl" with value "record" to `original`, and assert it is unchanged after write_frozen_hashes.
tests/test_story_golden.py must pass unchanged.
EXACT NEW TESTS (names exact). Put them in tests/test_sync_derived.py. Write them FIRST and see each fail on its assertion; say in your final message what the first failure was. Each must run under 10 s.
- test_story_golden_step_writes_the_same_bytes_as_story_golden_write: `sync_derived._story_golden(tmp_path)` returns exactly one path, `tmp_path / "tests/golden/continuity_universe.json"`. Its bytes equal `(json.dumps(story_golden.compute(Path("data/stories/continuity-initiative")), indent=2, sort_keys=True) + "\n").encode("utf-8")`, and also equal `Path("tests/golden/continuity_universe.json").read_bytes()`.
- test_sync_check_reports_a_stale_golden_and_writes_nothing: write a golden under tmp_path whose JSON has "storylet_count": 70. `sync_derived.run(tmp_path, check=True, steps=(the story_golden Step from STEPS,))` returns 1. stdout starts with "story_golden: STALE 1 file(s): ". The file still holds 70.
- test_proof_records_step_passes_when_every_record_matches_its_pinned_hash: monkeypatch `sync_derived.PROOF_RECORDS = (".plans/x/payloads.jsonl",)`. Write that file under tmp_path, and write tmp_path/.plans/new-game-plan/step4-run/frozen-sha256.json mapping the path to its sha256. run(tmp_path, check=True, steps=(the proof_records Step,)) returns 0, and stdout equals "proof_records: unchanged\n".
- test_proof_records_step_fails_and_names_the_changed_record: same setup, but the pinned hash is of different bytes. run returns 2. stdout equals "proof_records: error: proof record changed: .plans/x/payloads.jsonl; proof records are never rebuilt\n". The file bytes are unchanged.
- test_proof_records_step_fails_when_a_record_is_not_pinned: frozen-sha256.json without that key. run returns 2, and stdout contains "proof record is not pinned: .plans/x/payloads.jsonl".
- test_every_proof_record_is_pinned_in_frozen_sha256: `sync_derived.PROOF_RECORDS` equals the literal seven-path tuple above. Each path is a key of the real .plans/new-game-plan/step4-run/frozen-sha256.json, and its value equals the sha256 of the real file.
Edit only: storygame/runtime/sync_derived.py, scripts/story_golden.py, tests/test_sync_derived.py, .plans/new-game-plan/step4-run/frozen-sha256.json, docs/contributor-guide.md. Add no new test file. Do not run sync_derived without --check.
''' + "\n" + pack(["storygame/runtime/sync_derived.py"], ["STEPS", "run", "write_frozen_hashes", "_frozen_hashes", "_schema_hash"]) + "\n" + pack(["scripts/story_golden.py"], ["compute", "main"]) + "\n" + impact(FILES, ["STEPS", "write_frozen_hashes", "compute", "run"])
names = ["test_story_golden_step_writes_the_same_bytes_as_story_golden_write", "test_sync_check_reports_a_stale_golden_and_writes_nothing", "test_proof_records_step_passes_when_every_record_matches_its_pinned_hash", "test_proof_records_step_fails_and_names_the_changed_record", "test_proof_records_step_fails_when_a_record_is_not_pinned", "test_every_proof_record_is_pinned_in_frozen_sha256"]
CHECK = r'''grep -q '"story_golden"' tests/test_sync_derived.py || { echo "the step-order test must name story_golden"; exit 1; }
grep -q '"proof_records"' tests/test_sync_derived.py || { echo "the step-order test must name proof_records"; exit 1; }
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
grep -q "^story_golden: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "story_golden step missing or stale"; exit 1; }
grep -q "^proof_records: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "proof_records step missing or failing"; exit 1; }
bad=$(git status --porcelain -- data tests/golden .plans/new-game-plan/step4-run/dry || true)
[ -z "$bad" ] || { echo "no story, golden, frozen request or proof record file may change: $bad"; exit 1; }
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_sync_derived.py tests/test_story_golden.py tests/test_step4_replay.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^storygame/runtime/sync_derived\\.py$|^scripts/story_golden\\.py$|^tests/test_sync_derived\\.py$|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^docs/contributor-guide\\.md$"
write("sf1", manifest("sf1", SPEC, CHECK, allowed, "sync_derived regenerates the story golden and refuses any change to the seven pinned proof-record payloads; sync_derived --check is clean; no story, frozen request or golden value changed.", names, 3000, 8))
```

Notes on the spec:
- The check runs one gate per line, with no `&&` chains under `set -e`.
- It never pipes pytest into `tail`.
- It uses the template's `date`-based budget rather than `SECONDS`.
- The full suite stays out of the check. The template's quick tier runs only `scripts/quick_suite.py` plus the named files.
- `-n 8` assumes T2 runs beside it. Use 16 if T1 runs alone.
