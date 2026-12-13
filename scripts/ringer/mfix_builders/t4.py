from common import *
SPEC = r'''TASK (M6 pressure, owner-approved design: .plans/new-game-plan/step4-m-fixes-design.md section 1, read it first). The model is no longer asked to make a person act; the game appends a short written act after the model's reply. Study first: storygame/runtime/draft_cues.py (choose_cue, cue_lines), draft_cue_wiring.py (build_draft_cue), draft_record.py, draft_judge.py / draft_pending.py / draft_nudge.py (how a nudge line or reveal text is appended to the published text), and how the scene field `wants` is declared, validated, compiled and loaded (grep `wants` in storygame/story_source/, storygame/story_package/, docs/markdown-story-authoring); the closing change just merged is the pattern to copy: see `pending_closing_cue`, `closing_line` and `with_closing_line` in storygame/runtime/draft_threads.py, how `_record_commit` in draft_judge.py and the continue path in draft_pending.py append that line after `apply_thread_effects`, and tests/test_draft_closing_cue.py for how its tests are built.

1. NOT SENT. The pressure cue is still chosen and recorded on the turn's record (kind "pressure", entity_id the person, or None for the clock), so its timer logic (`_pressure_due`, resets) is unchanged. But `cue_lines` for kind "pressure" returns no lines: delete the sentences "Make one person or the clock act now.", "This time use {name}.", "This time use the clock.", "What {name} wants: ...", and "What presses now: ..." from the request (and the `wants` / `pressure` arguments only they used).

2. SCENE FIELD. New optional scene field `pressure_moments`: a mapping from a character id (like `wants`) or the word `clock` to a list of story-text lines. Declare, validate (a key must be a character id or `clock`; each line a non-empty string), compile, load and document it like `wants`; `$name` variables resolve like other scene text.

3. APPENDING. After the model's reply for a turn whose recorded cue is pressure is judged and accepted, append the next unused written line for the cue's entity, separated like the nudge line is. The n-th time a pressure cue names an entity in a scene, it shows that entity's n-th line (count from earlier records, so a line never shows twice). If that entity's list is used up or the entity has none, use the `clock` list the same way. If neither has an unused line, no pressure cue is chosen that turn (treat as not due). HOLD RULE: when the turn also grants a discovery, fires a timed beat or shows a nudge, append nothing, and the cue does NOT count as sent (the timer is not reset), so it comes due again on the next quiet turn. At most one appended line besides a reveal. Shown lines change no world state.

4. STORY (story CLI only, then entry snapshots). Set `pressure_moments` on these scenes (verify each character id in the catalog; keys use ids, lines use the `$` variables exactly as written here):
 - 2B: shift_supervisor: ["Two aisles over, the shift supervisor reads a badge number aloud and waits. Nobody answers. He marks his clipboard and turns into the next row, toward them.", "The shift supervisor stops at the end of the aisle and counts the terminals in use under his breath. He frowns at the number and starts over."]; theorist: ["$theorist hooks a chair out of the aisle with his foot so nothing will scrape if they have to move. \"Two minutes,\" he whispers. \"Then we go, with it or without it.\""]; clock: ["Somewhere behind the terminals a door bangs shut. The audit has reached the next row."]
 - 2C: executive: ["$executive glances at the guard at the far end and lowers her voice. \"I can keep them looking at me for one more minute. After that, you are on your own.\""]; theorist: ["$theorist steps between $player and the nearer guard, close enough to hide her hands from him."]; clock: ["A guard's radio crackles at the far end of the corridor. He listens, then starts walking toward them."]
 - 1A: clock: ["A siren swells on the next street, then cuts off short, much closer than it should be.", "Tires slow outside the house. A car door shuts, and then another."]
 If a character id differs from these names (for example the supervisor), use the real id and say so in your final message.

5. M6 requests and tests: the pressure groups of M6 (M6-pressure-ci-2B, 2C) lose their pressure sentences; update storygame/runtime/step4_cues.py and the Step 4 tests that expect pressure lines in those requests (for example `test_frozen_m6_and_m7_reach_every_line`) so they expect none and do not count a missing pressure line as a setup failure. Do not delete storygame/runtime/step4_cue_move.py or its test unless its own tests fail because of this change; if they do, delete both and add a row to docs/retired-code.md. Do not edit .plans/new-game-plan/step4-run/cases*.json.

NEW TESTS (exact names; existing test files; fake model replies only). Each test must assert every item listed, with the literal expected text, so that breaking any one of them fails a test:
- test_pressure_cue_sends_no_line_to_the_model: the pressure cue is recorded on the record (kind, entity_id) AND none of the five old sentences is in any request instruction.
- test_pressure_moment_is_appended_once_and_in_order: the published text of the first pressure turn is the model's prose + a blank line + the entity's FIRST line (literal, exact separator "\n\n"); the second pressure turn for the same entity ends with its SECOND line; a third turn with no lines left for that entity ends with the first clock line; and the record text equals the published text.
- test_pressure_moment_falls_back_to_the_clock_list: an entity with no list gets the first `clock` line; and when neither list has an unused line, no pressure cue is recorded.
- test_pressure_moment_is_held_on_a_reveal_turn: on a turn that grants a discovery, the nudge or a beat, the published text has NO pressure line and the cue is not counted as sent (the next quiet turn still shows the first line).
- test_pressure_timer_resets_when_a_moment_is_shown: after a moment is shown the next pressure cue is not due until the quiet bound has passed again (assert the turn it becomes due, by number).
- test_scene_pressure_moments_load_for_2b_2c_and_1a: the loaded package has the exact keys and line counts given in item 4 for 2B, 2C and 1A, resolved `$` names, and a bad key (not a character id or clock) or an empty string is refused by the validator.

''' + REFREEZE_SPEC
CHECK = r'''grep -q "pressure_moments" data/stories/continuity-initiative/source/scenes/2B.yaml data/stories/continuity-initiative/source/scenes/2C.yaml data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "pressure_moments missing from a scene"; exit 1; }
grep -rq --include="*.py" "act now" storygame/runtime && { echo "the pressure sentence is still in the code"; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { tail -20 $W/out/fmt.log; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { tail -20 $W/out/names.log; exit 1; }
before=$(git status --porcelain; git diff | md5sum)
.venv/bin/python -m storygame.runtime.entry_snapshots write > $W/out/snap.log 2>&1 || { tail -20 $W/out/snap.log; exit 1; }
after=$(git status --porcelain; git diff | md5sum)
[ "$before" = "$after" ] || { echo "entry snapshots were not rewritten after the story edits"; exit 1; }
python3 - <<'E'
import json
rows=[json.loads(l) for l in open(".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl")]
bad=[r["case"] for r in rows if "act now" in (r["system"]+r["user"]) or "What presses now" in r["user"]]
assert not bad, bad
E
''' + DRY_FROZEN
names=["test_pressure_cue_sends_no_line_to_the_model","test_pressure_moment_is_appended_once_and_in_order","test_pressure_moment_falls_back_to_the_clock_list","test_pressure_moment_is_held_on_a_reveal_turn","test_pressure_timer_resets_when_a_moment_is_shown","test_scene_pressure_moments_load_for_2b_2c_and_1a"]
allowed="^storygame/|^tests/|^data/stories/continuity-initiative/|^docs/|^\\.plans/new-game-plan/step4-run/dry/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^\\.plans/qualification/coverage-ledger\\.md$"
m = manifest("t4", SPEC, CHECK, allowed, "The pressure cue is no longer sent to the model, a written act is appended once and in order, held on a reveal turn, all new tests pass and the frozen requests are rebuilt.", names, 4200)
write("t4", m)
