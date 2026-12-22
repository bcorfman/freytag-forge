"""Ringer manifest: update old tests to the 3A authorization item and the 3B no-dead-end redesign (owner, 2026-12-21)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

CHANGE = """THE STORY CHANGE (already applied to data/stories/continuity-initiative; do NOT edit anything under data/ or storygame/ or scripts/):
- 3A: catalog item `override_codes` is now named "one-use authorization" with aliases "emergency override codes", "override codes" and scoped aliases "authorization", "gate authorization", "emergency gate authorization". Catalog item `secret_channel` gained the scoped alias "radio"; `detention_medical_records` gained "records", "signed records", "treatment files"; place `executive_office` gained "office".
- 2A: fact `badge_taken` now has on_assert moving `tech_badge` to the player; catalog `tech_badge.owner` is `pump_tech`.
- 3B: the inspection console, the access panel and the intercom are gone. New fixed items: `relief_valves`, `corridor_diagnostics_box`, `executive_screen`; new item `marked_site_list`. 3B turns are min 10, nudge 11, handoff 15. The beats `destruction_3b` and `relay_drop_3b` are gone. The beat ladder is: friend_valve_look_3b 2, theorist_login_offer_3b 3, theorist_login_used_3b 4, office_cue_3b 5, records_chime_3b 6, relay_aftermath_radio_3b 6, relay_aftermath_water_3b 7, bargain_fallback_3b 7, relay_power_3b 8, charles_speaks_3b 9, relay_cost_3b 9 (text-less, sets `theorist_hurt_at_relay` only while the relay is closed), theorist_goes_3b 10 (opens the relay, with its own text). SL-3B-A now has four decoy variants r1 to r4 (relief valves, radio, the theorist's old login, the diagnostics box). A neutral staller now leaves 3B at its tenth turn through the ladder alone.
- The engine offers at most 4 reveal candidates per turn, ranked by how well the player's command matches them; the four SL-3B-A decoys rank first for a vague command such as "Search my room." or "Act on the strongest available lead.", so a test that wants to select another 3B reveal must type a command that names its subject (for example "Hand the records to my friend." for k_sl_3b_b_r1, "Answer the executive screen." for k_sl_3b_d_r1, "Let the theorist open the relay chamber door." for k_sl_3b_c_r1, "Go to the office." for k_sl_3b_e_r1). Player input is imperative first-person commands.
- The ladder sets facts by itself on a schedule, so a reveal whose commits are already set (for example SL-3B-E once `office_cue_3b` fired at turn 5) is no longer selectable later. That is intended.
Run tests with the flag --run-in-flux whenever a file you own uses a marked slow or in-flux test (the check does)."""

COMMON_RULES = """Update each failing test to the new intended behaviour, keeping its purpose and the strength of its assertions. A pinned set or snapshot is updated to the new exact value, never loosened. Read each failing test and the story source before editing; if a failure looks like a real story fault (not an outdated expectation), do NOT hide it: stop editing that test and say so in a final line starting with STORY-FAULT:."""

G1_BODY = CHANGE + "\n\n" + COMMON_RULES + """

Failing tests you own (run them first to see the failures):
- tests/test_world_model.py::test_shipped_package_declares_expected_world_effects: the set of facts with world effects gained `badge_taken` (2A badge move). Add it.
- tests/test_audit_unbound_item.py::test_real_package_finding_set_is_explicitly_pinned: new known pairs appeared because items now carry the names the delivery text uses: ('k_sl_3a_a_r1','override_codes'), ('k_sl_3a_a_r2','override_codes'), ('k_sl_3a_c_r2','override_codes'), ('k_sl_3a_j_r3','secret_channel'), ('k_sl_3b_b_r1','detention_medical_records'), ('k_sl_3b_e_r1','detention_medical_records'), ('k_sl_3b_e_r1','marked_site_list'), ('k_sl_3c_c_r1','override_codes'), ('k_sl_3c_c_r2','override_codes'). Add exactly these to the pinned set, in the file's existing style. Do not add anything else.
- tests/test_markdown_story_package.py::test_authored_handoff_candidates_are_exactly_the_reviewed_set: `k_sl_3b_a_r3` and `k_sl_3b_a_r4` are new reviewed candidates (the new SL-3B-A decoy variants, like r1 and r2). Add them.
- tests/test_draft_denied_discovery.py::test_no_condition_asks_for_what_the_reply_cannot_show: the earn condition of k_sl_3b_d_r1 is now exactly "answers or listens to Charles, or hears his remote voice" (read the compiled value the way the neighbouring lines read theirs, and keep the assertion an exact equality)."""

G2_BODY = CHANGE + "\n\n" + COMMON_RULES + """

Failing tests you own (run them first to see the failures):
- tests/test_late_scene_repro.py: `test_late_scene_place_and_scoped_alias_declarations_are_characterized` (the scoped-alias map gained 'authorization', 'gate authorization', 'emergency gate authorization' -> override_codes and 'radio' -> secret_channel; update the expected map exactly) and `test_corridor_place_names_remain_guarded_before_access[3B]`: 3B no longer places anything in the infrastructure corridors, so the singular "infrastructure corridor" is no longer nameable in 3B. Keep the 2A case as is; for 3B assert that BOTH the singular and the plural are rejected before access (keep the assertion strong), also fix any other line in that file (look near lines 71, 213, 351, 532, 556) that still expects the old 3B console or panel.
- tests/test_guard_vocabulary.py::test_infrastructure_corridor_requires_earned_access[3B]: same reason; restructure so 2A keeps its current assertions and 3B asserts both forms are rejected.
- tests/test_middle_act_costs.py: `test_3b_relay_drop_is_a_verbatim_theorist_cost_after_power_failure` must describe the new ladder: `theorist_goes_3b` fires after `relay_power_3b`, has only verbatim say entries, its text names the theorist and the relay chamber, and the text-less beat `relay_cost_3b` is guarded by `relay_open: false` and sets `theorist_hurt_at_relay`. Also check every other test in the file passes (the file's class-guard test for SL-3B-D now passes; do not touch CLASS_GUARD_WORDS).
- tests/test_storylet_expiry.py::test_resolution_scene_stages_cues_but_not_deadline_escalation: it jumps a 3B state straight to turn 15, where the whole ladder fires at once and leaves nothing missing, so no handoff is staged. Keep the test's purpose (a resolution-phase scene stages cues but not deadline escalation) by marking every 3B pacing beat id as already fired in the starting state (`state.fired_event_ids.update(...)` over the scene's beat ids read from the package) so nothing is satisfied by the ladder; assert as before.
- tests/test_evidence_penalty.py::test_earned_delivery_leaves_its_evidence_gap_unset[3B-detention_locations_secured-human_security_control-k_sl_3b_b_r1]: the test sends the vague command "Search my room." for every case, which no longer ranks k_sl_3b_b_r1 among the 4 candidates. Give the parametrized cases a command per case (a small mapping, default "Search my room."), using "Hand the records to my friend." for k_sl_3b_b_r1. Keep every other case's behaviour identical.""" 

G3_BODY = CHANGE + "\n\n" + COMMON_RULES + """

Failing tests you own (run them with --run-in-flux first):
- tests/test_canon_journey.py: `test_clocked_canon_journey_reaches_the_resolution_scene` and `test_unclocked_canon_journey_fits_the_authored_budget`. The scripted unclocked journey (UNCLOCKED_JOURNEY, and the clocked list derived from it) plays 3A, then five None stall turns, then k_sl_3b_a_r1, k_sl_3b_e_r1, k_sl_3b_b_r1, k_sl_3b_d_r1, k_sl_3b_c_r1. With the new ladder those five stalls fire the office cue at turn 5, which sets what SL-3B-E commits, so E is no longer selectable and the journey fails. Re-script the 3B part so it stays a valid canon path: play k_sl_3b_a_r1, k_sl_3b_e_r1, k_sl_3b_b_r1, k_sl_3b_d_r1 on 3B turns 1 to 4, then five None stall turns (turns 5 to 9), then k_sl_3b_c_r1 on turn 10, which exits to 3C. Keep every 3A and 3C step and the later turn counts consistent (the unclocked budget test and the clocked one must still pass and keep their strength; update any exact turn total or budget number they pin to the new exact value after you have verified it by running). Add a command per selection to JOURNEY_COMMANDS in that file so the selection ranks first: k_sl_3b_a_r1 "Open the relief valves.", k_sl_3b_e_r1 "Go to the office.", k_sl_3b_b_r1 "Hand the records to my friend.", k_sl_3b_d_r1 "Answer the executive screen.", k_sl_3b_c_r1 "Let the theorist open the relay chamber door." Also replace the clocked test's assertion that the removed beat `destruction_3b` fired with the equivalent new beat: `charles_speaks_3b` (check that it fires on that path; if the path decides otherwise, assert the nearest real beat and explain in the final line).
- tests/test_three_c_prefix.py: the fixture builds the 3C prefix from UNCLOCKED_JOURNEY imported from tests/test_canon_journey.py through scripts/ringer/stage7/three_c_prefix.py (which already has the 3B commands added; do NOT edit that script). After you fix the journey, update this file's expectations (for example the committed reveal ids, prefix length, turn counts) to the new exact values, verified by running. Both files must pass under --run-in-flux."""

manifest = {
    "run_name": "3b-fix-green",
    "workdir": c.WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [
        c.green_task(
            "pins-green",
            ["tests/test_world_model.py", "tests/test_audit_unbound_item.py", "tests/test_markdown_story_package.py", "tests/test_draft_denied_discovery.py"],
            G1_BODY,
            timeout_s=1800,
        ),
        c.green_task(
            "behaviour-green",
            [
                "tests/test_late_scene_repro.py",
                "tests/test_guard_vocabulary.py",
                "tests/test_middle_act_costs.py",
                "tests/test_storylet_expiry.py",
                "tests/test_evidence_penalty.py",
            ],
            G2_BODY,
            timeout_s=2400,
            flags="--run-in-flux",
        ),
        c.green_task(
            "journey-green",
            ["tests/test_canon_journey.py", "tests/test_three_c_prefix.py"],
            G3_BODY,
            timeout_s=2400,
            flags="--run-in-flux",
        ),
    ],
}
Path(__file__).with_name("3b-fix-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
