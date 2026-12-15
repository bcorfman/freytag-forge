from common import *

# SFT16 (owner, 2026-12-15): add the third list, NOT KNOWN YET, in a corrected form. The trial list failed on its
# wording (a briefing line said "the answer stays unclear", so the model hedged on C5 and the clue was refused) and on
# its source (one hand-written 1C line). This task builds the data path and the request lines only. It writes no story
# prose: with no authored line anywhere, every request stays byte-identical, which the check proves. The owner/Claude
# authors the lines afterwards with the story CLI.
SPEC = r'''TASK SFT16 (owner decision 2026-12-15: add the third narrator-request list, NOT KNOWN YET, built correctly; free, no model or network call). Only this one Ringer run is going; any parallel pytest uses at most `-n 16`; use `-n 0` for targeted runs.

CONTEXT. HEAD already sends two lists in every request: STANDING FACTS and ALREADY SHOWN (read `storygame/runtime/draft_request.py` near `standing_facts` and `already_shown`, `storygame/runtime/draft_screenplay.py` for `BRIEFING_LINES`, `storygame/runtime/draft_wire.py` for the renderer). NOT KNOWN YET is a list of what nobody in the scene knows yet, so the model does not say it or let a character guess it. An earlier trial version made the model hedge on a legitimate clue, because its briefing said "If the player asks, the answer stays unclear." and its text was hand-written for one scene. The corrected form has two differences: its briefing never tells the model to be unclear, and the lines come from the story, one authored line per claim.

BUILD
1. A new optional field on a knowledge claim, named `not_yet_known`: one plain sentence (a string, never blank when present) that says, without revealing it, what the claim would tell the player. It follows the same path as the claim field `earn_when`: the package model `KnowledgeDefinition` in `storygame/story_package/models.py`; the story-source compiler (read where `earn_when` is handled in `storygame/story_source/c_knowledge.py`, `l1_scene.py`, `l2_claims.py`); the story CLI `set` command's allowed fields (`storygame/story_cmds/cmd_set.py`, around its `"earn_when"` entry) and the CLI `new claim` if it lists claim fields. Absent field = today's behaviour exactly; a package that never sets it compiles to the same bytes as today (the field is omitted from the compiled package when absent, as other optional claim fields are: use `exclude_if` the way `voiceable` does).
2. Load-time guard (storygame/story_package/loader.py, next to the existing leak-term and delivery text checks): a `not_yet_known` line must not be blank, and must contain none of the claim's own `leak_terms` and none of the scene's guarded narration terms, using the same matching the request uses (`contains_blocked` with `blocked_terms_for_scene` in draft_screenplay.py; avoid a circular import: call the loader's own helpers such as `guarded_narration_terms` and `term_lookup_forms` directly). A violation raises StoryPackageError naming the claim id and the term.
3. The request (draft_request.py): add the list `not_known_yet` to the payload when it has content: for each claim whose `available_in_scenes` contains the current scene, that has a `not_yet_known` line, and that is NOT in `projection.committed_knowledge`, the line, in the order the claims appear in `state.package.knowledge.knowledge`; no repeats. Run it through the same blocked-term check as standing facts, with `ValueError(f"not known yet line contains a blocked term: '{term}'")`. Its briefing lines are added to `BRIEFING_LINES["not_known_yet"]` and inserted exactly like the other two lists' lines, after ALREADY SHOWN's, only when the list is present. The three lines, byte for byte:
   "NOT KNOWN YET is what nobody here knows yet. Do not say it."
   "Do not let any character guess it."
   "An opportunity below can still let you reveal it. Then follow the opportunity."
4. The renderer (draft_wire.py): allow the payload key `not_known_yet`; render `NOT KNOWN YET:` with `- <value>` lines right after the ALREADY SHOWN block; refuse a value that is not a list of strings with `ValueError("not_known_yet must be a list of strings")` as the other lists do.
5. Old tests: `tests/test_request_lists.py` has `test_render_draft_refuses_a_not_known_yet_key` and a test that no request ever carries `not_known_yet`; update them to the new behaviour (the key is accepted when it is a list of strings; a request carries it only when a claim has a line). Update any other old test that pins the old field list, and the schema pin and derived files through `.venv/bin/python -m storygame.runtime.sync_derived` (then `--check` must be clean).
6. New tests, exact names, in tests/test_not_yet_known.py: test_a_claim_without_the_field_adds_no_list, test_the_list_holds_this_scenes_unknown_claims_in_scene_order, test_a_known_claim_leaves_the_list, test_a_claim_from_another_scene_is_not_listed, test_the_briefing_never_tells_the_model_to_be_unclear, test_render_draft_renders_not_known_yet_after_already_shown, test_a_line_with_a_blocked_term_is_refused_at_load, test_a_blank_line_is_refused_at_load, test_the_cli_can_set_the_field, test_the_field_survives_source_compile_and_the_package_round_trip, test_a_listed_line_with_a_blocked_term_is_refused_in_the_request. Build small packages from tests/fixtures or an in-memory package the way tests/test_request_lists.py does; each test under 10 s (report any over).
Do NOT write any `not_yet_known` line into data/stories: no story prose in this task. Edit only the files named here, the derived files `sync_derived` writes, and tests.
'''
names = ["test_a_claim_without_the_field_adds_no_list", "test_the_list_holds_this_scenes_unknown_claims_in_scene_order",
         "test_a_known_claim_leaves_the_list", "test_a_claim_from_another_scene_is_not_listed",
         "test_the_briefing_never_tells_the_model_to_be_unclear", "test_render_draft_renders_not_known_yet_after_already_shown",
         "test_a_line_with_a_blocked_term_is_refused_at_load", "test_a_blank_line_is_refused_at_load",
         "test_the_cli_can_set_the_field", "test_the_field_survives_source_compile_and_the_package_round_trip",
         "test_a_listed_line_with_a_blocked_term_is_refused_in_the_request"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- scripts/ringer data/stories/continuity-initiative/source || true)
[ -z "$bad" ] || { echo "no Ringer or story source file may change: $bad"; exit 1; }
found=$(grep -rn "not_yet_known" data/stories || true)
[ -z "$found" ] || { echo "no story may carry a not_yet_known line in this task: $found"; exit 1; }
grep -q "An opportunity below can still let you reveal it. Then follow the opportunity." storygame/runtime/draft_screenplay.py || { echo "the third briefing line is missing"; exit 1; }
if grep -rn "stays unclear\|answer stays" storygame | grep -q .; then echo "the old hedging line must not exist"; exit 1; fi
''' + DRY_FROZEN + r'''timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -30 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
grep -q "proof_records: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "the finished-proof records must stay verified"; exit 1; }
git status --porcelain --untracked-files=all -- .plans data | grep -v -E "step4-run/(dry|frozen-sha256)|qualification/coverage-ledger|continuity-initiative/entry" || true
git diff --quiet HEAD -- .plans/new-game-plan/step4-run/dry || { echo "every frozen request must stay byte-identical: no claim has a line yet"; git diff --stat HEAD -- .plans/new-game-plan/step4-run/dry | tail -3; exit 1; }
'''
allowed = ("^storygame/|^packages/|^tests/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$"
           "|^\\.plans/qualification/coverage-ledger\\.md$|^data/stories/continuity-initiative/entry/")
m = manifest("sft16", SPEC, CHECK, allowed, "A claim can carry a not_yet_known line; the request lists the current scene's unknown claims' lines under NOT KNOWN YET with a briefing that never says to be unclear; with no line authored every frozen request is byte-identical; sync_derived is clean.", names, 3600, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft16", m)
