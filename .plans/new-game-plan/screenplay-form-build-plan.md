# Screenplay form: build plan for the approved consolidation pieces (2026-12-15)

Design only. Nothing here is built. This plan follows [the 1C screenplay-form draft](1c-screenplay-form-draft.md).

**What the owner approved (2026-12-15):**
- decisions 1, 2, 3, 3b and 4
- the goal: fewer files and places to change on each story update, with no loss of quality

**On hold:** decisions 5 to 13. They change what the model sees and wait for the trial design.

Every task below is free and written test-first. No task changes what any model is sent. Each task's check proves this with:
- byte-identical frozen requests
- a byte-identical compiled story package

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

Parallelism:
- T1 and T2 own disjoint files and can run together, with `-n 8` each (16 cores shared by 2 runs).
- T3 starts after T2 is merged. Both change the story CLI's behaviour, and T3's tests copy the source tree.
- T4 runs after T3 and is the only task that edits story source.

## Before / after: hand edits for the realistic 1C edits

A hand edit is one story-CLI call, or one file a worker must touch by hand. Regenerated files come from one `sync_derived` run in every column.

| Edit (1C) | Today | After T1 | After T2 | After T3+T4 |
|---|---|---|---|---|
| Reword Brandon's warning | 3 | 3 | 3 | **1** |
| Move the number from blanket to wristband (`1C.yaml` records; plus 5 match claims, 1 catalog item and 4 tests, unchanged in every column) | 21 | 21 | 21 | **19** |
| Add a clue: a new placed item, fact, storylet and claim. Steps: `new item`, `new fact`, reveal by `set`, `new claim`, `order.knowledge` by `set --add`, match fields by `set`, golden `--write`, new test | 8 | **7** (golden in sync) | **6** (order kept by `new claim`) | 6 |
| Place an existing catalog item in 1C (`set` placement, then `set --add` to items) | 2 | 2 | **1** | 1 |
| Change a timed beat's text | 1 | 1 | 1 | 1 |
| Add a nudge line | 1 | 1 | 1 | 1 |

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

## T4. 1C adopts shared lines through the story CLI only (decisions 1 and 2, the 1C trial)

**Goal.** 1C's word-for-word shared phrases live once, in `lines:`. Every 1C text resolves to exactly today's text.

**Files it owns:**
- `data/stories/continuity-initiative/source/scenes/1C.yaml`
- `entry/fingerprint.json`, regenerated
- one assertion added to `tests/test_1c_clock.py`

**Lines to create, each with `set`.** The values are copied byte for byte from the current V, B-r1 and B-r2 texts.
- `warning_1c`. This is the whole `$theorist says, "Every guard is on the ramp. ... we lose the entrance."` sentence.
  - Then: V = lead-in + ` $lines.van_unload_1c $lines.warning_1c`.
  - Then: B-r1 = `$lines.van_unload_1c $lines.warning_1c`.
  - Then: B-r2 = its own body + ` $lines.warning_1c`.
- `van_unload_1c`. Runs from "A transfer van backs up to the top of the dock ramp." to "$player checks her watch without thinking."
- `stumble_06_1c`. The clause "one stumbling captive's blanket reads $designation_group-06", used in the B-r1 and B-r2 `says`. These feed today's `Known:` lines.

**New test:**
- `test_1c_shared_lines_resolve_to_the_texts_they_replaced`
  - Assert `story_text("beat:van_arrives_1c.say[0].text")` ends with `story_text("scene:1C.lines.warning_1c")`.
  - Assert the B-r1 text equals `van_unload_1c + " " + warning_1c`.
  - Assert the 1C source holds `$lines.warning_1c` exactly 3 times.

**Free proof** (the key one). The check requires:
- The compiled-package dump is byte-identical to HEAD's.
- `entry/*.json`, every frozen request and the golden are byte-identical.
- Only `fingerprint.json` and `1C.yaml` change.
- `fmt --check` and `names --check` are clean.

**Time budget.** The check must finish within 1100 s.

**Fun lens.** The player-facing text is unchanged, word for word. One gain: Brandon's warning can no longer drift between the three moments that use it. B-r2 keeps its own search body, so the "search for her" path still reads differently.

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

## Owner decisions still needed

**Before T1:**
1. Should the 7 finished-proof payload files be pinned as records and never rebuilt, rather than rebuilt by `sync_derived`? (Recommended: yes. They are the record of paid runs.)
2. Is it fine that `sync_derived` now rewrites the story golden file itself, so a count change shows up as a git diff to review rather than as a failing test? (Recommended: yes.)

**Before later tasks** (each a yes/no question):
3. T2: should the CLI keep `items` and `order.knowledge` up to date at edit time, rather than the compiler deriving them? Deriving them in the compiler would change runtime order. (Recommended: yes.)
4. T3: should shared lines be a scene-level `lines:` block written `$lines.<id>`, rather than going into the catalog's `names` list? (Recommended: yes. `names` compiles into `world.names` and is meant for nouns.)
5. T4: decision 2 saves 2 of 21 edits for the wristband change, not 12, because no authored text is generated. Go ahead anyway? (Recommended: yes. It is small, provably safe, and it is the base the trial needs.)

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
