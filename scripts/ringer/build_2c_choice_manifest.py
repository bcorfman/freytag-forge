"""Ringer manifest: red tests for 2C choice coherence (Opus design 2026-12-22, defect 3, PR 4)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

BODY = """FIRST read tests/test_silent_recoveries.py (copy its helper shapes `_start`, `_fact`, STALL_COMMAND, `_ScriptedProvider`, `RuntimeEngine`; do not import from it), tests/test_2c_paths_repro.py, tests/test_richer_2c.py, and data/stories/continuity-initiative/source/scenes/2C.yaml (beat `decision_case_2c`, `carts_rolling_2c`; storylets SL-2C-C, SL-2C-D variants r3 refuse, r4 hand over, r5 swap, SL-2C-F camera; facts case_kept, case_handed_over, case_swapped, executive_offer_heard, corridor_watch_lifted; `pressure_moments`). Read docs/player-input-guide.md for command wording. DO NOT edit anything except the new test file (and tests/shard_durations.json if you add a file). Do NOT edit anything under data/ or storygame/.

PROBLEM (found by a hosted playthrough). In 2C Rebecca offers a deal for the evidence case. The player's choice (refuse, hand over, swap with the empty twin) can only be credited if the earlier storylet SL-2C-C ('Rebecca hears her answer') was credited first, because SL-2C-D and its variants require the fact `executive_offer_heard`. A player who acts at once (or demands Michelle from Rebecca) cannot be credited, so the narrator improvised a swap the world never recorded. Also the decision beat `decision_case_2c` (turn 2) offers the three options even after one was chosen, and after a swap the empty twin stays on Brandon's strap. The fix (made later by someone else) is: SL-2C-D no longer requires `executive_offer_heard`; SL-2C-C closes once any case fact is true and credits any speech to Rebecca; the decision beat fires only while no case fact is true; the swap fact moves the twin to Rebecca; the camera storylet SL-2C-F no longer needs `executive_offer_heard`.

WRITE tests/test_2c_choice_coherence.py with these tests (real engine runs from the real 2C entry snapshot, scripted provider that selects the knowledge id you name via `provider.selected = (...)`, each well under 10 s). Use plain imperative commands.
1. `test_each_case_choice_is_credited_on_the_first_turn_without_the_offer_scene`, parametrized over (k_sl_2c_d_r3, case_kept, "Refuse to hand over the data case."), (k_sl_2c_d_r4, case_handed_over, "Hand the data case to Rebecca."), (k_sl_2c_d_r5, case_swapped, "Have Brandon give Rebecca the empty twin."): fresh 2C state, assert `executive_offer_heard` is not asserted, select the id, run one turn, assert the matching fact is asserted. MUST FAIL NOW (the engine raises `ProposalValidationError: selected knowledge is not eligible`; catch nothing, the assertion failing or that error is the red signal; if the exception propagates that is acceptable as the red reason, but DO NOT use pytest.raises).
2. `test_a_credited_swap_moves_the_twin_to_rebecca_and_keeps_the_case`: after test-1's swap turn, `world_for(PACKAGE, state.facts)`: parent of `decoy_case` is `executive` and parent of `evidence_case` is `player`. MUST FAIL NOW.
3. `test_the_decision_beat_is_quiet_once_a_choice_was_made`: a state with `case_kept` asserted (just assert the fact) run neutral stall turns (STALL_COMMAND) to turn 3; the narration of those turns must NOT contain 'holds the data case against her chest' (case-insensitive; read the beat text to confirm the real phrase and use it). Control in the same test with no case fact: the same neutral run DOES contain that phrase by turn 3 (so the test pins the gate, not the text). MUST FAIL NOW on the first half.
4. `test_the_offer_scene_closes_once_a_case_choice_was_made`: with `case_handed_over` asserted, selecting `k_sl_2c_c_r1` raises `ProposalValidationError` containing 'not eligible' (use pytest.raises); with no case fact and fresh state, selecting `k_sl_2c_c_r1` is credited (fact `executive_offer_heard` becomes asserted) for the command "Demand that Rebecca release Michelle." MUST FAIL NOW on the first half.
5. `test_the_camera_storylet_works_on_a_decided_path`: with `case_kept` asserted and `executive_offer_heard` NOT asserted, selecting `k_sl_2c_f_r1` with the command "Look up at the corridor camera." credits `corridor_watch_lifted`. MUST FAIL NOW.
6. `test_the_theorist_pressure_line_does_not_mention_the_twin`: the compiled package's pressure moment for the theorist (find how `PACKAGE` exposes `pressure_moments`; tests/test_draft_pressure.py or storygame/runtime/draft_pressure.py show the lookup) does not contain 'twin'. MUST FAIL NOW.
Each must fail now ONLY on its content (or the 'not eligible' error named above), never on an import error, never skipped. Run the file with -n 0 and report, for each test, what failed."""

manifest = {
    "run_name": "2c-choice-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("choice-red", "tests/test_2c_choice_coherence.py", 5, BODY)],
}
Path(__file__).with_name("2c-choice-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
