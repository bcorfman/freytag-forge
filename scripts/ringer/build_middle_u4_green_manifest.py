"""Ringer manifest: make the tests agree with U4 of the middle-act redesign (2A gate rebuild)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

FILES = [
    "tests/test_candidate_matcher.py",
    "tests/test_2a_supervisor_impatience.py",
    "tests/test_speaker_presence.py",
    "tests/fixtures/scene_commands.json",
    "tests/test_scene_commands_reach_reveals.py",
    "tests/test_late_scene_repro.py",
    "tests/test_markdown_story_package.py",
    "tests/test_audit_unbound_item.py",
    "tests/test_scene_relative_pacing.py",
    "tests/test_report_telemetry.py",
    "tests/test_cue_spent_reveal.py",
    "tests/test_knowledge_projection.py",
    "tests/test_draft_web.py",
    "tests/test_middle_act_u4.py",
    "tests/test_middle_act_u5.py",
]
BODY = """WHAT CHANGED (already committed under data/stories/continuity-initiative/): scene 2A no longer has the two forged inspector badges (item `inspector_badges` is deleted). The player now gets in by talking the shift supervisor in (storylet SL-2A-C, claim `k_sl_2a_c_r5`, whose text was rewritten so the player names the fault in her own words and he signs them in on his own name, commits now also include `gate_talked_in`), or by taking a badge from a new character `pump_tech` (a county pump tech working alone by the pump shed; new things `tech_badge`, `pump_shed`, `pump_truck`, `side_gate`, `side_gate_reader`; new facts `gate_talked_in`, `badge_taken`, `tech_knocked_out`, `tech_hidden`, `tech_left_in_open`; new storylet SL-2A-I with claims `k_sl_2a_i_r1`..`r4`, a bridge `bridge_2a_badge_in` that commits `restricted_corridor_access`). SL-2A-E (`k_sl_2a_e_r1`) now talks about the reader, not forged badges. The alarm-log storylet SL-2A-F gained a rant line about the pumps.
CURRENTLY FAILING and what to do (read each failure first and confirm the cause before editing; update expectations to the new, intended state only):
1. tests/test_candidate_matcher.py::test_scene_2a_c_r5_delivery_text_points_to_the_supervisor_action pins the old r5 wording ("shift supervisor grants access"). Update it to the new r5 text: it must contain "signs them in on his own name" and "restricted infrastructure corridors" and the supervisor action (read the claim's compiled delivery text the way the test does).
2. tests/test_2a_supervisor_impatience.py (two tests, `test_supervisor_warning_fires_at_turn_three_once_and_not_again` and `test_quick_diagnosis_leaves_before_supervisor_warning`) fail with `assert (3 - 2) == 3`: the scene is now entered at turn 2 in the test, or the drive loop's commands no longer route to the same storylets. Find out which by reading the test and running it, then fix the TEST (its commands or its turn arithmetic) so it checks the same behaviour: the supervisor warning beat fires at the third scene turn once, and a quick diagnosis leaves before it. Do not change story files. Useful free probe: tests/scene_harness.py `authored_handoff(engine, state, command)` shows which claim a command reaches. The 2A manifold command still reaches `k_sl_2a_b_r1`; the talk-in command "Tell the supervisor the pressure is bleeding off the return line." reaches `k_sl_2a_c_r5` once `manifold_fault_found` is true.
3. tests/test_speaker_presence.py::test_continuity_initiative_presence_matrix: scene 2A now has the extra present character `pump_tech`, and one 2A row's theorist entry changed (check the diff in the failure: `{'theorist': False} != {'theorist': True}` may be a genuine 2A or 2B row, decide from the story source which is right; scene 2A participants now include pump_tech). Update the pinned matrix to the new facts, and say in your final message exactly which cells changed and why.
4. tests/fixtures/scene_commands.json and tests/test_scene_commands_reach_reveals.py: ADD cases that each reach their claim today (use turn_index 0): scene 2A, true_facts [] : 'Tell the pump tech the supervisor wants him at pump three.' -> k_sl_2a_i_r1; 'Ask the pump tech to read me the number on the pump.' -> k_sl_2a_i_r2; "Take the pump tech's badge." -> k_sl_2a_i_r2; 'Knock out the pump tech.' -> k_sl_2a_i_r4; 'Hide the pump tech in the shed.' -> k_sl_2a_i_r3; 'Look at the badge reader.' -> k_sl_2a_e_r1. Scene 2A, true_facts ['manifold_fault_found']: 'Tell the supervisor the pressure is bleeding off the return line.' -> k_sl_2a_c_r5. Another task edits the same fixture file for 3A and 2C cases at the same time; add ONLY the 2A cases above and keep every existing case, so the two edits merge cleanly (append your cases at the end of the array, one JSON object per line in the same style).
5. Pinned tests that also changed because of 2A (read each failure, update to the new intended state): tests/test_late_scene_repro.py (the characterised place and scoped-alias declarations gain the 2A things tech_badge 'badge', pump_shed 'shed', pump_truck 'pickup', and the character pump_tech aliases); tests/test_markdown_story_package.py::test_authored_handoff_candidates_are_exactly_the_reviewed_set (new 2A claims k_sl_2a_i_r1..r4); tests/test_scene_relative_pacing.py (2A now has one more storylet target; read the real window values from the source); tests/test_report_telemetry.py::test_derives_seeded_snapshot_entry_state (the pinned seeded snapshot entry turn index is 42 again after the 2A/2C changes; check the value and pin it); tests/test_cue_spent_reveal.py (check the failure; a new 2A row for badge_taken is possible); tests/test_audit_unbound_item.py (should pass now; if it fails read why); tests/test_knowledge_projection.py::test_3a_reunited_statements_project_together_and_shrink_the_scene_prompt: the senior official's lines were removed from the 3A reunion, so the authored line count is 4, not 6; update the count and any pinned expectation that follows from it; tests/test_draft_web.py::test_staging_ending_shows_marker returns 500 with 'fake model called after the case entries': find out whether the scripted narration now trips a guarded term (the new stair door, side gate, pump things) or the case list is pinned to old turns, then fix the test's scripted text the way tests/test_web_demo.py was fixed (neutral wording), and report the cause. tests/test_middle_act_u4.py: keep every test, fix only bugs in the tests themselves.
6. NEW FILE tests/test_middle_act_u5.py (complete and useful coverage of U5, structural like tests/test_middle_act_u3.py): scene 2B has beats `tech_found_open_2b` (at_turn 1, when tech_left_in_open) and `tech_found_hidden_2b` (at_turn 3, when tech_hidden), both set `tech_found` and have verbatim say text; the fact `tech_found` exists in 2B; scene 2C `entry_additions` has an entry whose condition is `tech_found` and whose text mentions the side gate. These pass today.
If a failure is not explained by the change above, report it in your final message instead of papering over it."""

manifest = {
    "run_name": "middle-act-u4-green",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.green_task("u4-green-2a", FILES, BODY, timeout_s=2700)],
}
Path(__file__).with_name("middle-act-u4-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
