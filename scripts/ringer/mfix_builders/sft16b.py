from common import *

# SFT16b: close the four mutation survivors Ringer's gate found in SFT16 (committed as work in progress at 216bd8b8).
# Tests only: no production change. The gate's base is the commit before SFT16, so it breaks the lines SFT16 added.
BASE = open("/tmp/sft16.base").read().strip()
SRC = ["storygame/runtime/draft_request.py", "storygame/runtime/draft_screenplay.py", "storygame/runtime/draft_wire.py",
       "storygame/story_cmds/cmd_set.py", "storygame/story_package/loader.py", "storygame/story_package/models.py",
       "storygame/story_source/c_knowledge.py", "storygame/story_source/compiler.py",
       "storygame/story_source/convert_reveals.py", "storygame/story_source/convert_scene.py",
       "storygame/story_source/l1_root.py", "storygame/story_source/l1_scene.py"]
SPEC = r'''TASK SFT16b (tests only; free, no model or network call). Only this one Ringer run is going; use `-n 0` for targeted runs.

CONTEXT. The previous task added an optional claim field `not_yet_known` and a NOT KNOWN YET request list (already committed; read `storygame/story_package/loader.py` `_validate_not_yet_known`, `storygame/story_package/models.py` line with `not_yet_known`, and `tests/test_not_yet_known.py`). Ringer's mutation gate then found four breakages that no test catches. Add tests to `tests/test_not_yet_known.py` so that each breakage fails a test. Do NOT change any production file, and do not remove or weaken any existing test.
The four survivors:
1. storygame/story_package/loader.py, in `_validate_not_yet_known`: `item.leak_terms or ()` changed to `item.leak_terms` (and `()` negated). No test has a claim whose OWN `leak_terms` (not a scene-wide guarded term) appears in its `not_yet_known` line, and none has a claim with `leak_terms` unset. Add one test of each: a line containing the claim's own leak term is refused with StoryPackageError naming the claim id and the term; a claim whose `leak_terms` is None and whose line is fine loads.
2. storygame/story_package/loader.py, the call `_validate_not_yet_known(package)` in the loader's main validation sequence: replacing it with `pass` survives, because the existing refusal tests call the function or the model directly. Add a test that goes through the real loader entry point (`load_story_package` on a package directory built from a tiny copy of a fixture or of the continuity package with one claim's `not_yet_known` set to a revealing term, then to a blank string) and expects StoryPackageError.
3. storygame/story_package/models.py: `Field(default=None, min_length=1, ...)` with `min_length` changed from 1 to 2 survives. Add a test that a one-character `not_yet_known` line ("x") is accepted by the model and survives the package round trip.
Name the new tests exactly: test_a_claims_own_leak_term_in_its_line_is_refused_at_load, test_a_claim_without_leak_terms_loads_with_a_clean_line, test_the_real_loader_refuses_a_revealing_or_blank_line, test_a_one_character_line_is_accepted.
Each new test must run under 10 s; time them and report any over. Edit only tests/test_not_yet_known.py (and tests/shard_durations.json if its check says so).
'''
names = ["test_a_claims_own_leak_term_in_its_line_is_refused_at_load", "test_a_claim_without_leak_terms_loads_with_a_clean_line",
         "test_the_real_loader_refuses_a_revealing_or_blank_line", "test_a_one_character_line_is_accepted"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "tests/test_not_yet_known\.py|tests/shard_durations\.json" || true)
[ -z "$bad" ] || { echo "only tests/test_not_yet_known.py may change: $bad"; exit 1; }
git diff HEAD -- tests/test_not_yet_known.py | grep -E "^-[^-]" && { echo "do not remove or change an existing test line"; exit 1; } || true
timeout 1500 $PY scripts/mutation_gate.py --base ''' + BASE + r''' --paths ''' + " ".join(SRC) + r''' --tests tests/test_not_yet_known.py tests/test_request_lists.py --max-mutants 200 > $W/out/gate16.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate" $W/out/gate16.log | head -30; echo "every breakage must fail a test: add a test for each SURVIVED line"; exit 1; }
tail -1 $W/out/gate16.log
grep -q "survived 0" $W/out/gate16.log || { tail -3 $W/out/gate16.log; echo "no breakage may survive"; exit 1; }
'''
allowed = "^tests/test_not_yet_known\\.py$|^tests/shard_durations\\.json$"
m = manifest("sft16b", SPEC, CHECK, allowed, "The four SFT16 mutation survivors now fail a test each; only tests changed; the gate against the pre-SFT16 base reports survived 0.", names, 3000, 8)
task = m["tasks"][0]
# the stock gate stanza finds no changed source in this task and is skipped; the explicit gate above replaces it
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft16b", m)
