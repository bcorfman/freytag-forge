"""Ringer manifest: red tests for defects 7, 8 and 9 (Opus design 2026-12-22, PRs 5 to 7)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

HELPERS = """FIRST read tests/test_2c_choice_coherence.py and copy its helper shapes (`_start(scene_id, facts)` that loads the real entry snapshot with `load_entry_snapshot` and `state_from_snapshot`, `_fact`, a `_ScriptedProvider` from storygame.personas that selects a knowledge id, `join_narration`, `ProposalValidationError`). Tests run the REAL engine from the real entry snapshot of the scene; do not mock the engine."""

BODY_3C = HELPERS + """

PROBLEM (found by a hosted playthrough of scene 3C). The player enters the broadcast chamber with the evidence already on the air, so nothing tells her what to do. The required storylet SL-3C-A (knowledge ids k_sl_3c_a_r1 = the evidence goes out through the broadcast controls, k_sl_3c_a_r2 = she answers the antagonist's claim) never fires on a neutral run, and SL-3C-B waits for its fact `truth_no_longer_containable`. The story fix (not yours to make) adds a new beat `antagonist_cuts_in_3c` at turn 1 that narrates the antagonist taking over the national feed and calling the people in the chamber terrorists, with the national broadcast controls still live in front of the player; widens the r1 earn_when to "plugs the evidence case into the national broadcast controls or the broadcast mast, or sends the evidence out through them"; changes the entry text; and removes a duplicated "last seen" line from one ending.

WRITE tests/test_3c_cut_in.py with these tests:
1. `test_the_antagonist_cuts_in_on_the_first_turn`: from the real 3C entry snapshot, run one neutral stall turn (command "Inspect the nearest concrete feature for a safe route." with no selected knowledge) and assert the joined narration, casefolded, contains "terrorists" and "national broadcast controls". Also assert the fact `antagonist_on_air_3c` is true afterwards.
2. `test_the_cut_in_plays_once_and_not_after_the_broadcast_is_credited`: a state with the fact `truth_no_longer_containable` asserted true must NOT narrate "terrorists" on a stall turn (control), and the cut-in text appears in at most one of three consecutive stall turns from a fresh start.
3. `test_sending_the_evidence_through_the_national_controls_earns_the_first_credit`: from a fresh 3C start, select k_sl_3c_a_r1 with the command "Send the evidence through the national broadcast controls." The turn must not raise ProposalValidationError and afterwards `truth_no_longer_containable` is true (and storylet SL-3C-B's knowledge becomes eligible: selecting k_sl_3c_b_r1 or the first SL-3C-B realization on a following turn must not raise 'not eligible'; find its id in data/stories/continuity-initiative/source/scenes/3C.match.yaml and 3C.yaml).
4. `test_the_two_credit_commands_do_not_both_match_one_input`: use the package's action_evidence for k_sl_3c_a_r1 and k_sl_3c_a_r2 (find how tests such as tests/test_scene_commands_reach_reveals.py use `uniquely_matched_authored_handoff` / `authored_handoff` from tests/scene_harness.py): the command "Send the evidence through the national broadcast controls." must uniquely match k_sl_3c_a_r1, and a spoken answer to the antagonist such as "Tell the country that Preston is lying." (adapt the wording to the actual r2 action_evidence) must uniquely match k_sl_3c_a_r2 or match nothing, never both.
5. `test_an_ending_never_says_last_seen_twice`: load the compiled 3C package (storygame.story_package.loader.load_story_package on data/stories/continuity-initiative), take the 3C ending text(s) that can include the line about the officials or the theorist being "last seen at the relay" (grep 3C.yaml near the ending lines for "last seen"); build the ending text for the state with fact `theorist_hurt_at_relay` true by running a real turn sequence if practical, otherwise assert on the authored ending entries that no single ending entry contains the words "last seen" more than once when its guards are satisfied together. Say clearly in a comment which approach you used.
Each must fail now ONLY on its content (a missing phrase or a False fact or the 'not eligible' error), never on an import error, never skipped. Run the file with -n 0 and report, for each test, what failed."""

BODY_3A = HELPERS + """

PROBLEM (found by a hosted playthrough of scene 3A). Josephine (the friend; story fact `friend_reached`) is placed beside the captives with the player, so the narrator lets them talk on turn 1, yet the required storylet SL-3A-A (knowledge id k_sl_3a_a_r1, the reunion) only earns when the player "finds the friend in detention, frees the captives, or helps the friend", and its action_evidence in data/stories/continuity-initiative/source/scenes/3A.match.yaml has no ask, talk to, speak to, go to or call to verbs. While friend_reached stays false, authored lines (beat/pacing events `friend_sees_player_3a`, the lockdown line about waiting for the player to cross the floor, `reunion_under_fire_3a`) contradict the conversation. The 3A entry text also has an addition (conditioned on fact `transfer_door_opened`) that makes Josephine speak at entry ("You kept it") through an unbound item, against the storylet's own rule that she must not be a direct dialogue speaker. The story fix (not yours to make) deletes that entry addition, widens the r1 earn_when to "finds $friend in detention, goes to her or speaks to her, frees the captives, or helps $friend", and adds verbs to the action_evidence.

WRITE tests/test_3a_reunion_coherence.py with these tests:
1. `test_talking_to_josephine_earns_the_reunion_on_the_first_turn`: from the real 3A entry snapshot, the commands "Ask Josephine about the notched metal." and "Go to Josephine." and "Speak to Josephine." each uniquely match k_sl_3a_a_r1 (use the matcher helpers in tests/scene_harness.py: `scene_engine`, `authored_handoff`; see tests/test_scene_commands_reach_reveals.py for the shape) AND selecting k_sl_3a_a_r1 with the command "Ask Josephine about the notched metal." through the real engine turn makes `friend_reached` true.
2. `test_the_3a_entry_has_no_notched_piece_line`: the compiled 3A entry text (load with load_entry_snapshot / the package's scene entry text; also test the variant with fact `transfer_door_opened` true, which is how the conditional addition is applied: find the mechanism in data/stories/continuity-initiative/source/scenes/3A.yaml) must not contain "notched piece" or "You kept it" in any variant.
3. `test_the_contradicting_reunion_lines_do_not_fire_after_the_reunion`: after k_sl_3a_a_r1 is credited on turn 1, run neutral stall turns up to turn 9 and assert the joined narration never contains "cross the floor" (the lockdown waiting line) and never contains the `friend_sees_player_3a` event text (read it from the scene source or compiled pacing events).
Each must fail now ONLY on its content, never on an import error, never skipped. Run the file with -n 0 and report, for each test, what failed."""

BODY_2A = HELPERS + """

PROBLEM (found by a hosted playthrough of scene 2A). The exit bridge text for 2A points at an inspection console that is never introduced; the storylet realization r5 of SL-2A-C (knowledge id k_sl_2a_c_r5) states the console's limits before the player has met the console. The story fix (not yours to make) changes the exit bridge text to "Inside the fence the infrastructure corridors lead to a cooling-service panel, and behind it lies the records archive." and puts the sentence "On the corridor's inspection console their temporary credentials bring up the water-pressure and door readouts." before the console-limits line in r5.

WRITE tests/test_2a_bridge_console.py with these tests:
1. `test_the_2a_exit_bridge_names_no_console`: load the compiled package (storygame.story_package.loader.load_story_package on data/stories/continuity-initiative) and find the exit of scene 2A (its `bridge` text; find where exits are exposed on the package, for example `scene.exits` or in tests/test_*exit* files); assert the bridge text casefolded contains "cooling-service panel" and "records archive" and does not contain "console".
2. `test_r5_introduces_the_console_before_stating_its_limits`: the delivery text of knowledge k_sl_2a_c_r5 (package.knowledge_indexes.by_id) contains the sentence "inspection console their temporary credentials bring up the water-pressure and door readouts" (casefolded) and its index is smaller than the index of the first occurrence of the console-limits wording that follows it (find that wording in the current r5 text and in `$lines.console_limits_2a` of data/stories/continuity-initiative/source/scenes/2A.yaml; compare against the first occurrence of the limits line's first six words).
Both must fail now ONLY on content, never on an import error, never skipped. Run the file with -n 0 and report what failed."""

manifest = {
    "run_name": "remaining-defects-red",
    "workdir": c.WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [
        c.red_task("cut-in-red", "tests/test_3c_cut_in.py", 4, BODY_3C),
        c.red_task("reunion-red", "tests/test_3a_reunion_coherence.py", 3, BODY_3A),
        c.red_task("console-red", "tests/test_2a_bridge_console.py", 2, BODY_2A),
    ],
}
Path(__file__).with_name("remaining-defects-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
