from common import *
from sf_common import HEAD_CODE_DUMP
FILES = ["storygame/story_source/variables.py", "storygame/story_source/l1_root.py", "storygame/story_cmds/cmd_set.py", "storygame/story_cmds/cmd_drop.py", "storygame/story_cmds/cmd_impact.py", "storygame/story_cmds/cmd_rename.py"]
SPEC = r'''TASK SF3B (owner-approved 2026-12-15, screenplay-form consolidation, decisions 6B, 7 and 9): the catalog may hold `terms:`, a map of ROLE id -> map of PART name -> one-line text, for example
terms:
  number_carrier:
    one: blanket
    many: blankets
Any string in catalog.yaml, any scenes/<S>.yaml or scenes/<S>.match.yaml may use `$number_carrier.one` (case forms included: `$number_carrier.one.cap`). It resolves exactly like a catalog `names` value, before compile, and the `terms` section is NEVER compiled into the package (unlike `names`, which becomes world.names). So a story that uses a term compiles byte-identical to the inline text. No story file under data/ changes in this task (tests use copies).
CHANGES:
1. storygame/story_source/variables.py `_catalog_values`: load `terms`; each part becomes a form of that id; there is no `default` form, so a bare `$number_carrier` fails as `unknown story variable $number_carrier`. A part may use other variables (catalog ids, other terms), but not its own id (the existing self-reference rule refuses it).
2. storygame/story_source/l1_root.py: validate `terms` as an id map; each value a map of part name -> single-line string; part names match ^[a-z][a-z0-9_]*$ and are none of: cap, title, lower, upper, a, noun, plural, full, first, last, default, everyday; a term id must not repeat a characters, items or names id (add `terms` to the sections checked for repeated variable ids); `lines` stays reserved.
3. The compiler must not read `terms` into the package (check storygame/story_source/c_world.py and compiler.py; change them only if they would).
4. storygame/story_cmds/cmd_set.py: support the address `catalog:terms.<id>` (whole block, YAML mapping value) and `catalog:terms.<id>.<part>` (one part), creating or updating; the existing `catalog:story.protected_entities` address shows the pattern. `show catalog:terms.<id>.<part>` prints the part.
5. storygame/story_cmds/cmd_drop.py: dropping a term part or block that some string uses returns 2, prints the using addresses, and changes no file. storygame/story_cmds/cmd_impact.py: `impact catalog:terms.<id>.<part>` lists every using address. storygame/story_cmds/cmd_rename.py: renaming a term id returns 2 with the message `catalog terms cannot be renamed yet; set a new term and drop the old one`.
6. storygame/story_cmds/cmd_names.py: change only if `names --check` does not already scan `terms` strings.
7. One short paragraph in the authoring doc under docs/markdown-story-authoring/ that documents the catalog: what `terms` is for (one block per changeable thing, named by its role, parts named by how the prose uses it).
OLD TESTS: impact_scan finds no test naming _catalog_values. If a test pins the catalog section list, add `terms` there only.
EXACT NEW TESTS (names exact) in a NEW file tests/story_source/test_catalog_terms.py (add its tests/shard_durations.json row). Copy the source tree to tmp_path as tests/story_source/test_cmd_new.py does; find the numbers item by its catalog name "stenciled numbers" (its id may be blanket_stencils or captive_numbers). Write them FIRST and see each fail on its assertion; say what the first failure was; each must run under 10 s.
- test_term_compiles_to_the_same_package_as_inline_text: add terms {number_carrier: {one: blanket, many: blankets}}; set claim k_sl_1c_b_r1's `says` to "Guards walk living, sedated captives down the dock ramp; one stumbling captive's $number_carrier.one reads $designation_group-06."; assert compile_source_tree(copy).model_dump_json() == the untouched copy's dump.
- test_term_resolves_in_a_match_file_leak_term: replace leak term "blankets in order" of claim k_sl_1c_b_r1 in 1C.match.yaml with "$number_carrier.many in order"; dumps equal.
- test_term_resolves_in_a_catalog_alias: replace the numbers item's alias "blanket numbers" with "$number_carrier.one numbers"; dumps equal.
- test_term_case_form_resolves: a 1C text containing "$number_carrier.one.cap" resolves to text containing "Blanket".
- test_one_term_edit_changes_every_use: with the three uses above, `set catalog:terms.number_carrier.one wristband` and `.many wristbands`; recompile; the `says`, the leak term and the alias now read "wristband" / "wristbands in order" / "wristband numbers", and none of those three strings contains "blanket".
- test_bare_term_id_is_refused: "$number_carrier" alone in a 1C text fails compile with "unknown story variable $number_carrier".
- test_unknown_term_part_is_refused: "$number_carrier.few" fails with "unknown story variable $number_carrier.few".
- test_term_id_may_not_repeat_another_variable_id: terms {designation_group: {one: x}} gives an L1 diagnostic naming terms.designation_group.
- test_term_part_may_not_use_a_reserved_word: terms {number_carrier: {cap: x}} and {number_carrier: {noun: x}} each give an L1 diagnostic.
- test_terms_are_not_compiled_into_the_package: with the block present and used, the dump contains no "number_carrier" and no key "terms".
- test_guarded_term_inside_a_term_part_is_still_refused: first assert a term the loader's guarded-narration check refuses inline in 1C's `entry` is refused; then put it in a term part, use the part in `entry`, and assert the same refusal.
- test_names_check_flags_a_literal_name_inside_a_term_part: a part holding the friend character's literal first name makes `names --check` return non-zero.
- test_drop_refuses_a_term_part_in_use: returns 2, prints a using address, file bytes unchanged.
- test_impact_lists_every_record_that_uses_a_term_part: the output names each using address.
- test_set_creates_a_term_block_and_fmt_stays_clean: `set catalog:terms.number_carrier '{one: blanket, many: blankets}'` returns 0, `show catalog:terms.number_carrier.many` prints "blankets", `fmt --check` returns 0.
Edit only: the files named in CHANGES (plus c_world.py or compiler.py only if step 3 needs it), tests/story_source/test_catalog_terms.py, tests/shard_durations.json, a section-list pin test if one exists, and the one authoring doc. Do not change anything under data/.
''' + "\n" + pack(["storygame/story_source/variables.py"], ["_catalog_values", "resolve_source_files"]) + "\n" + pack(["storygame/story_source/l1_root.py"], ["_validate_catalog", "_validate_catalog_record"]) + "\n" + pack(["storygame/story_cmds/cmd_set.py"], ["_locate"]) + "\n" + pack(["storygame/story_cmds/cmd_drop.py"], ["run"]) + "\n" + pack(["storygame/story_cmds/cmd_impact.py"], ["run"]) + "\n" + pack(["storygame/story_cmds/cmd_rename.py"], ["run"]) + "\n" + impact(FILES, ["_catalog_values", "_validate_catalog", "_locate"])
names = ["test_term_compiles_to_the_same_package_as_inline_text", "test_term_resolves_in_a_match_file_leak_term", "test_term_resolves_in_a_catalog_alias", "test_term_case_form_resolves", "test_one_term_edit_changes_every_use", "test_bare_term_id_is_refused", "test_unknown_term_part_is_refused", "test_term_id_may_not_repeat_another_variable_id", "test_term_part_may_not_use_a_reserved_word", "test_terms_are_not_compiled_into_the_package", "test_guarded_term_inside_a_term_part_is_still_refused", "test_names_check_flags_a_literal_name_inside_a_term_part", "test_drop_refuses_a_term_part_in_use", "test_impact_lists_every_record_that_uses_a_term_part", "test_set_creates_a_term_block_and_fmt_stays_clean"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden || true)
[ -z "$bad" ] || { echo "no story source or golden file may change: $bad"; exit 1; }
grep -q '"tests/story_source/test_catalog_terms.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
''' + HEAD_CODE_DUMP + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 8 tests/story_source > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^storygame/story_source/(variables|l1_root|c_world|compiler)\\.py$|^storygame/story_cmds/(cmd_set|cmd_drop|cmd_impact|cmd_rename|cmd_names)\\.py$|^tests/story_source/test_.*\\.py$|^tests/shard_durations\\.json$|^docs/markdown-story-authoring/.*\\.md$"
write("sf3b", manifest("sf3b", SPEC, CHECK, allowed, "catalog terms ($role.part) resolve before compile in every source file and are never compiled; the CLI sets, shows, drops, lists and refuses renames of them; the real story package is byte-identical under the new code.", names, 3600, 8))
