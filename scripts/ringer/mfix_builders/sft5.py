from common import *
from sf_common import HEAD_CODE_DUMP

# SFT5 (owner decision, final, 2026-12-15): fix the root cause of the 1C pallet failure for every scene, in the
# engine. Root cause: .plans/new-game-plan/screenplay-form-trial-rootcause.md. A narrator reply that moves a PERSON
# to a spot the world cannot hold her in (a name that matches nothing in the world, or a thing in her own place that
# cannot hold a person) is refused today; the repair often swaps in an impossible real target and the whole turn is
# thrown away. New rule: she stays where she is, that one change is dropped on the first pass with no repair request,
# the rest of the turn is kept, and the drop is RECORDED in the turn record (dropped_moves), never silent.
# This matches the request line "Walking to something in the same place is not a change."
HEAD_BASE = "38f8c00c"
CHANGED = ("packages/worldkeeper/src/worldkeeper/model.py storygame/runtime/draft_changes.py "
           "storygame/runtime/draft_judge.py storygame/runtime/draft_record.py")
GATE_TESTS = ("packages/worldkeeper/tests/test_unplaceable_moves.py tests/test_unplaceable_moves.py "
              "tests/test_draft_floor_place.py")
GATE_CMD = (f".venv/bin/python scripts/mutation_gate.py --base {HEAD_BASE} --paths {CHANGED} --tests {GATE_TESTS} "
            "--max-mutants 400 --jobs 8 --exempt scripts/mutation_exemptions/sft5.json")
FILES = ["storygame/runtime/draft_changes.py", "storygame/runtime/draft_judge.py", "storygame/runtime/draft_record.py"]

SPEC = r'''TASK SFT5 (owner decision 2026-12-15: fix the root cause of the 1C pallet failure for ALL scenes, in the engine; general and story-agnostic; free, no model or network call). Read docs/contributor-guide/runtime-and-authoring-boundaries.md and docs/world-model-grounding.md first. World-model logic (anything that reads only world state) is a `World` method in packages/worldkeeper with its tests there; storygame only adapts and calls it. Only this one Ringer run is going; any parallel pytest uses at most `-n 16` (PYTEST_XDIST_AUTO_NUM_WORKERS=16); use `-n 0` for targeted runs.

THE PROBLEM. A narrator reply sometimes lists a place change that moves a PERSON (a character or a group) to a spot the world cannot hold her in, for example `{"op": "place", "thing": "Kristin", "to": "last water pallet", "by": "Kristin"}` for the command "Creep along the pallets to the last one." Today that change is refused (name_not_available, or move_refused when the target is a real thing such as the water pallets), a repair request is spent, the repair often names another impossible target, and the whole turn (good prose included) is thrown away. The request already tells the model "Walking to something in the same place is not a change."

THE RULE. In a reply's place change whose `thing` binds to a character or a group:
- (a) if the `to` name binds to nothing in the request scope (bind_name status "unavailable", after today's "floor" special case) AND matches no entity anywhere in the world (`world.matching_ids_loose(name)` is empty), or
- (b) if `to` binds to a thing that is in the person's current area and cannot hold a person,
then the person stays where she is: that one change is dropped on the FIRST pass, with no refusal and no repair request, and the rest of the reply (prose, other changes, additions, discovery) is handled exactly as today. The drop is recorded, never silent.
It must NOT change: moves of a person to a real reachable place (travel); moves to a place that is shut, closed or unreachable (still refused with today's codes); moves to a known entity that is out of scope (still refused as today); moves of a thing that is not a person (unchanged, including name_not_available); seats and enterable things (still moves); additions; every request text.

PART 1, the world (packages/worldkeeper/src/worldkeeper/model.py): add `World.unplaceable_move_reason(self, mover_id, target_id) -> str | None` with this exact behaviour:
- returns None when mover_id is not a character and not a group;
- returns "no_such_place" when target_id is None or `not self.exists(target_id)`;
- returns "cannot_hold_person" when target_id is a thing (not an area), `self.area(target_id) == self.area(mover_id)`, and `not self.is_enterable(target_id)`;
- returns None otherwise.
Docstring, plain words: a person cannot be put on or in that target, so the move would leave her where she is. Tests in a NEW file packages/worldkeeper/tests/test_unplaceable_moves.py (worldkeeper tests have no shard rows), on a small world built like packages/worldkeeper/tests/test_scene_view.py's make_world (an area with a character, a group, a plain thing, an enterable stool, a vehicle or enterable container, and a second area holding another plain thing), test_unplaceable_move_reason_rules asserting EXACTLY:
- (character, None) == "no_such_place"; (group, None) == "no_such_place"; (character, "nope-not-an-id") == "no_such_place";
- (plain thing as mover, None) is None; (plain thing as mover, other plain thing) is None;
- (character, plain thing in the same area) == "cannot_hold_person"; (group, same) == "cannot_hold_person";
- (character, enterable stool in the same area) is None; (character, enterable container in the same area) is None;
- (character, plain thing in the OTHER area) is None; (character, the other area) is None; (character, its own area) is None.

PART 2, the adapter (storygame/runtime/draft_changes.py and storygame/runtime/draft_judge.py):
- `_ApplyOneResult` gains `dropped: dict | None = None`; `AppliedChanges` gains `dropped_moves: tuple[dict, ...] = ()`.
- In `_apply_one`, for op "place" when the bound `thing` is a character or a group: compute the reason with `world.unplaceable_move_reason(thing, target)` where target is None for rule (a) (only when the to-binding is unavailable AND `world.matching_ids_loose(change.to)` is empty) and the bound id for rule (b). When the reason is not None, return `_ApplyOneResult(dropped={"person": <the person's request display name, as draft_name gives it>, "target": <change.to exactly as the reply wrote it>, "reason": <the reason>})` and change nothing in the world. Everything else in `_apply_one` stays as it is.
- In `apply_changes`, a dropped result is appended to a dropped list and the loop continues with the next change; `AppliedChanges(records, refusals, ..., dropped_moves=tuple(dropped))` on every return path that today returns the applied records (the refusal and question paths return no dropped moves, as today they return no records).
- In draft_judge.py, carry `result.dropped_moves` into the turn record's new field (below) wherever the applied change records are carried today. Do not change the repair text for any other refusal.

PART 3, the record (storygame/runtime/draft_record.py): `PieceRecord` gains `dropped_moves: list[_DroppedMove] = Field(default_factory=list, exclude_if=lambda value: value == [])` (copy how `offered` is declared, so a record with no dropped move serializes byte-identically to today). `_DroppedMove(_RecordModel)` has exactly the fields `person: str`, `target: str`, `reason: Literal["no_such_place", "cannot_hold_person"]` and refuses unknown keys like the other record models.

PART 4, the replay fixture. Write tests/fixtures/screenplay_c6_rejected_replies.json from the committed lines files with a small Python script (do not retype): for arm in "b", "c", "d" in that order, every row of .plans/new-game-plan/step4-run/live/lines-m7-sf<arm>.jsonl whose case ends with "-C6" and whose last record has outcome "rejected", in file order, as {"arm": arm, "sample": row["sample"], "raw_replies": last_record["raw_replies"]}; a JSON list, indent 1, final newline. It must hold exactly 12 entries (b 1-6, c 1, 3, 5, 6, d 3, 5).

EXACT NEW TESTS (names exact) in a NEW file tests/test_unplaceable_moves.py; add its row to tests/shard_durations.json with its measured seconds. Build the 1C turn-3 state with storygame.runtime.step4_cues._prepare on the C6 group read from .plans/new-game-plan/step4-run/cases-m7-sfb.json, and run the command with `run_draft_line(copy.deepcopy(state), "Creep along the pallets to the last one.", model, line_index=line_settings(group, 1)[0])` inside `line_settings(group, 1)[1]`; the model returns scripted replies and `_review_reply()` for review requests, and counts draft calls. A helper builds a reply JSON from prose, relocates and changes in the reply format the fixture shows. Write the tests FIRST and see each fail on its assertion; then run the gate below; every assertion exact (whole lists, `== 1`, `is None`), so that every mutant dies on the first run.
- test_unknown_target_move_is_dropped_and_recorded: one change {"op": "place", "thing": "Kristin", "to": "last water pallet", "by": "Kristin"} with prose P: record.outcome == "committed", record.stop is None, record.refusals == [], [m.model_dump() for m in record.dropped_moves] == [{"person": "Kristin", "target": "last water pallet", "reason": "no_such_place"}], exactly 1 draft call, the published text contains P, and in the resulting state the world area and parent of "player" equal those before the turn.
- test_non_container_thing_target_is_dropped: the same with "to": "water pallets" -> dropped_moves == [{"person": "Kristin", "target": "water pallets", "reason": "cannot_hold_person"}], committed, 1 draft call, player unmoved.
- test_other_changes_in_the_same_reply_still_land: changes [the "last pallet" move, {"op": "place", "thing": "Transit token", "to": "floor", "by": "Kristin"}]: committed, dropped_moves has exactly the one "last pallet" entry, and the token's parent after the turn equals its parent after a turn whose reply holds only the token change.
- test_real_place_moves_are_not_dropped: for each place the C6 request lists as "Reachable:" (read them from the rendered request), a reply moving Kristin there gives dropped_moves == [] (whatever the outcome); and its outcome, stop and refusal codes equal those of the same reply run with the new rule switched off (monkeypatch World.unplaceable_move_reason to return None).
- test_known_but_unreachable_place_is_still_refused: a reply moving Kristin to "holding block" gives dropped_moves == [] and the same outcome, stop and refusal codes as with the rule switched off (the same monkeypatch), and those codes are not empty.
- test_thing_moves_are_unchanged: a reply moving "Transit token" to "last water pallet" gives dropped_moves == [] and the same outcome, stop and refusal codes as with the rule switched off, and those codes include "name_not_available".
- test_replay_of_the_twelve_rejected_c6_turns: for each fixture entry, feed its raw_replies in order (then `_review_reply()` for reviews): outcome == "committed", stop is None, refusals == [], exactly 1 draft call, dropped_moves == [{"person": "Kristin", "target": <changes[0]["to"] of the entry's FIRST raw reply>, "reason": "no_such_place"}], and the player is unmoved. The fixture has 12 entries with (arm, sample) == [("b", 1), ("b", 2), ("b", 3), ("b", 4), ("b", 5), ("b", 6), ("c", 1), ("c", 3), ("c", 5), ("c", 6), ("d", 3), ("d", 5)].
- test_dropped_move_record_field: PieceRecord built from a committed record of the first test round-trips dropped_moves through model_dump/model_validate; a record with dropped_moves == [] has no "dropped_moves" key in model_dump(); a dropped move dict with an extra key, or reason "other", raises a validation error.

OLD TESTS: a test that pins today's refusal of a PERSON's move to an unknown name or to a non-holding thing in her own place may be updated to the new rule (name each one in your final message); run `scripts/impact_scan.py` on the changed files to find them. Never weaken any other test.

THE GATE (one command line; mutates every line you change against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft5.json as `[]`. Zero survivors with no exemption is the goal; at most 2 entries, only for a mutant that truly cannot change behaviour, each named in your final message. No ERROR is allowed. If the gate needs another existing test file for a mutant in draft_judge.py, add it to your run, but the check runs exactly the command above, so the new tests must kill every mutant themselves.
Edit only: packages/worldkeeper/src/worldkeeper/model.py, packages/worldkeeper/tests/test_unplaceable_moves.py (new), storygame/runtime/draft_changes.py, storygame/runtime/draft_judge.py, storygame/runtime/draft_record.py, tests/test_unplaceable_moves.py (new), tests/fixtures/screenplay_c6_rejected_replies.json (new), tests/shard_durations.json, scripts/mutation_exemptions/sft5.json (new), and old tests that pin the old person-move refusal (named). No story, request, plan, doc or other file.
''' + "\n" + pack(["storygame/runtime/draft_changes.py"], ["_ApplyOneResult", "AppliedChanges", "_apply_one", "apply_changes"]) + "\n" + impact(FILES, ["apply_changes", "AppliedChanges", "PieceRecord", "_apply_one"])
names = [
    "test_unknown_target_move_is_dropped_and_recorded",
    "test_non_container_thing_target_is_dropped",
    "test_other_changes_in_the_same_reply_still_land",
    "test_real_place_moves_are_not_dropped",
    "test_known_but_unreachable_place_is_still_refused",
    "test_thing_moves_are_unchanged",
    "test_replay_of_the_twelve_rejected_c6_turns",
    "test_dropped_move_record_field",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs .plans storygame/runtime/draft_request.py storygame/runtime/draft_wire.py storygame/runtime/draft_repair.py || true)
[ -z "$bad" ] || { echo "no story, plan, doc, request or repair-text file may change: $bad"; exit 1; }
grep -q '"tests/test_unplaceable_moves.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
test -f packages/worldkeeper/tests/test_unplaceable_moves.py || { echo "the worldkeeper test file is missing"; exit 1; }
grep -q "def unplaceable_move_reason" packages/worldkeeper/src/worldkeeper/model.py || { echo "World.unplaceable_move_reason is missing"; exit 1; }
if grep -n -i -E 'pallet|kristin|1C' storygame/runtime/draft_changes.py packages/worldkeeper/src/worldkeeper/model.py | grep -v -E '^\S+:[0-9]+:\s*#'; then echo "the rule must be story-agnostic"; exit 1; fi
$PY - <<'EOF'
import json
from pathlib import Path

R = Path(".plans/new-game-plan/step4-run/live")
want = []
for arm in "bcd":
    for line in (R / f"lines-m7-sf{arm}.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        last = row["records"][-1]
        if row["case"].endswith("-C6") and last["outcome"] == "rejected":
            want.append({"arm": arm, "sample": row["sample"], "raw_replies": last["raw_replies"]})
got = json.loads(Path("tests/fixtures/screenplay_c6_rejected_replies.json").read_text(encoding="utf-8"))
assert got == want and len(got) == 12, (len(got), len(want))
print("fixture equals the 12 rejected C6 lines")
EOF
''' + HEAD_CODE_DUMP + DRY_SAME + r'''for p in sfa sfb sfc sfd; do $PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7-$p.json --out $W/out/$p > $W/out/$p.log 2>&1 || { tail -20 $W/out/$p.log; exit 1; }; done
for p in sfa sfb sfc sfd; do cmp $W/out/$p/payloads.jsonl $R/dry/m7-$p/payloads.jsonl || { echo "m7-$p requests changed: requests must stay byte-identical"; exit 1; }; done
timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
cat > $W/replay.py <<'EOF'
import copy
import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _prepare, _review_reply, line_settings

R = Path(".plans/new-game-plan/step4-run")
group = next(g for g in json.loads((R / "cases-m7-sfb.json").read_text())["groups"] if g["id"].endswith("-C6"))
state = _prepare(group, [])
results = {}
for arm in "abcd":
    for line in (R / f"live/lines-m7-sf{arm}.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if not row["case"].endswith("-C6"):
            continue
        raws = list(row["records"][-1]["raw_replies"])
        calls = []

        def model(request, raws=raws, calls=calls):
            if request.kind == "review":
                return _review_reply()
            calls.append(1)
            return raws.pop(0)

        index, form = line_settings(group, 1)
        with form:
            result = run_draft_line(copy.deepcopy(state), group["commands"][0]["text"], model, line_index=index)
        record = result.records[-1]
        results[f"{arm}{row['sample']}"] = record.outcome
rejected = sorted(key for key, value in results.items() if value != "committed")
assert len(results) == 24 and not rejected, rejected
print("replay of all 24 recorded C6 turns (arms a to d): 24 committed, 0 rejected")
EOF
timeout 300 $PY $W/replay.py > $W/out/replay.log 2>&1 || { tail -20 $W/out/replay.log; echo "the recorded C6 replay still rejects a turn"; exit 1; }
tail -1 $W/out/replay.log
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 -rs packages/worldkeeper/tests/test_unplaceable_moves.py > $W/out/wk.log 2>&1 || { tail -30 $W/out/wk.log; exit 1; }
if grep -q -i "skipped" $W/out/wk.log; then tail -10 $W/out/wk.log; echo "a worldkeeper test was skipped"; exit 1; fi
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_unplaceable_moves.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
timeout 700 $PY -m pytest -q -p no:cacheprovider -n 16 tests/test_draft_floor_place.py tests/test_closed_place_travel.py tests/test_seat_game.py tests/test_draft_turn.py tests/test_draft_repair.py tests/test_draft_guard_pins.py tests/test_draft_clarify_scenarios.py tests/test_draft_travel.py tests/test_1c_clock.py tests/test_screenplay_trial_request.py tests/test_screenplay_trial_omit.py tests/test_screenplay_trial_harness.py tests/test_step4_cues.py tests/test_step4_live_cues.py packages/worldkeeper/tests > $W/out/wide.log 2>&1 || { tail -40 $W/out/wide.log; exit 1; }
tail -1 $W/out/wide.log
test -f scripts/mutation_exemptions/sft5.json || { echo "scripts/mutation_exemptions/sft5.json is missing"; exit 1; }
$PY - <<'EOF'
import json
entries = json.load(open("scripts/mutation_exemptions/sft5.json"))
assert isinstance(entries, list) and len(entries) <= 2, "at most 2 exemptions"
for entry in entries:
    assert set(entry) == {"file", "text", "reason"} and entry["reason"].strip(), entry
    for word in ("unplaceable", "dropped", "matching_ids_loose", "is_enterable", "exists", "area"):
        assert word not in entry["text"], (word, entry)
    print("EXEMPTION", entry["file"], repr(entry["text"]), "-", entry["reason"])
print(f"{len(entries)} exemptions")
EOF
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft5-gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/sft5-gate.log | head -40; echo "every mutant of the changed lines must be killed by the new tests"; exit 1; }
grep -q "^baseline passed" $W/out/sft5-gate.log || { tail -20 $W/out/sft5-gate.log; echo "the gate baseline did not pass"; exit 1; }
grep -E "^mutation gate" $W/out/sft5-gate.log
'''
allowed = ("^packages/worldkeeper/src/worldkeeper/model\\.py$|^packages/worldkeeper/tests/test_unplaceable_moves\\.py$"
           "|^storygame/runtime/draft_changes\\.py$|^storygame/runtime/draft_judge\\.py$|^storygame/runtime/draft_record\\.py$"
           "|^tests/test_unplaceable_moves\\.py$|^tests/fixtures/screenplay_c6_rejected_replies\\.json$|^tests/shard_durations\\.json$"
           "|^scripts/mutation_exemptions/sft5\\.json$|^tests/test_[a-z0-9_]+\\.py$")
m = manifest("sft5", SPEC, CHECK, allowed, "A person's place change to a spot the world cannot hold her in (a name matching nothing in the world, or a non-holding thing in her own place) is dropped on the first pass and recorded in the turn's dropped_moves, with the rest of the turn kept; travel, shut ways, out-of-scope names, thing moves and requests are unchanged; all 24 recorded C6 turns replay as committed; every mutant of the changed lines dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft5", m)
