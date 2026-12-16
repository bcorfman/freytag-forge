from common import *

# SFT15 (owner decision 2026-12-15, after PR #964): adopt the request lists. The owner overrides the "not adopted"
# result. The adopted form is B3: STANDING FACTS and ALREADY SHOWN with their briefing lines, no NOT KNOWN YET (it cost
# the clue check, C5 granted 1 of 6 against 6 of 6). The trial code is in git at TRIAL = c9006777^ (the commit before
# SFT14 retired it). The switch goes: the lists are sent whenever they have content.
TRIAL = "c9006777^"
SPEC = r'''TASK SFT15 (owner decision 2026-12-15: adopt the narrator-request lists STANDING FACTS and ALREADY SHOWN as part of every request; free, no model or network call). Only this one Ringer run is going; any parallel pytest uses at most `-n 16`; use `-n 0` for targeted runs.

WHAT AND WHY. A trial added lists to the narrator's request behind a switch that was off by default, then SFT14 deleted the code. The owner now adopts two of the lists for good, as the game's normal request, in every scene: STANDING FACTS (what is true in this scene now: the scene's situation line, then one line per person with a place text) and ALREADY SHOWN (beat text the player has already read in this scene). The third list, NOT KNOWN YET, is NOT adopted: leave it out entirely, including its briefing lines, its payload key and its renderer. There is no switch and no ContextVar: the lists are sent whenever they have content. The old code lives in git; read it with `git show c9006777^:<path>` (the commit just before the retirement). Use it as the source and change only what this spec says.

STEPS
1. Restore `storygame/runtime/draft_screenplay.py` from `c9006777^` (`git show c9006777^:storygame/runtime/draft_screenplay.py > storygame/runtime/draft_screenplay.py`), then remove everything about the switch and NOT KNOWN YET: the `ScreenplayForm` class, `SCREENPLAY_FORM`, `screenplay_form`, the `not_known_yet` entry of `BRIEFING_LINES`, and the now-unused imports. Keep `ShownCandidate`, `BRIEFING_LINES` (two keys: `standing_facts`, `already_shown`, text byte for byte), `contains_blocked`, `blocked_terms_for_scene`, `blocked_terms_for_state` (with its docstring) and `shown_beat_texts`. Rename the module to what it now is: do NOT rename it (other code and old records name it); keep the path.
2. `packages/worldkeeper/src/worldkeeper/model.py`: restore `World.placed_people` byte for byte from `c9006777^`, in the same place (right after `scene_view`'s sibling method it had). Restore its test `test_placed_people_lists_people_with_a_place_text_in_scene_view_order` in `packages/worldkeeper/tests/test_scene_view.py` byte for byte from `c9006777^`.
3. `storygame/runtime/draft_request.py`: re-apply the trial's wiring from `git diff c9006777 c9006777^ -- storygame/runtime/draft_request.py` (that diff, read backwards, is the retirement; re-applying it is the wiring), with these changes: (a) no `SCREENPLAY_FORM` lookup; the block always runs; (b) no `not_known_yet` anywhere (no payload key, no briefing lines, no blocked check on it); (c) `payload["standing_facts"]` and `payload["already_shown"]` are set only when they have content; the matching briefing lines are inserted before "Return only a JSON object that follows the reply format." only for lists that are present, in the order standing_facts then already_shown; (d) keep the blocked-term check on standing facts, raising `ValueError(f"standing fact contains a blocked term: '{term}'")`; (e) keep `listed_claim_ids` and the `blocked_terms_for_scene` compatibility export exactly as the trial had them. Everything else in the file stays.
4. `storygame/runtime/draft_wire.py`: re-apply the retirement diff backwards the same way, for the two lists only: add `standing_facts` and `already_shown` to the allowed payload keys (NOT `not_known_yet`; a payload with that key must be refused as an unknown key, as today), render `STANDING FACTS:` before the `- Known:` lines and `ALREADY SHOWN:` after them, each followed by `- <value>` lines, and refuse a list that is not a list of strings with `ValueError(f"{key} must be a list of strings")`.
5. Tests (new files, ported from the trial's tests, which you read with `git show c9006777^:tests/test_screenplay_trial_request.py` and `git show c9006777^:tests/test_screenplay_licensed_terms.py`): write `tests/test_request_lists.py` and `tests/test_blocked_terms_for_state.py`. Port, do not invent: drop every use of `screenplay_form`, the switch, `omit`, `briefing_omit`, `not_known_yet` and NOT KNOWN YET; the lists are now present by default, so a test that said "switch off leaves the request unchanged" becomes "a scene with nothing to list sends neither list and no briefing line". Exact names:
   tests/test_request_lists.py: test_a_scene_with_nothing_to_list_sends_neither_list, test_request_carries_standing_facts_and_already_shown_and_never_not_known_yet, test_briefing_lines_are_sent_only_with_their_list, test_request_fits_the_limit_and_trims_nothing_extra, test_request_lists_never_carry_a_blocked_term, test_already_shown_follows_the_known_line_rest_rule, test_render_draft_rejects_non_string_list_items, test_request_carries_no_beat_text_before_it_is_shown, test_shown_beats_require_the_current_scene_and_committed_record, test_standing_facts_come_from_the_world_turn_by_turn, test_blocked_standing_fact_error_names_its_kind, test_shown_candidates_are_this_scenes_fired_events_and_listed_claims, test_shown_records_are_this_scenes_committed_records, test_lists_render_in_place_and_validate, test_render_draft_refuses_a_not_known_yet_key.
   tests/test_blocked_terms_for_state.py: test_blocked_terms_for_state_rules, test_entry_states_build_in_every_scene, test_1c_guarantees_hold.
   Each new test must run under 10 s; time them (`pytest --durations=10`) and report any over 10 s with what you found.
6. Re-freeze and sync (free): the request now carries the lists, so every frozen request file changes. Run `.venv/bin/python -m storygame.runtime.sync_derived` (it rebuilds the frozen requests, their hashes, entry snapshots, schema pin, coverage ledger and shard durations; the finished-proof records stay pinned and are never rebuilt) and keep its output. Then run `.venv/bin/python -m storygame.runtime.sync_derived --check`; it must be clean. If an old test pins the old request (a payload, a count of lines, a character length), update it to the new request and say which.
7. `docs/retired-code.md`: the SFT14 row says the lists were retired. Append to that row's first cell, before the `|`, one short sentence: "The lists STANDING FACTS and ALREADY SHOWN were adopted afterwards (SFT15), without the switch; draft_screenplay.py and World.placed_people came back; NOT KNOWN YET stays retired." Do not change any other cell.
Edit only the files named here and the derived files `sync_derived` writes. Never touch anything under data/stories except what `sync_derived` rewrites, never under scripts/ringer.
'''
names = ["test_a_scene_with_nothing_to_list_sends_neither_list",
         "test_request_carries_standing_facts_and_already_shown_and_never_not_known_yet",
         "test_briefing_lines_are_sent_only_with_their_list", "test_request_fits_the_limit_and_trims_nothing_extra",
         "test_request_lists_never_carry_a_blocked_term", "test_already_shown_follows_the_known_line_rest_rule",
         "test_render_draft_rejects_non_string_list_items", "test_request_carries_no_beat_text_before_it_is_shown",
         "test_shown_beats_require_the_current_scene_and_committed_record",
         "test_standing_facts_come_from_the_world_turn_by_turn", "test_blocked_standing_fact_error_names_its_kind",
         "test_shown_candidates_are_this_scenes_fired_events_and_listed_claims",
         "test_shown_records_are_this_scenes_committed_records", "test_lists_render_in_place_and_validate",
         "test_render_draft_refuses_a_not_known_yet_key", "test_blocked_terms_for_state_rules",
         "test_entry_states_build_in_every_scene", "test_1c_guarantees_hold",
         "test_placed_people_lists_people_with_a_place_text_in_scene_view_order"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- scripts/ringer data/stories/continuity-initiative/source || true)
[ -z "$bad" ] || { echo "no Ringer or story source file may change: $bad"; exit 1; }
test -f storygame/runtime/draft_screenplay.py || { echo "draft_screenplay.py must exist"; exit 1; }
found=$(grep -rn --include=*.py -E "ScreenplayForm|SCREENPLAY_FORM|screenplay_form|briefing_omit|not_known_yet|NOT KNOWN YET|NOT_KNOWN_YET" storygame packages scripts | grep -v -E "^(tests/|scripts/ringer/)" || true)
[ -z "$found" ] || { echo "the switch and NOT KNOWN YET must not exist in code: $found"; exit 1; }
grep -q "def placed_people" packages/worldkeeper/src/worldkeeper/model.py || { echo "World.placed_people must be restored"; exit 1; }
grep -q "def unplaceable_move_reason" packages/worldkeeper/src/worldkeeper/model.py || { echo "the SFT5 world rule must stay"; exit 1; }
grep -q "SFT15" docs/retired-code.md || { echo "docs/retired-code.md needs the SFT15 sentence"; exit 1; }
# the new request must be the old request plus only the two lists and their briefing lines
git show HEAD:.plans/new-game-plan/step4-run/dry/payloads.jsonl > $W/out/old-gs.jsonl
git show HEAD:.plans/new-game-plan/step4-run/dry/m6/payloads.jsonl > $W/out/old-m6.jsonl
git show HEAD:.plans/new-game-plan/step4-run/dry/m7/payloads.jsonl > $W/out/old-m7.jsonl
W="$W" $PY - <<'E'
import json, os, sys
W = os.environ.get("W") or "/home/bcorfman/dev/ringer-work/sft15"
pairs = [("out/old-gs.jsonl", ".plans/new-game-plan/step4-run/dry/payloads.jsonl"),
         ("out/old-m6.jsonl", ".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl"),
         ("out/old-m7.jsonl", ".plans/new-game-plan/step4-run/dry/m7/payloads.jsonl")]
lists = {"standing_facts", "already_shown"}
briefing = {"STANDING FACTS are true in this scene now. Use them as background.",
            "ALREADY SHOWN is what the player has already read. Do not tell it again.",
            "Do not retell it in other words."}
changed = with_lists = 0
for old_path, new_path in pairs:
    old = [json.loads(l) for l in open(os.path.join(W, old_path))]
    new = [json.loads(l) for l in open(new_path)]
    assert len(old) == len(new), f"{new_path}: row count changed {len(old)} -> {len(new)}"
    for o, n in zip(old, new):
        assert (o["case"], o["sample"]) == (n["case"], n["sample"]), f"{new_path}: row order changed"
        p = {k: v for k, v in n["payload"].items() if k not in lists}
        assert p == o["payload"], f"{new_path} {n['case']}: the request changed beyond the two lists"
        sys_lines = [x for x in n["system"].split("\n") if x not in briefing]
        assert sys_lines == o["system"].split("\n"), f"{new_path} {n['case']}: the instructions changed beyond the briefing lines"
        assert "not_known_yet" not in n["payload"], f"{new_path} {n['case']}: NOT KNOWN YET leaked in"
        if n != o:
            changed += 1
        if lists & set(n["payload"]):
            with_lists += 1
print(f"rows changed: {changed}; rows carrying a list: {with_lists}")
assert with_lists > 0, "no frozen request carries a list: the adoption did nothing"
E
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log | tail -30; echo "sync_derived --check must be clean"; exit 1; }
grep -q "proof_records: unchanged" $W/out/sync.log || { cat $W/out/sync.log; echo "the finished-proof records must stay verified"; exit 1; }
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/draft_request\\.py$|^storygame/runtime/draft_wire\\.py$"
           "|^packages/worldkeeper/src/worldkeeper/model\\.py$|^packages/worldkeeper/tests/test_scene_view\\.py$"
           "|^tests/|^\\.plans/new-game-plan/step4-run/dry/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$"
           "|^\\.plans/qualification/coverage-ledger\\.md$|^data/stories/continuity-initiative/entry/|^docs/retired-code\\.md$")
m = manifest("sft15", SPEC, CHECK, allowed, "STANDING FACTS and ALREADY SHOWN are part of every narrator request; NOT KNOWN YET is not; the switch is gone; every frozen request equals the old one plus only the lists and their briefing lines; sync_derived is clean.", names, 3600, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft15", m)
