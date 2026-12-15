from common import *
from sf_common import HEAD_CODE_DUMP

# SFT6 (all-scenes screenplay design, step 1; owner delegated the path 2026-12-15). Runs after SFT5 is applied.
# Problem found free: the trial switch blocks every guarded term in a scene, even once the player knows it, so B
# cannot be built in Continuity 2A ("facility gate" in the scene description) or Lighthouse 1B ("lamp room").
# The story loader allows such a term once the knowledge that names it is known. New rule, story-agnostic:
# a term stops blocking when it is one of a known knowledge item's own words (its aliases or multi-word
# must-convey phrasings), unless it is an explicit leak term of any knowledge (those name what must NOT be said,
# for example 1C's hidden number "c-118-07" and "numbers run in order", so they always keep blocking).
# Checked free on every scene's entry state before writing: 2A and Lighthouse 1B clear; 1C keeps both terms.
GATE_PATHS = "storygame/runtime/draft_screenplay.py storygame/runtime/draft_request.py"
GATE_TESTS = ("tests/test_screenplay_licensed_terms.py tests/test_screenplay_trial_request.py "
              "tests/test_screenplay_trial_omit.py")
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base HEAD --paths {GATE_PATHS} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft6.json")
FILES = ["storygame/runtime/draft_screenplay.py", "storygame/runtime/draft_request.py"]

SPEC = r'''TASK SFT6 (screenplay form in every scene, step 1; free, no model or network call). Only this one Ringer run is going; any parallel pytest uses at most `-n 16` (PYTEST_XDIST_AUTO_NUM_WORKERS=16); use `-n 0` for targeted runs. Do NOT touch storygame/runtime/draft_changes.py, draft_judge.py, draft_record.py or packages/worldkeeper (another task owns them).

THE PROBLEM. The screenplay trial switch refuses a STANDING FACTS line or an ALREADY SHOWN text that contains any guarded term of the scene (`blocked_terms_for_scene`), even when the player already knows the knowledge that term belongs to. So the B request raises ValueError in Continuity 2A (its scene description says "facility gate", owned by k_scene_2a_entry) and in Lighthouse 1B ("lamp room", owned by k_lamp_room). The story loader's own check (`_validate_narration_term_traps` in storygame/story_package/loader.py) allows such a term once its owning knowledge is known.

THE RULE (storygame/runtime/draft_screenplay.py), story-agnostic: add `blocked_terms_for_state(package, scene_id: str, known_ids: Collection[str]) -> frozenset[str]` = `blocked_terms_for_scene(package, scene_id)` minus (licensed minus explicit), where
- licensed = for every knowledge item whose id is in known_ids: the folded `term_lookup_forms` (from storygame.story_package.loader) of each of its aliases, and of each must_convey phrasing that has more than one word;
- explicit = the folded `term_lookup_forms` of every entry of every knowledge item's `leak_terms` in the package, when that item's leak_terms is not None (these name what must NOT be said, so they never stop blocking);
- folded means the module's existing `_fold` (casefold, single spaces).
Docstring, plain words: "A term stops blocking once the player knows the knowledge that names it, as the story loader's own check allows; a term listed as a leak term never stops blocking, because it names what must not be said." Keep `blocked_terms_for_scene` unchanged (the scorer uses it).
In storygame/runtime/draft_request.py, the screenplay block uses `blocked_terms_for_state(state.package, state.current_scene_id, [item.id for item in projection.committed_knowledge])` instead of `blocked_terms_for_scene(...)`, for every check it makes today (standing facts, NOT KNOWN YET lines, ALREADY SHOWN). Nothing else changes; with the switch off nothing changes at all.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_licensed_terms.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate below; every assertion exact so every mutant dies on the first run.
- test_blocked_terms_for_state_rules: a fake package built from types.SimpleNamespace: knowledge items kA {id "kA", aliases ["Blue  Door"], must_convey [["red key", "key"]], leak_terms None, available_in_scenes ["S"]} and kB {id "kB", aliases ["green lamp"], must_convey [], leak_terms ["green lamp", "secret code", "xyzzy"], available_in_scenes ["S"]}; knowledge_indexes.leak_term_to_knowledge {"blue door": ("kA",), "red key": ("kA",), "green lamp": ("kB",), "secret code": ("kB",)}. Assert exactly: blocked_terms_for_state(fake, "S", ()) == {"blue door", "red key", "green lamp", "secret code", "xyzzy"}; with ["kA"] == {"green lamp", "secret code", "xyzzy"} (kA's alias "Blue  Door" folds to "blue door" and its two-word phrasing "red key" is licensed; the one-word "key" was never blocked); with ["kB"] == the () result (kB's alias is also its own leak term, so it never stops blocking); with ["kA", "kB"] == {"green lamp", "secret code", "xyzzy"}; with ["unknown"] == the () result; for scene "T" (no item available there) with () == {"blue door", "red key", "green lamp", "secret code"} (the guarded multi-word index terms only, no "xyzzy").
- test_entry_states_build_b_in_every_scene: for Continuity 2A and Lighthouse 1B (story "lighthouse-keeper-discovery"), the entry state from storygame.runtime.step4_cues._prepare with prelude [] and command "Look around." run with run_draft_line (no line_index; `_final_reply`) inside screenplay_form([]): no error, and payload["standing_facts"][0] == that scene's frame situation; with blocked_terms_for_state(package, scene, ()) the situation still contains a blocked term ("facility gate" for 2A, "lamp room" for 1B), proving the known knowledge is what clears it.
- test_1c_guarantees_hold: with the 1C package, blocked_terms_for_state(package, "1C", [every knowledge id]) contains "c-118-07" and "numbers run in order"; contains_blocked of the k_sl_1c_h_r1 delivery text against that set == "c-118-07"; building the 1C turn-3 request (prelude 2 x "Watch the ramp.", command "Give the hooded woman my watch.") inside screenplay_form(["Whether the blanket numbers run in order."]) raises ValueError containing "numbers run in order"; the same command inside screenplay_form(["The number under the hooded woman's hood."]) gives payload["already_shown"] == [the van_arrives_1c realization text].
OLD TESTS: none should change; if one does, name it and why.

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft6.json as `[]`. Zero survivors is the goal; at most 1 entry, only for a mutant that cannot change behaviour, named in your final message. No ERROR allowed.
Edit only: storygame/runtime/draft_screenplay.py, storygame/runtime/draft_request.py, tests/test_screenplay_licensed_terms.py (new), tests/shard_durations.json, scripts/mutation_exemptions/sft6.json (new).
''' + "\n" + impact(FILES, ["blocked_terms_for_scene", "contains_blocked"])
names = ["test_blocked_terms_for_state_rules", "test_entry_states_build_b_in_every_scene", "test_1c_guarantees_hold"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans storygame/runtime/draft_changes.py storygame/runtime/draft_judge.py storygame/runtime/draft_record.py packages || true)
[ -z "$bad" ] || { echo "only the screenplay switch, its test and sft6.json may change: $bad"; exit 1; }
grep -q '"tests/test_screenplay_licensed_terms.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
grep -q "def blocked_terms_for_state" storygame/runtime/draft_screenplay.py || { echo "blocked_terms_for_state is missing"; exit 1; }
if grep -n -i -E 'continuity|lighthouse|kristin|pallet|facility|lamp' storygame/runtime/draft_screenplay.py; then echo "draft_screenplay.py must be story-agnostic"; exit 1; fi
''' + HEAD_CODE_DUMP + DRY_SAME + r'''for p in sfa sfb sfc sfd; do $PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-$p.json --out $W/out/$p > $W/out/$p.log 2>&1 || { tail -20 $W/out/$p.log; exit 1; }; done
for p in sfa sfb sfc sfd; do cmp $W/out/$p/payloads.jsonl $R/dry/m7-$p/payloads.jsonl || { echo "m7-$p requests changed: the 1C trial requests must stay byte-identical"; exit 1; }; done
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
$PY - <<'EOF'
import copy
from pathlib import Path

from storygame.runtime.draft_screenplay import screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _final_reply, _prepare

scenes = [("continuity-initiative", s) for s in ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")]
scenes += [("lighthouse-keeper-discovery", "1A"), ("lighthouse-keeper-discovery", "1B")]
for story, scene in scenes:
    group = {"id": "p", "cue": "nudge_follow", "story": story, "scene": scene, "prelude": [], "expect_lines": [],
             "samples": 1, "commands": [{"id": "c", "text": "Look around."}]}
    failures = []
    state = _prepare(group, failures)
    assert state is not None, (story, scene, failures)
    seen = {}

    def model(request, group=group, seen=seen):
        if request.kind != "review":
            seen["payload"] = request.payload
        return _final_reply(request, group)

    with screenplay_form([]):
        run_draft_line(copy.deepcopy(state), "Look around.", model)
    assert "payload" in seen, (story, scene)
print("B builds at the entry of all 11 scenes")
EOF
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_licensed_terms.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
timeout 400 $PY -m pytest -q -p no:cacheprovider -n 16 tests/test_screenplay_trial_request.py tests/test_screenplay_trial_omit.py tests/test_screenplay_trial_harness.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
test -f scripts/mutation_exemptions/sft6.json || { echo "scripts/mutation_exemptions/sft6.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft6.json')); assert isinstance(e, list) and len(e) <= 1 and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() for x in e), e; print(len(e), 'exemptions')"
timeout 1200 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft6-gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/sft6-gate.log | head -30; echo "every mutant of the changed lines must die"; exit 1; }
grep -q "^baseline passed" $W/out/sft6-gate.log || { tail -20 $W/out/sft6-gate.log; echo "the gate baseline did not pass"; exit 1; }
grep -E "^mutation gate" $W/out/sft6-gate.log
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/draft_request\\.py$"
           "|^tests/test_screenplay_licensed_terms\\.py$|^tests/shard_durations\\.json$|^scripts/mutation_exemptions/sft6\\.json$")
m = manifest("sft6", SPEC, CHECK, allowed, "The screenplay switch blocks a term only until the player knows the knowledge that names it (explicit leak terms always block), so B builds at the entry of all 11 scenes; 1C's hidden-number guarantees hold; 1C trial requests and every frozen request are byte-identical; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft6", m)
