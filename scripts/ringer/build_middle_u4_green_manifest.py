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
]
BODY = """WHAT CHANGED (already committed under data/stories/continuity-initiative/): scene 2A no longer has the two forged inspector badges (item `inspector_badges` is deleted). The player now gets in by talking the shift supervisor in (storylet SL-2A-C, claim `k_sl_2a_c_r5`, whose text was rewritten so the player names the fault in her own words and he signs them in under his own badge, commits now also include `gate_talked_in`), or by taking a badge from a new character `pump_tech` (a county pump tech working alone by the pump shed; new things `tech_badge`, `pump_shed`, `pump_truck`, `side_gate`, `side_gate_reader`; new facts `gate_talked_in`, `badge_taken`, `tech_knocked_out`, `tech_hidden`, `tech_left_in_open`; new storylet SL-2A-I with claims `k_sl_2a_i_r1`..`r4`, a bridge `bridge_2a_badge_in` that commits `restricted_corridor_access`). SL-2A-E (`k_sl_2a_e_r1`) now talks about the reader, not forged badges. The alarm-log storylet SL-2A-F gained a rant line about the pumps.
CURRENTLY FAILING and what to do (read each failure first and confirm the cause before editing; update expectations to the new, intended state only):
1. tests/test_candidate_matcher.py::test_scene_2a_c_r5_delivery_text_points_to_the_supervisor_action pins the old r5 wording ("shift supervisor grants access"). Update it to the new r5 text: it must contain "signs them in under his own badge" and "restricted infrastructure corridors" and the supervisor action (read the claim's compiled delivery text the way the test does).
2. tests/test_2a_supervisor_impatience.py (two tests, `test_supervisor_warning_fires_at_turn_three_once_and_not_again` and `test_quick_diagnosis_leaves_before_supervisor_warning`) fail with `assert (3 - 2) == 3`: the scene is now entered at turn 2 in the test, or the drive loop's commands no longer route to the same storylets. Find out which by reading the test and running it, then fix the TEST (its commands or its turn arithmetic) so it checks the same behaviour: the supervisor warning beat fires at the third scene turn once, and a quick diagnosis leaves before it. Do not change story files. Useful free probe: tests/scene_harness.py `authored_handoff(engine, state, command)` shows which claim a command reaches. The 2A manifold command still reaches `k_sl_2a_b_r1`; the talk-in command "Tell the supervisor the pressure is bleeding off the return line." reaches `k_sl_2a_c_r5` once `manifold_fault_found` is true.
3. tests/test_speaker_presence.py::test_continuity_initiative_presence_matrix: scene 2A now has the extra present character `pump_tech`, and one 2A row's theorist entry changed (check the diff in the failure: `{'theorist': False} != {'theorist': True}` may be a genuine 2A or 2B row, decide from the story source which is right; scene 2A participants now include pump_tech). Update the pinned matrix to the new facts, and say in your final message exactly which cells changed and why.
4. tests/fixtures/scene_commands.json and tests/test_scene_commands_reach_reveals.py: ADD cases that each reach their claim today (use turn_index 0): scene 2A, true_facts [] : 'Tell the pump tech the supervisor wants him at pump three.' -> k_sl_2a_i_r1; 'Ask the pump tech to read me the number on the pump.' -> k_sl_2a_i_r2; "Take the pump tech's badge." -> k_sl_2a_i_r2; 'Knock out the pump tech.' -> k_sl_2a_i_r4; 'Hide the pump tech in the shed.' -> k_sl_2a_i_r3; 'Look at the badge reader.' -> k_sl_2a_e_r1. Scene 2A, true_facts ['manifold_fault_found']: 'Tell the supervisor the pressure is bleeding off the return line.' -> k_sl_2a_c_r5. Another task edits the same fixture file for 3A and 2C cases at the same time; add ONLY the 2A cases above and keep every existing case, so the two edits merge cleanly (append your cases at the end of the array, one JSON object per line in the same style).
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
