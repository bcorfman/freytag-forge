"""Ringer manifest: red tests for the 3A no-dead-end redesign (Opus design, owner-approved 2026-12-21)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

BODY = """FIRST read tests/test_middle_act_costs.py and tests/test_middle_act_heist.py (helpers for reading the story source yaml and the compiled PACKAGE), tests/test_stall_exit_audit.py (how a neutral staller is driven through one scene with _ScriptedProvider and RuntimeEngine), and tests/test_richer_3a.py (how 3A is entered with chosen facts and turn_index). Then write ONE new file tests/test_3a_no_dead_end.py. Do NOT mark the file story_in_flux (the checks run it without --run-in-flux and a skip fails the check); each behaviour test only drives scene 3A for at most 16 turns. Time every new test and report any over 10 seconds.

THE DESIGN (none of it is in the story yet). Scene 3A must have no dead end: a player who does nothing, or who never wins over the framed official, still leaves 3A coherently, with something lost and nothing false narrated.

Source rules (read data/stories/continuity-initiative/source/scenes/3A.yaml, 3B.yaml, 3C.yaml and 3A.match.yaml):
1. 3A has a beat `friend_sees_player_3a` at turn 3, `when` requires `friend_reached` false, sets the new fact `friend_sighted`, verbatim say text mentioning "$friend" and "$player" (story variables, literal text is fine).
2. Beat `detention_lockdown_3a` (turn 8) has a say list whose first guarded entry has `when` requiring `friend_reached` false and mentions "$friend"; a second guarded entry has `when` requiring `military_override_codes_available` false and mentions "treatment"; the LAST say entry is unguarded.
3. 3A has a beat `treatment_wing_sealed_3a` at turn 10, `when` requires `military_override_codes_available` false, sets BOTH `military_override_codes_available` and the new fact `official_left_behind`; its say text mentions "senior official" and "authorization".
4. Beat `signal_window_3a` stays at turn 11, keeps NO beat-level `when`, still sets `signal_window_missed`; NONE of its say texts contains the phrase "keys the signal", "gives the signal", or "gave the signal" (case-insensitive). Its last say entry is unguarded; its first guarded entry has `when` requiring `friend_reached` false.
5. 3A has a beat `reunion_under_fire_3a` at turn 12, `when` requires `signal_window_missed` true and `friend_reached` false, sets the new fact `reunion_deferred`, text mentions "$friend" and the words "longer one". It is declared in the beats list BEFORE `signal_recovery_3a`.
6. Beat `signal_recovery_3a` has a say text (verbatim) containing "keys the signal" and "two blocks"; it still sets `detention_uprising_started` and `blocks_sealed_late`. Beat `signal_nudge_3a` is unchanged in turn (12).
7. Recovery storylet SL-3A-K (reveal id sl_3a_k) becomes textless: its only variant r1 has no `text`, no `text_when`, and no `earn_when` in the source yaml, and `3A.match.yaml` has no claim `k_sl_3a_k_r1`. Incident `i_3a_signal` still exists with reveal sl_3a_c, recovery sl_3a_k, missed window beat signal_window_3a; its `observed_by` no longer lists `k_sl_3a_k_r1`.
8. The new facts `friend_sighted`, `official_left_behind`, `reunion_deferred` are declared in scene 3A's facts.
9. No 3A source text of any kind (beats, storylets, lines, entry additions) says that `$friend` or Josephine held, kept, or used a "code" or "authorization" (search case-insensitively for "$friend" or "josephine" within 80 characters before "code" or "authoriz" in the same sentence; only the text of the new treatment-wing runner beat is exempt and it must not say that either). Also no 3A line grants the codes without the words "senior official" in it (check the beat `treatment_wing_sealed_3a` and storylet SL-3A-D variants).
10. Scene 3B `entry_additions` has an entry whose `when` is exactly `official_left_behind`; the 3C ending `additions` has entries whose `when` includes `official_left_behind`, `reunion_deferred`, and `antagonist_framed_officials_known` respectively (three entries, each text non-empty).

Behaviour rules (drive the real runtime, scene 3A only, a neutral staller: provider.selected = () and the command "Inspect the nearest concrete feature for a safe route." each turn, exactly as tests/test_stall_exit_audit.py does). Use five starting states, entering 3A the way test_stall_exit_audit does (RuntimeState.bootstrap, current_scene_id, phase, _assert_scene_entry_fact) and then asserting extra story facts with Fact(predicate=..., subject="story", value="true"):
 S0: nothing extra.
 S1: friend_reached, uprising_prepared.
 S2: S1 plus behavioral_experiments_known.
 S3: S2 plus official_believes.
 S4: S3 plus military_override_codes_available, override_codes_deadline_known, antagonist_framed_officials_known.
Collect the joined narration text of every turn (join_narration from storygame.runtime.contracts) until the scene changes, up to 16 turns. For EVERY state: the staller leaves 3A by turn 16 (state.current_scene_id != "3A"); fact `military_override_codes_available` is true at the end; `blocks_sealed_late` is true at the end; the phrase "keys the signal" appears exactly once across all turns; the phrase "gate code she kept back" never appears. Also: "longer one" appears (case-insensitive) only in S0 and never in S1 to S4. Exactly: `official_left_behind` is true at the end for S0, S1, S2 and S3 (none holds the codes yet; D has not been earned in S3), and false for S4 (codes already held); the treatment-wing runner text appears for S0 to S3 and never for S4.
Two player-agency tests (select a knowledge id the way tests/test_richer_3a.py or tests/test_canon_journey.py `_drive` does): (a) last call: in S4 select `k_sl_3a_c_r1` on turn 11 (run turns 1-10 neutral first); expect fact `signal_given_by_player` true, `blocks_sealed_late` false, and the phrase "keys the signal" never appears. (b) scramble: in S1 run 9 neutral turns, then at turn 11 select `k_sl_3a_c_r1`; expect `signal_given_by_player` true, `official_left_behind` true, and the phrase "keys the signal" never appears.
One ordering test: in S0, after the neutral run, the turn-12 text shows the "longer one" line before the "keys the signal" line, and storylet SL-3A-A (knowledge id k_sl_3a_a_r1) is not in the fired events or delivered knowledge afterwards.

If a behaviour assertion cannot be written because the harness does not expose something, assert the nearest observable fact (a fact value, scene id, or published text) rather than skipping. Do NOT change any other file."""

manifest = {
    "run_name": "3a-no-dead-end-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("nde-red", "tests/test_3a_no_dead_end.py", 8, BODY)],
}
Path(__file__).with_name("3a-no-dead-end-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
