"""Ringer manifest: make the tests agree with U2 and U3 of the middle-act redesign."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

FILES_2C = [
    "tests/test_middle_act_u3.py",
    "tests/test_2c_paths_repro.py",
    "tests/test_audit_unbound_item.py",
    "tests/test_scene_relative_pacing.py",
    "tests/test_branch_report.py",
    "tests/test_cue_spent_reveal.py",
    "tests/test_report_telemetry.py",
    "tests/test_web_demo.py",
]
BODY_2C = """WHAT CHANGED (already committed under data/stories/continuity-initiative/): scene 2C got a new storylet SL-2C-I (reveal `sl_2c_i`, variants r1 and r2) built around a new fixed thing `transfer_stair_door` (alias "stair door"), three new facts `transfer_door_opened`, `transfer_door_forced`, `transfer_stairs_reached`, and two new bridges `bridge_2c_stairs_opened` and `bridge_2c_stairs_forced` that both commit `transfer_stairs_reached`. The exit `t_2c_3a` now also requires `transfer_stairs_reached`. The purge recovery bridge `bridge_2c_missed_window_recovery` and storylet `sl_2c_e` r1 now also commit `transfer_door_forced`. The item `route_clue` moved from the 2A item list to the 2C and 3A item lists. 2C now has one more turn, so the seeded snapshot entry turn index and the 2C storylet target turns shifted.
CURRENTLY FAILING and what to do (read each failure first and confirm the cause before editing; update expectations to the new, intended state only):
1. tests/test_middle_act_u3.py::test_u3_purge_recovery_forces_the_transfer_door is a bug in the new test: it matches `storylet.id.casefold() == "sl_2c_e"` but storylet ids look like "SL-2C-E". Fix the lookup so the test examines SL-2C-E and keeps its assertions.
2. tests/test_2c_paths_repro.py::test_2c_static_requires_establishes_and_bridges pins the exit triggers: add `transfer_stairs_reached` and the two new bridges to the pinned values.
3. tests/test_audit_unbound_item.py::test_real_package_finding_set_is_explicitly_pinned: the pinned findings set gained or lost entries because of `transfer_stair_door` / `route_clue`; read the actual diff and pin the new set.
4. tests/test_scene_relative_pacing.py::test_scene_windows_and_storylet_targets_leave_room_for_every_beat: 2C storylet targets should now be [1, 6, 6, 6, 6, 8, 13] (check the actual values in the failure, and that they are what the story source says).
5. tests/test_branch_report.py::test_real_incident_no_trace_line_names_only_later_scene_branches: the expected report line now lists `SL-2C-E` as well as `purge_window_2c`; update the expected text.
6. tests/test_cue_spent_reveal.py::test_old_and_new_real_cue_predicates_differ_only_for_spent_rows: the pinned set gains ('2C', 'SL-2C-I fired through k_sl_2c_i_r2', 'transfer_door_opened', True, False); add it.
7. tests/test_report_telemetry.py::test_derives_seeded_snapshot_entry_state: the seeded snapshot entry turn index is now 43, not 42, because 2C gained a turn; update the pin.
8. tests/test_web_demo.py::test_scripted_provider_uses_persisted_turn_index_and_rejects_request_selection: it fails with KeyError 'segments'; find out whether it depends on the same seeded entry turn index or on a scripted-provider fixture keyed to the old turn number, and update the fixture or pin to the new index. If the cause is NOT a pinned turn index, stop and report the real cause in your final message rather than guessing."""

FILES_3A = [
    "tests/test_middle_act_u2.py",
    "tests/test_3a_records_followup.py",
    "tests/test_handoff_typed_tiebreak.py",
    "tests/test_markdown_story_package.py",
    "tests/test_medical_records_alias.py",
    "tests/test_richer_3a.py",
    "tests/test_scene_commands_reach_reveals.py",
    "tests/test_speaker_text.py",
    "tests/test_sibling_reachability.py",
    "tests/test_late_scene_repro.py",
]
BODY_3A = """WHAT CHANGED (already committed under data/stories/continuity-initiative/): in scene 3A the experiment records are no longer moved to the medical level by fact `behavioral_experiments_known`; the optional records storylet SL-3A-E (reveal `sl_3a_e`, claim `k_sl_3a_e_r1`) is DELETED. The treatment room now has two fixed things `records_cabinet` and `records_transfer_slip` (both placed in `medical_level` by 3A); the cabinet is empty and the slip says the files went to the executive office. `detention_medical_records` is now placed by scene 3B in `executive_office` and has a new scoped alias "experiment records" (so it resolves only once it is in scope). `senior_official` is placed in `medical_level` in 3A (was under the captives). A new fact `official_believes` and a new storylet SL-3A-J (reveal `sl_3a_j`, variants r1 r2 r3, claims `k_sl_3a_j_r1..r3`) was added: the senior official believes the player after one of three proofs. SL-3A-D (the codes, reveal `sl_3a_d`) is now gated on `official_believes` instead of `behavioral_experiments_known`. Lines `medical_point_3a` and `friend_points_3a` no longer say where the experiment records wait; Josephine now says the surface gates need an authorization the official will not give her. SL-3A-B variants were rewritten around the treatment room (a conditioned captive and a looping script) and the empty cabinet. The `senior_official` speaker_text entries were removed from the SL-3A-A and SL-3A-B variants as part of that.
The tests in tests/test_3a_records_followup.py and tests/test_medical_records_alias.py and tests/test_late_scene_repro.py test the OLD records follow-up behaviour (records appear in the medical level after `behavioral_experiments_known`, SL-3A-E fires, and so on). Rewrite each so it checks the new intended behaviour with the same strength: the records are not reachable in 3A, the cabinet and slip are, "experiment records" resolves only where the records are in scope (executive office in 3B), and the retired storylet is gone. Where a test exists only to guard the removed SL-3A-E follow-up, replace its body with the equivalent guard on the new behaviour (do not delete the test function and do not skip it).
Other pinned tests: tests/test_markdown_story_package.py (placements for 3A and the 3C captives test, the reviewed authored-handoff candidate set, the scene heading and storylet list: add SL-3A-J, drop SL-3A-E, add the 2C storylet `SL-2C-I` and its claims), tests/test_richer_3a.py (3A reveal ids and dependencies), tests/test_speaker_text.py (exact speaker_text entries), tests/test_sibling_reachability.py (the table row for medical entry), tests/test_handoff_typed_tiebreak.py (the framed official now needs `official_believes` first, so the hand-off to "Ask the senior official about the gate codes." only appears after that fact; add the fact to the test state), tests/test_scene_commands_reach_reveals.py (the 3A `k_sl_3a_d_r1` command now needs `official_believes`; give the case the needed state or the command that gets it), tests/test_late_scene_repro.py (the characterised place and scoped-alias declarations list also gains 'token': 'route_clue' in 2C and the 3A records items).
tests/test_middle_act_u2.py::test_u2_josephine_problem_line_mentions_authorization_or_the_official reads the raw variant `text`, but the problem line is reached through `$lines.friend_points_3a`. Make the test also resolve `$lines.<name>` references from the scene's `lines:` block before looking for "authorization" or "official". Keep its other tests unchanged.
Read each failure first and confirm the cause before editing; update expectations to the new, intended state only. If a failure is not explained by the change above, report it in your final message instead of papering over it."""

manifest = {
    "run_name": "middle-act-u2u3-green",
    "workdir": c.WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.green_task("u3-green-2c", FILES_2C, BODY_2C), c.green_task("u2-green-3a", FILES_3A, BODY_3A, timeout_s=3000)],
}
Path(__file__).with_name("middle-act-u2u3-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
