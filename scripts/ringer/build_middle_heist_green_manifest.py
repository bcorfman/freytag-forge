"""Ringer manifests: make the tests agree with the 2B heist, 2C case dilemma and act-3 case (middle-act redesign)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

CHANGE = """WHAT CHANGED (already committed under data/stories/continuity-initiative/; read the source yaml to confirm every claim before relying on it):
- Scene 2B is now a heist in an audit office. Items removed: archive_terminals, author_record, transfer_queue, medical_terminal, broadcast_uplink, monitor_light, and later evidence_backup, phase_file, finale_evidence_package. The one carried MacGuffin item `copied_secret_system_files` is renamed `evidence_case` (a steel data case; fact `player_file_read` is renamed `case_taken`; the case starts chained on the new fixed `audit_desk`). New 2B items: audit_desk, binder_cart, sweep_reader, audit_photo, case_plate, decoy_case (placed on the theorist in 2C), new character audit_clerk (named "Night clerk"). 2B storylets: SL-2B-A The Chained Case (variants r1 fake radio call, r2 tip the binder cart, r3 badge past the reader), SL-2B-B The Plate (r4, r5), SL-2B-C The Note, SL-2B-D recovery (commits case_taken and sweep_let_them_walk), SL-2B-E The Reader (needs badge_taken). SL-2B-F and SL-2B-G are DELETED. Facts held_transfers_seen and ticket_header_matched are gone. New 2B beat decision_case_2b (turn 2, sets case_options_seen). Several 2B delivery lines are rewritten (theorist_name_kept/erased, file_retained_2b, plate_gap_2b ...).
- Scene 2C is now a dilemma about the case. Facts removed: uplink_eye_seen, committed_to_transmit, committed_to_rescue, evidence_not_transmitted, evidence_ready_to_transmit. New facts: case_kept, case_handed_over (moves evidence_case to the executive), case_swapped, executive_expects_decoy, carts_gone, route_plan_ready, case_options_seen_2c. SL-2C-D now has exactly three variants: r3 refuse (case_kept), r4 hand over (case_handed_over), r5 swap (case_swapped); each commits route_plan_ready. SL-2C-G is "The Cart Captives"; SL-2C-H is DELETED. bridge_2c_combined_plan requires route_plan_ready. New 2C beat decision_case_2c (turn 2).
- Scene 2A: SL-2A-F (fact alarm_log_read, unchanged id) is now asking the shift supervisor how often the cooling alarm fires.
- Act 3: 3A placements no longer re-place evidence_case; SL-3A-J r1 needs case_handed_over false and shows the case; SL-3A-B r1 earn_when changed. 3B gains fact case_recovered; SL-3B-B r1/r2 gain a text_when for case_handed_over; SL-3B-A (relief valves) and SL-3B-D (intercom) were reworded. 3C: new fixed item broadcast_mast; fact evidence_backup_secured is renamed case_secured (moves evidence_case to the player); SL-3C-A/B/E reworded around plugging the case into the mast and keeping it from the executive; the ending gains lines for carts_gone and case_handed_over.
The word `$evidence_case.noun` resolves to "data case". `$author_record.noun` and `$evidence_backup.noun` no longer exist as story variables: tests that need those words must use `$evidence_case.noun` or plain text, and tests that pinned the removed ids/facts/storylets must pin their replacements.
"""

GENERAL = """HOW TO WORK: for each owned file run it, read each failure, confirm from the story source (and `git log -p` of the last two commits if needed) that the cause is the intended change above, and update the test to the new intended state. A test that only exists for a retired mechanic (it asserts something about a removed thing) may be rewritten to assert the equivalent property of the replacement; if there is no replacement, rewrite it to a still-useful guard on the new content. Never delete a test, weaken an assertion, or skip. If a failure is NOT explained by the change, or is a real story bug, do not paper over it: leave that one test failing is not allowed by the check, so instead describe it in your final message and make the smallest honest expectation change only if the story is right; otherwise stop and report.
Tests that drive full journeys with scripted commands (canon journey, recovery, ledger guards) must use commands that really route in the new 2B/2C (see the heist test file tests/test_middle_act_heist.py and tests/fixtures/scene_commands.json for commands that reach each storylet).
"""

# Each group owns disjoint files.
GROUPS = {
    "heist-green-words": (
        ["tests/story_words.py", "tests/test_narration_place_names.py"],
        "tests/story_words.py (and tests/test_narration_place_names.py, which uses it and currently fails): FROZEN_WORDS maps 'build record' to $author_record.noun and 'data case' to $evidence_backup.noun, both gone. Map 'data case' to $evidence_case.noun and drop the 'build record' entry (check with grep that nothing in tests/ still depends on it; if a frozen fixture needs that phrase, leave it literal).",
    ),
    "heist-green-2b": (
        [
            "tests/test_middle_act_heist.py",
            "tests/test_2b_delivery_repeat.py",
            "tests/test_copied_files_pilot.py",
            "tests/test_evidence_penalty.py",
            "tests/test_draft_finale_evidence.py",
            "tests/test_draft_guard_pins.py",
            "tests/test_draft_guard_new.py",
            "tests/test_draft_cues.py",
            "tests/test_draft_pressure.py",
            "tests/test_draft_held_use.py",
            "tests/test_draft_denied_discovery.py",
            "tests/test_scene_wants.py",
            "tests/test_medical_records_alias.py",
        ],
        "tests/test_middle_act_heist.py::test_2b_cart_tags_storylet_drops_transfer_read_requirement has a bug in the NEW test: it routes through SL-2B-G while another test requires SL-2B-G to be absent. Retarget it to the 2C cart-captives storylet SL-2C-G (it must no longer require a transfer read). Also make sure tests/shard_durations.json has an entry for tests/test_middle_act_heist.py (run `python scripts/regen_shard_durations.py --missing` if it exists, else add the entry by hand with the measured seconds, rounded up, beside the others). tests/test_scene_wants.py::test_scene_pressure_moments_load_for_2b_2c_and_1a pins the old 2B pressure moments: pin the new ones from the 2B source. test_draft_cues pins the old 2A supervisor pressure line (the supervisor now runs a handheld reader along the shelving); the 2A pressure moment text in the source is right.",
    ),
    "heist-green-2c": (
        [
            "tests/test_richer_2c.py",
            "tests/test_2c_probe_fixes.py",
            "tests/test_2c_paths_repro.py",
            "tests/test_2c_assess_verbs.py",
            "tests/test_2c_ledger_guard.py",
            "tests/test_incident_loader.py",
            "tests/test_resolution_cascade.py",
            "tests/test_recovery_after_choice.py",
            "tests/test_raw_language_corpus.py",
        ],
        "In 2C the choice storylet SL-2C-D variants are r3/r4/r5 now (old r1/r2/r3/r4 pins must move to the new variants and their facts); `monitor_light` and the uplink no longer exist. The incident i_2c now has outcomes r3, r4, r5 (read the incident in 2C.yaml). 'Tell Rebecca my answer to her offer.' style commands should map to the right new variant given the true facts; read tests/fixtures/scene_commands.json and the heist test for working commands.",
    ),
    "heist-green-act3": (
        [
            "tests/test_3c_cue_chain.py",
            "tests/test_3c_finale_journey.py",
            "tests/test_three_c_prefix.py",
            "scripts/ringer/stage7/three_c_prefix.py",
            "tests/test_richer_3a.py",
            "tests/test_spine_expected_reveals.py",
            "tests/test_spine_prompt_names.py",
            "tests/test_canon_journey.py",
            "tests/test_game_path_journeys.py",
        ],
        "tests/test_canon_journey.py is marked story_in_flux: run it with --run-in-flux. The canon journey and the 3C prefix builder script (scripts/ringer/stage7/three_c_prefix.py, whose journey constants must be rewritten with commands that route in the new 2B and 2C: take the case from the audit desk by one of the three ways, then in 2C refuse, hand over or swap) must still reach the 3C resolution within the authored turn budget. `evidence_backup_secured` is now `case_secured`; 3C no longer has evidence_backup or finale_evidence_package items.",
    ),
    "heist-green-match": (
        [
            "tests/fixtures/scene_commands.json",
            "tests/test_scene_commands_reach_reveals.py",
            "tests/test_candidate_matcher.py",
            "tests/test_markdown_story_package.py",
            "tests/test_late_scene_repro.py",
            "tests/test_speaker_presence.py",
            "tests/test_voiceable_knowledge.py",
            "tests/test_world_model.py",
            "tests/test_audit_unbound_item.py",
            "tests/test_audit_budget_branches.py",
            "tests/test_knowledge_projection.py",
            "tests/test_idle_scenes.py",
        ],
        "Command fixtures reference removed claims (SL-2B-F/G, old SL-2C-D variants, 3C evidence_backup); replace each with a command that reaches the new claim today (use turn_index 0 and true_facts the way neighbouring cases do; a free probe is `tests.scene_harness.scene_engine(...)` plus `authored_handoff`). ADD cases for the new claims: 2B k_sl_2b_a_r1/r2/r3, SL-2B-B, SL-2B-C, SL-2B-E, 2C k_sl_2c_d_r3/r4/r5, SL-2C-G cart captives. The pinned characterised-name and alias lists, speaker presence matrix (2B gains audit_clerk), voiceable knowledge ids and audit_unbound_item pins must be re-pinned to the new source (read each diff).",
    ),
    "heist-green-rest": (
        [
            "tests/test_branch_report.py",
            "tests/test_story_golden.py",
            "tests/test_entry_snapshots.py",
            "tests/test_narration_corpus.py",
            "tests/test_must_convey.py",
            "tests/test_leak_terms.py",
            "tests/test_gap_rules.py",
            "tests/test_delivery_echo.py",
            "tests/test_cloudflare_transport.py",
            "tests/test_bench_item_facts.py",
            "tests/test_web_demo_clarification.py",
            "tests/test_reference_clarification.py",
            "tests/test_reference_evidence_append.py",
            "tests/test_report_telemetry.py",
            "tests/test_scene_mentions.py",
            "tests/test_scene_relative_pacing.py",
            "tests/test_scene_2a_corridors.py",
            "tests/test_regen_shard_durations.py",
            "tests/story_source/test_cmd_new.py",
        ],
        "tests/test_narration_corpus.py: the golden narration corpus flags an entry as newly rejected because a term moved; if the corpus entry is frozen narration from the old story, regenerate/refresh that snapshot the intended way (the failure message explains how) and review the diff. tests/test_regen_shard_durations.py fails only because tests/test_middle_act_heist.py has no durations entry: another task adds it, so skip changing that test's logic; if it still fails because of the missing entry after your work, add nothing and report it. tests/test_story_golden.py pins a count (75 -> now what the source says).",
    ),
}


def build(name: str, keys: list[str], parallel: int) -> None:
    tasks = []
    for key in keys:
        files, body = GROUPS[key]
        task = c.green_task(key, files, CHANGE + "\n" + GENERAL + "\nYOUR GROUP:\n" + body, timeout_s=3000, flags="--run-in-flux")
        task["check_timeout_s"] = 1200
        tasks.append(task)
    manifest = {
        "run_name": name,
        "workdir": c.WORK,
        "max_parallel": parallel,
        "worktrees": True,
        "repo": c.REPO,
        "tasks": tasks,
    }
    Path(__file__).with_name(f"{name}-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


GROUPS["heist-green-gate"] = (
    ["tests/test_entry_snapshots.py", "tests/test_draft_held_use.py", "tests/test_richer_3a.py", "tests/test_branch_report.py"],
    "A story fix just removed a bad carry-in gate requirement: SL-3A-J r1 (claim k_sl_3a_j_r1) no longer requires case_handed_over false; a hand-over now selects a text_when variant instead, so the `entry_snapshots check` reports NO gate problem. Four tests still pin the old state. RULES: (1) check_entry_snapshots(...) must be asserted equal to [] and `main(['check', ...])` must return 0 in tests/test_entry_snapshots.py (restored from the main branch version already; only the optional-chain count changes, 5 -> the real count, currently 4 -- confirm it is the four 1C and 2B optional chains, not a required consumer). NEVER write a test that expects a gate problem line to be reported for the real story; a reported problem is a bug. (2) tests/test_draft_held_use.py::test_held_use_package_field_and_entry_snapshots must expect no problems. (3) tests/test_richer_3a.py::test_3a_reveal_ids_and_dependencies_are_unchanged: drop ('case_handed_over', False) from the pinned requirements of k_sl_3a_j_r1. (4) tests/test_branch_report.py::test_real_incident_renders_expected_costs_and_variant: the report no longer says claim k_sl_3a_j_r1 requires case_handed_over; read the real report and pin what it now says about 3A.",
)
build("middle-act-heist-green-words", ["heist-green-words"], 1)
build("middle-act-heist-green", [k for k in GROUPS if k not in ("heist-green-words", "heist-green-gate")], 3)
build("middle-act-heist-green-gate", ["heist-green-gate"], 1)


COSTS_BODY = """WHAT CHANGED (already committed under data/stories/continuity-initiative/; read the source yaml to confirm before relying on it):
- 2C: new beat carts_rolling_2c (turn 3) and fact carts_rolling_seen; every variant of recovery storylet SL-2C-E now also commits carts_gone; the purge_window_2c beat text now ends the carts line ("Behind them the guard at the first cart pulls the latch, and the carts roll.") before the maintenance tech sentence; 3A entry_additions: the detention_sectors_sealed text no longer mentions carts and a new carts_gone entry does.
- 3A: turns changed from min 9 / nudge 10 / handoff 13 to min 12 / nudge 13 / handoff 16 (a deliberate pacing change so the signal clock has room). SL-3A-C window is now target 9 / latest 10; its r1 earn_when is "gives the signal on the radio after $friend holds it out"; r1 and r2 now commit signal_given_by_player and signal_given_after_warning and declare incident outcomes. New incident i_3a_signal (reveal sl_3a_c, outcomes r1 and r2, recovery storylet SL-3A-K, missed window beat signal_window_3a, successor t_3a_3b). New beats signal_window_3a (turn 11, sets signal_window_missed), signal_nudge_3a (turn 12, sets signal_recovery_ready), signal_recovery_3a (turn 12, sets detention_uprising_started, blocks_sealed_late, friend_reached, military_override_codes_available and delivers k_sl_3a_k_r1). New storylet SL-3A-K (one variant r1, claim k_sl_3a_k_r1 with action_evidence in 3A.match.yaml) and new facts signal_window_missed, signal_recovery_ready, blocks_sealed_late, signal_given_by_player, signal_given_after_warning.
- 3B: turns changed from min 9 / nudge 10 / handoff 14 to min 10 / nudge 11 / handoff 15. New beat relay_drop_3b (turn 10, when relay_power_failing and relay_open, sets theorist_hurt_at_relay). New entry_additions for theorist_name_kept (the brass plate), blocks_sealed_late, and tech_knocked_out (the badge and the friend's silence).
- 3C ending additions: blocks_sealed_late and theorist_hurt_at_relay.
"""

COSTS_GENERAL = GENERAL + """
Two NEW tests have a spec bug you must fix: tests/test_middle_act_costs.py asserts the literal word "michelle" in the text of the beat signal_window_3a and of the SL-3A-K variant; story prose uses the variable `$friend`, so those two asserts must accept either "michelle" or "$friend" (case-insensitive). Do not change anything else about what those tests require. tests/shard_durations.json needs an entry for tests/test_middle_act_costs.py already (check it exists; keep it).
"""

GROUPS["costs-green"] = (
    [
        "tests/test_middle_act_costs.py",
        "tests/test_act2_knowledge_sources.py",
        "tests/test_branch_report.py",
        "tests/test_incident_loader.py",
        "tests/test_markdown_story_package.py",
        "tests/test_pacing_links_story.py",
        "tests/test_idle_scenes.py",
        "tests/test_richer_3a.py",
        "tests/test_report_telemetry.py",
        "tests/test_scene_relative_pacing.py",
        "tests/test_story_golden.py",
        "tests/test_regen_shard_durations.py",
    ],
    "Failing now and probable cause: test_act2_knowledge_sources (the new SL-3A-K claims and beats need their knowledge-source mapping), test_branch_report and test_incident_loader (they pin the old incident list: 3A now has a second incident i_3a_signal, 2C recovery now commits carts_gone), test_markdown_story_package (reviewed handoff candidate set gains k_sl_3a_k_r1 and storylet heading counts), test_pacing_links_story (3A and 3B pacing windows changed), test_idle_scenes[2C] (the 2C purge beat text changed), test_richer_3a (reveal ids and dependency pins; AND test_3a_authored_a_turn_does_not_repeat_the_quiet_moment currently fails with 'kristin looks.' instead of the authored line: diagnose whether that is a real story regression caused by the 3A turn or window change; if it is, report it and make NO change to that test), test_report_telemetry (seeded entry turn index), test_scene_relative_pacing (3A and 3B windows and beat turns), test_story_golden (pinned count), test_regen_shard_durations (a duration entry is missing for a new test file: run `python scripts/regen_shard_durations.py --missing-only` only after the other tests pass, else add the entry for tests/test_middle_act_costs.py by hand).",
)
GROUPS["costs-green"] = (GROUPS["costs-green"][0], GROUPS["costs-green"][1])


def build_costs() -> None:
    files, body = GROUPS["costs-green"]
    task = c.green_task("costs-green", files, COSTS_BODY + "\n" + COSTS_GENERAL + "\nYOUR GROUP:\n" + body, timeout_s=3000, flags="--run-in-flux")
    task["check_timeout_s"] = 1200
    manifest = {"run_name": "middle-act-costs-green", "workdir": c.WORK, "max_parallel": 1, "worktrees": True, "repo": c.REPO, "tasks": [task]}
    Path(__file__).with_name("middle-act-costs-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


build_costs()
