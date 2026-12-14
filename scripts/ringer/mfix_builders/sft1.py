from common import *
from sf_common import HEAD_CODE_DUMP

# SFT1: the screenplay-form trial render behind a switch that is off by default.
# Design: .plans/new-game-plan/screenplay-form-trial-design.md section 2 (owner approved 2026-12-14, all 8 questions yes).
FILES = ["storygame/runtime/draft_request.py", "storygame/runtime/draft_wire.py"]
SPEC = r'''TASK SFT1 (owner-approved 2026-12-14, the screenplay-form trial for scene 1C, design section 2): add a trial-only request form behind a switch that is OFF by default. With the switch off, every request, frozen file and the compiled story package must stay byte-identical. With it on, the draft request gains three short lists and their briefing lines; nothing already in the request is removed, reordered or reworded. No story file changes. No model call. Only this one Ringer run is going, so any parallel pytest uses at most `-n 16` with PYTEST_XDIST_AUTO_NUM_WORKERS=16; use `-n 0` for targeted runs of a few files.

THE SWITCH (new module storygame/runtime/draft_screenplay.py; story-agnostic: no story id, scene id, character name or story text may appear in it):
- `SCREENPLAY_FORM`: a `contextvars.ContextVar` whose default is None.
- `screenplay_form(not_known_yet: Sequence[str])`: a context manager (contextlib.contextmanager) that sets SCREENPLAY_FORM to a frozen dataclass `ScreenplayForm` with one named field `not_known_yet: tuple[str, ...]`, and always resets it on exit (also on an exception).
- In storygame/runtime/draft_request.py, at the end of `_build_draft_payload` (before `return payload`): when `SCREENPLAY_FORM.get()` is not None, add the lists below to the payload and the matching briefing lines to `payload["instructions"]`. Because the trim loop calls `_build_draft_payload`, the new lists count toward `REQUEST_LIMIT_BYTES`. When the switch is None nothing changes (not even key order).
- Pass `_build_draft_payload`'s already computed values in; do not rebuild the projection. The claim ids of the `Known:` lines actually listed are the ids kept by the existing filter `item.id not in projection.rested_ids or KnowledgeProjector.recalls(claims_by_id[item.id], named)`; compute that id list once and use it both for `payload["known"]` (unchanged output) and for ALREADY SHOWN.

THE THREE LISTS (payload keys, each a list of strings, each key present only when its list is non-empty, added in this order):
1. `standing_facts`:
   - first item: the current scene's frame `situation`, verbatim (`state.package.knowledge.scene_frames`, the frame whose scene_id is the current scene), when non-empty;
   - then one item per person in the scene that has a placement text, in `world.scene_view(protagonist)` order, written exactly `f"{name}: {text}."` where name is the request's own display name for that entity (the same `_name(state, world, id)` the CHARACTERS rows use) and text is the world's place text. The list of (entity id, place text) pairs is a world-only question: add it as a World method (see WORLD below) and call it.
2. `already_shown`: the beat texts the player has already read in this scene, word for word, oldest first.
   - Candidates: (a) the text of every realization of every pacing event (`state.package.pacing.events`) whose scene_id is the current scene and whose id is in `state.fired_event_ids`, each with claim id None; (b) for every committed knowledge item of the projection whose definition is available in the current scene, its `delivery_text` and the text of each of its `delivery_variants`, each with that item's claim id.
   - A candidate is listed only when some committed record (`outcome == "committed"`) of the current scene in `earlier` contains it verbatim (substring of `record.text`).
   - Order: by the first record that contains it (records in the order given), then by its position inside that record's text.
   - Omit a candidate that is a substring of another listed candidate (example: a reveal text that is part of a timed event's text). Omit exact duplicates.
   - Omit a candidate whose claim id is not None and is not among the listed `Known:` claim ids (the same rest rule as the `Known:` lines). A candidate with claim id None is not affected by that rule.
   - Omit a candidate that contains a blocked term (below).
   - Implement the selection as a pure function `shown_beat_texts(candidates: Sequence[ShownCandidate], record_texts: Sequence[str], *, blocked: Collection[str], listed_claim_ids: Collection[str]) -> list[str]`, where `ShownCandidate` is a frozen dataclass with exactly the named fields `text: str` and `claim_id: str | None`.
3. `not_known_yet`: the ScreenplayForm's lines, verbatim, in order. If any line contains a blocked term, raise `ValueError` whose message contains the exact term, for example `not known yet line contains a blocked term: 'numbers run in order'`.

BLOCKED TERMS: `blocked_terms_for_scene(package, scene_id) -> frozenset[str]` = `guarded_narration_terms(package.knowledge_indexes)` (from storygame.story_package.loader) plus every `leak_terms` entry of every knowledge item whose `available_in_scenes` contains scene_id, all casefolded with whitespace collapsed to single spaces. A text contains a term when, after the same casefold and whitespace collapse, the regex `(?<!\w)<escaped term>(?!\w)` matches (the loader's own rule in `_validate_narration_term_traps`). Put the match in one helper `contains_blocked(text, blocked) -> str | None` that returns the first matching term in sorted order, or None. The same check applies to standing_facts items: a standing fact containing a blocked term raises ValueError the same way.

BRIEFING LINES (exact text; a constant `BRIEFING_LINES: dict[str, tuple[str, ...]]` keyed by the payload key). Each group is sent only when its list is in the payload. Insert them into `payload["instructions"]` immediately BEFORE the line "Return only a JSON object that follows the reply format.", in the order standing_facts, already_shown, not_known_yet:
- standing_facts: "STANDING FACTS are true in this scene now. Use them as background."
- already_shown: "ALREADY SHOWN is what the player has already read. Do not tell it again." then "Do not retell it in other words."
- not_known_yet: "NOT KNOWN YET is what nobody here knows yet. Do not say it." then "Do not let any character guess it." then "If the player asks, the answer stays unclear."

RENDERING (storygame/runtime/draft_wire.py, `render_draft`): accept the three keys (add them to the allowed set). In the user text, inside SCENE:
- `standing_facts` renders as the line "STANDING FACTS:" followed by one line "- <item>" per item, placed after the "- Place:", "- Outline goal:", "- Pressure:" and "- Just shown:" lines and before the first "- Known:" line;
- `already_shown` renders as "ALREADY SHOWN:" then "- <item>" per item, placed right after the last "- Known:" line;
- `not_known_yet` renders as "NOT KNOWN YET:" then "- <item>" per item, right after ALREADY SHOWN (or where it would be);
- then the custody lines exactly as today. Use the existing `_value` for every item. Each must be a list of strings, else ValueError.
With none of the keys present, render_draft output is byte-identical to today.

WORLD (packages/worldkeeper/src/worldkeeper/model.py): add `World.placed_people(self, observer_id) -> tuple[tuple[str, str], ...]`: for each entry of `self.scene_view(observer_id)` in order whose entity is a character or a group and whose `self.place_text(entity_id)` is a non-empty string, the pair (entity_id, place text). Its test goes in the EXISTING file packages/worldkeeper/tests/test_scene_view.py (no shard row needed there):
- test_placed_people_lists_people_with_a_place_text_in_scene_view_order: build a small world (reuse that file's make_world pattern) with two characters in the observer's area, one with a placement text and one without, plus a thing with a placement text; assert the method returns exactly the one pair (character id, its text), that the thing is not listed, and that giving the second character a place text adds its pair in scene_view order.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_trial_request.py; add its row to tests/shard_durations.json with its measured seconds. Build real 1C states with the existing helper `storygame.runtime.step4_cues._prepare` and a group dict {"id": "t", "cue": "nudge_follow", "story": "continuity-initiative", "scene": "1C", "prelude": ["Watch the ramp."] * N, "expect_lines": [], "samples": 1, "commands": [{"id": "c", "text": COMMAND}]}; then run `run_draft_line(copy.deepcopy(state), COMMAND, model)` with NO line_index (each command on its own line), where `model` returns `storygame.runtime.step4_cues._final_reply(request, group)` and keeps the last non-review `request.payload`; render it with `render_draft`. Call A the request built outside the switch and B the one built inside `with screenplay_form(["The number under the hooded woman's hood."]):`. Read every expected story text from the compiled package (the 1C frame situation; the realization text of pacing events van_arrives_1c, crossing_signal_1c, ramp_closing_1c, transfer_window_1c), never retype it. Prefer one module-level cache of the prepared states so the file stays fast. Write the tests FIRST and see each fail on its assertion (not on an import error); say in your final message what the first failure was. Each test must run under 10 s.
- test_switch_off_leaves_the_request_unchanged: with N=2 and COMMAND "Give the hooded woman my watch.", A's payload has none of the keys standing_facts, already_shown, not_known_yet; A rendered equals the request built after leaving a `screenplay_form` block (the switch resets); and `SCREENPLAY_FORM.get()` is None after a block that raised an exception inside it.
- test_screenplay_request_is_todays_request_plus_only_the_new_lines: N=2, COMMAND "Give the hooded woman my watch.". B system lines with the 6 briefing lines removed == A system lines; in B system the 6 briefing lines are consecutive, in the order of BRIEFING_LINES, and the next line is "Return only a JSON object that follows the reply format.". B user lines with the three blocks removed (each heading line and its "- " item lines) == A user lines. B user contains, in this order and contiguous: "STANDING FACTS:", "- " + situation, "- hooded woman: at the top of the dock ramp, right behind the stumbling captive.", "- Kristin: crouched behind the water pallets."; the line right after that block starts with "- Known: ". ALREADY SHOWN is exactly ["- " + van_arrives_1c text] and comes right after the last "- Known:" line; NOT KNOWN YET is exactly ["- The number under the hooded woman's hood."] right after it; the next line is the first custody line of A.
- test_briefing_lines_are_sent_only_with_their_list: N=0, COMMAND "Look around the loading docks.": B has standing_facts == [situation] (no person has a place text yet) and not_known_yet, no already_shown key, and B's system holds the standing_facts and not_known_yet briefing lines but neither already_shown line; with `screenplay_form([])` and N=0 there is no not_known_yet key and no not_known_yet briefing line.
- test_screenplay_request_fits_the_limit_and_trims_nothing_extra: for N in (0, 2, 4) and COMMAND "Give the hooded woman my watch.": len(json.dumps(B payload)) <= REQUEST_LIMIT_BYTES and the last record's `request_trimmed` for B equals A's (both 0 today).
- test_screenplay_lines_never_carry_a_blocked_term: blocked_terms_for_scene(package, "1C") contains "numbers run in order" and "c-118-07"; contains_blocked("Whether the blanket numbers run in order.", blocked) == "numbers run in order"; contains_blocked("The number under the hooded woman's hood.", blocked) is None; building B inside `screenplay_form(["Whether the blanket numbers run in order."])` raises ValueError whose message contains "numbers run in order"; for N in (0, 2, 4) every item of B's three lists has contains_blocked(...) is None; and shown_beat_texts([ShownCandidate("It reads C-118-07.", None)], ["She looks. It reads C-118-07."], blocked=blocked, listed_claim_ids=()) == [].
- test_already_shown_follows_the_known_line_rest_rule: pure-function cases of shown_beat_texts with record_texts ["one. TWO. three.", "four FIVE"] and blocked=frozenset(): candidates TWO (claim "k1"), FIVE (None), "TWO. three" (None) and "seven" (None) with listed_claim_ids {"k1"} give ["TWO. three", "FIVE"] (TWO is dropped as part of a longer listed text; seven was never shown); the same with ShownCandidate("TWO", "k2") alone and listed_claim_ids {"k1"} gives []; ShownCandidate("TWO", "k1") alone gives ["TWO"]. Integration: with N=2, monkeypatch the projection so "k_sl_1c_b_r1" is rested (patch `KnowledgeProjector._rested_ids` to return ("k_sl_1c_b_r1",)): B's Known lines no longer include that claim's statement, and ALREADY SHOWN still equals [van_arrives_1c text] (a timed event has no claim).
- test_screenplay_request_carries_no_beat_text_before_it_is_shown: COMMAND "Watch the ramp.". N=1 (the turn-2 request, before the van): B user contains none of the four event texts nor "An engine growls". N=2: ALREADY SHOWN == [van text]; B user contains neither the crossing_signal_1c text nor the ramp_closing_1c text. N=4: ALREADY SHOWN == [van text, crossing_signal_1c text, ramp_closing_1c text] in that order, and B user does not contain the transfer_window_1c text. For N in (1, 2, 4) B user contains no `delivery_text` of a 1C knowledge item that is not committed in that state, and no "OPPORTUNITIES" earn line changed (A's and B's OPPORTUNITIES blocks are equal).
- test_standing_facts_come_from_the_world_turn_by_turn: N=0 → standing_facts == [situation]; N=2 → [situation, "hooded woman: at the top of the dock ramp, right behind the stumbling captive.", "Kristin: crouched behind the water pallets."]; and for N=2 the two person items equal `f"{name}: {text}."` built from `world.placed_people(protagonist)` (no person item is typed by hand in the module).
OLD TESTS: run `scripts/impact_scan.py` on the two files you change; update only a test that pins render_draft's allowed payload keys or the exact instruction list of a request built inside the switch. Do not change any other existing test.
Edit only: storygame/runtime/draft_screenplay.py (new), storygame/runtime/draft_request.py, storygame/runtime/draft_wire.py, packages/worldkeeper/src/worldkeeper/model.py, packages/worldkeeper/tests/test_scene_view.py, tests/test_screenplay_trial_request.py (new), tests/shard_durations.json, and an existing tests/test_draft_wire.py or tests/test_draft_request.py only for the pinned-key update named above. No story, plan, doc or other file.
''' + "\n" + pack(["storygame/runtime/draft_wire.py"], ["render_draft"]) + "\n" + impact(FILES, ["render_draft", "_build_draft_payload", "instruction_lines"])
names = [
    "test_switch_off_leaves_the_request_unchanged",
    "test_screenplay_request_is_todays_request_plus_only_the_new_lines",
    "test_briefing_lines_are_sent_only_with_their_list",
    "test_screenplay_request_fits_the_limit_and_trims_nothing_extra",
    "test_screenplay_lines_never_carry_a_blocked_term",
    "test_already_shown_follows_the_known_line_rest_rule",
    "test_screenplay_request_carries_no_beat_text_before_it_is_shown",
    "test_standing_facts_come_from_the_world_turn_by_turn",
]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden .plans docs || true)
[ -z "$bad" ] || { echo "no story, golden, plan or doc file may change: $bad"; exit 1; }
test -f storygame/runtime/draft_screenplay.py || { echo "storygame/runtime/draft_screenplay.py is missing"; exit 1; }
grep -q '"tests/test_screenplay_trial_request.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
if grep -n -i -E 'continuity|1C|kristin|brandon|michelle|hooded|pallet' storygame/runtime/draft_screenplay.py; then echo "draft_screenplay.py must be story-agnostic"; exit 1; fi
''' + HEAD_CODE_DUMP + DRY_SAME + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 120 $PY -m pytest -q -p no:cacheprovider -n 0 -rs packages/worldkeeper/tests/test_scene_view.py > $W/out/wk.log 2>&1 || { tail -30 $W/out/wk.log; exit 1; }
grep -q "test_placed_people_lists_people_with_a_place_text_in_scene_view_order" packages/worldkeeper/tests/test_scene_view.py || { echo "missing worldkeeper test"; exit 1; }
if grep -q -i "skipped" $W/out/wk.log; then tail -20 $W/out/wk.log; echo "a worldkeeper test was skipped"; exit 1; fi
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_trial_request.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
cat > $W/probe.py <<'EOF'
import copy
import json

from storygame.runtime.draft_request import REQUEST_LIMIT_BYTES
from storygame.runtime.draft_screenplay import SCREENPLAY_FORM, screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_cues import _final_reply, _prepare

NK = "The number under the hooded woman's hood."
LAST = "Return only a JSON object that follows the reply format."


def request(n, command, form):
    group = {"id": "p", "cue": "nudge_follow", "story": "continuity-initiative", "scene": "1C",
             "prelude": ["Watch the ramp."] * n, "expect_lines": [], "samples": 1,
             "commands": [{"id": "c", "text": command}]}
    state = _prepare(group, [])
    assert state is not None, "prepare failed"
    seen = {}

    def model(req):
        if req.kind != "review":
            seen["payload"] = req.payload
        return _final_reply(req, group)

    if form is None:
        run_draft_line(copy.deepcopy(state), command, model)
    else:
        with screenplay_form(form):
            run_draft_line(copy.deepcopy(state), command, model)
    assert SCREENPLAY_FORM.get() is None, "switch not reset"
    return state, seen["payload"]


state, a = request(2, "Give the hooded woman my watch.", None)
_, b = request(2, "Give the hooded woman my watch.", [NK])
frame = next(f for f in state.package.knowledge.scene_frames if f.scene_id == "1C")
van = next(e for e in state.package.pacing.events if e.id == "van_arrives_1c").realizations[0].text
assert not {"standing_facts", "already_shown", "not_known_yet"} & set(a), "switch-off payload changed"
assert b["standing_facts"] == [frame.situation, "hooded woman: at the top of the dock ramp, right behind the stumbling captive.", "Kristin: crouched behind the water pallets."], b["standing_facts"]
assert b["already_shown"] == [van], b.get("already_shown")
assert b["not_known_yet"] == [NK]
assert len(json.dumps(b)) <= REQUEST_LIMIT_BYTES
a_sys, a_user = render_draft(a)
b_sys, b_user = render_draft(b)
brief = ["STANDING FACTS are true in this scene now. Use them as background.",
         "ALREADY SHOWN is what the player has already read. Do not tell it again.",
         "Do not retell it in other words.",
         "NOT KNOWN YET is what nobody here knows yet. Do not say it.",
         "Do not let any character guess it.",
         "If the player asks, the answer stays unclear."]
bs = b_sys.split("\n")
i = bs.index(brief[0])
assert bs[i:i + 6] == brief and bs[i + 6] == LAST, bs[i:i + 7]
assert bs[:i] + bs[i + 6:] == a_sys.split("\n"), "system differs by more than the briefing lines"
bu = b_user.split("\n")
blocks = {"STANDING FACTS:": b["standing_facts"], "ALREADY SHOWN:": b["already_shown"], "NOT KNOWN YET:": b["not_known_yet"]}
kept = []
skip = 0
for line in bu:
    if skip:
        skip -= 1
        continue
    if line in blocks:
        start = bu.index(line)
        assert bu[start + 1:start + 1 + len(blocks[line])] == ["- " + item for item in blocks[line]], line
        skip = len(blocks[line])
        continue
    kept.append(line)
assert kept == a_user.split("\n"), "user text differs by more than the three blocks"
s = bu.index("STANDING FACTS:")
assert bu[s + 4].startswith("- Known: "), bu[s + 4]
k = max(j for j, line in enumerate(bu) if line.startswith("- Known: "))
assert bu[k + 1] == "ALREADY SHOWN:" and bu[k + 3] == "NOT KNOWN YET:", bu[k:k + 5]
_, early = request(1, "Watch the ramp.", [NK])
assert "already_shown" not in early and "An engine growls" not in render_draft(early)[1], "beat text before it was shown"
assert brief[1] not in render_draft(early)[0], "already-shown briefing sent without its list"
try:
    request(2, "Give the hooded woman my watch.", ["Whether the blanket numbers run in order."])
except ValueError as error:
    assert "numbers run in order" in str(error), error
else:
    raise AssertionError("a blocked NOT KNOWN YET line was accepted")
print("probe passed: switch off unchanged, B = A plus exactly the new lines, no early beat text, blocked line refused")
EOF
timeout 300 $PY $W/probe.py > $W/out/probe.log 2>&1 || { tail -30 $W/out/probe.log; echo "independent probe failed"; exit 1; }
tail -1 $W/out/probe.log
'''
allowed = ("^storygame/runtime/draft_screenplay\\.py$|^storygame/runtime/draft_request\\.py$|^storygame/runtime/draft_wire\\.py$"
           "|^packages/worldkeeper/src/worldkeeper/model\\.py$|^packages/worldkeeper/tests/test_scene_view\\.py$"
           "|^tests/test_screenplay_trial_request\\.py$|^tests/shard_durations\\.json$|^tests/test_draft_wire\\.py$|^tests/test_draft_request\\.py$")
write("sft1", manifest("sft1", SPEC, CHECK, allowed, "A trial-only screenplay switch, off by default, adds STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET with their briefing lines to the draft request; with it off every frozen request, the compiled package and sync_derived are byte-identical; with it on the request is today's plus only the new lines, under the size limit, with no blocked term and no beat text before it is shown.", names, 3600, 16))
