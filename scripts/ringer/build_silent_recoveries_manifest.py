"""Ringer manifest: red tests for the silent 2B and 2C recoveries (Opus design 2026-12-22, defects 3 and 4, PR 3)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

BODY = """FIRST read tests/test_3b_no_dead_end.py (its helpers `_start_3b`, `_neutral_run`, `_fact`, STALL_COMMAND, `_ScriptedProvider`, `RuntimeEngine`: copy the SHAPE into your own file, do not import from that file), tests/test_2c_paths_repro.py, tests/test_richer_2c.py, and the source files data/stories/continuity-initiative/source/scenes/2B.yaml (beat `audit_recovery_2b`, storylet SL-2B-D, `decision_case_2b`, `case_taken`) and 2C.yaml (beats `purge_window_2c`, `purge_nudge_2c`, `purge_recovery_2c`, bridge `bridge_2c_missed_window_recovery`, storylet SL-2C-I, facts `carts_gone`, `transfer_door_forced`, `transfer_door_opened`, `route_plan_ready`). Read docs/player-input-guide.md for command wording. DO NOT edit anything except the new test file (and tests/shard_durations.json if you add a file).

PROBLEM (found by a hosted playthrough). When the player does nothing useful, two recovery paths publish no story text even though they commit big story facts: 2B's missed-window recovery (beat `audit_recovery_2b`, turn 8) says nothing and the player never sees the case taken, the shift supervisor stepping aside, Brandon admitting he helped write the system, or the runner's note that Michelle is alive; 2C's undecided purge path publishes text that says the carts roll and a folded ticket arrives, yet never commits `carts_gone`, commits `transfer_door_forced` with no text, and gives the player no ticket thing. The fix (done later by someone else) is authored story text and facts; write the tests that pin it. Do NOT edit anything under data/ or storygame/.

WRITE tests/test_silent_recoveries.py with these three tests (each real engine run, scripted provider, neutral stall command like STALL_COMMAND "Inspect the nearest concrete feature for a safe route."), each running well under 10 s:

1. `test_2b_missed_window_recovery_is_narrated`: start from the real 2B entry snapshot (`load_entry_snapshot(STORY, "2B")`, `state_from_snapshot(PACKAGE, snapshot, STORY)`), assert the facts `audit_window_missed` and `audit_reaches_stacks` for the missed-window path (find in 2B.yaml what the recovery beat's `when` needs and set exactly those, leaving `theorist_name_kept` and `theorist_name_erased` false), then stall turn by turn (cap 14 turns) until the scene leaves 2B or the beat has fired. The joined narration of the turn where `audit_recovery_2b` fires (or all turns together if you cannot isolate it) must contain, case-insensitively, "let the woman walk", "retained" and "send a route". Also assert after the run that the evidence case is held by the player (use `world_for(PACKAGE, state.facts)`; find the owner/parent query by reading storygame/runtime/world_model.py and tests that check `evidence_case` held by the player). MUST FAIL NOW on the missing text.

2. `test_2c_undecided_purge_path_commits_what_it_narrates`: start from the real 2C entry snapshot with NO decision facts, stall turn by turn (cap 16) until the scene leaves 2C or ends. Across the joined narration assert, case-insensitively, "carts roll" and "folded ticket" and "lock gives". Assert the facts `carts_gone` and `transfer_door_forced` are true, `transfer_door_opened` is NOT true, and a thing with id `route_ticket` exists in the world and is held by the player (world_for as above; if the thing does not exist yet `world.exists("route_ticket")` is False: assert it is True so the test fails on that assertion, not on an exception). MUST FAIL NOW on assertions.

3. `test_2c_notched_door_storylet_is_closed_once_the_door_was_forced`: the notched-door storylet SL-2C-I must not stay available once `transfer_door_forced` or `transfer_door_opened` is already true (the playthrough ended with BOTH door facts true). Behavioural: in a 2C state with `combined_broadcast_rescue_plan_known` and `transfer_door_forced` asserted, run one turn with the command "Use the route token on the transfer stair door." (check docs/player-input-guide.md for wording and the scoped aliases the route clue and transfer stair door have in 2C) and assert `transfer_door_opened` is NOT true afterwards. As a control in the same test body (a second state): with `combined_broadcast_rescue_plan_known` asserted, no door fact, and `route_clue` held by the player if the scene needs it, the same command CAN credit the opening (assert `transfer_door_opened` becomes true); if your control cannot be made to pass reliably within 20 minutes of work, drop the control and instead assert statically that the compiled SL-2C-I storylet's `available_while` mentions both door facts (find how tests such as tests/test_required_storylet_closure.py read `available_while` from the compiled package). The first assertion MUST FAIL NOW.

Also: each test must fail now ONLY on its content assertions (no import errors, no unrelated exceptions, no skip). Run the file with `-n 0` and report which assertion failed for each test."""

manifest = {
    "run_name": "silent-recoveries-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("silent-red", "tests/test_silent_recoveries.py", 3, BODY)],
}
Path(__file__).with_name("silent-recoveries-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
