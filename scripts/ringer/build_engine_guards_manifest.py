"""Ringer manifests: red then green for the two draft-path output guards (Opus design 2026-12-22, owner: fix the other defects)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

RED_BODY = """FIRST read tests/test_draft_pressure.py (helpers `rec`, `story_state`, `pressure_moment_for`), tests/test_draft_turn.py (helpers `state_for`, `FakeModel`, `reply`, `payload`, `run_draft_line`, `_clarify_result`, `_add_shared`) and tests/test_draft_clarify_scenarios.py, plus storygame/runtime/draft_pressure.py (`_moment_choice`, `pressure_moment_for`, `with_pressure_moment`) and storygame/runtime/draft_judge.py (`_early_stop`, the `reply.clarify` branch). Import helpers from those test modules the way they import each other (`from tests.test_draft_turn import ...`); do NOT edit them.

TWO ENGINE GUARDS TO PIN (write them as failing tests now; the engine is fixed later by someone else, so DO NOT edit anything under storygame/).

GUARD 1, pressure moments never follow a scene change. A pressure moment is an authored line the draft path appends to a turn's narration (`with_pressure_moment`). A record whose turn changed the scene must not get one: `transition_cause` on `PieceRecord` is one of "none", "earned", "play", "forced", "timer", and `story_complete` is a bool. Write these tests, each using a record built like `rec(cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}], ...)`, scene "2B":
 1. control (must PASS now): with `transition_cause="none"` and `story_complete=False`, `pressure_moment_for` returns the authored shift-supervisor line (assert it is not None).
 2. parametrized over transition_cause in ("earned", "play", "forced", "timer") (must FAIL now): `pressure_moment_for(story_state, record, ())` returns None, and `with_pressure_moment(story_state, record, ())` returns a record with `pressure_moment_sent` False.
 3. (must FAIL now): with `transition_cause="none"` and `story_complete=True`, `pressure_moment_for` returns None.

GUARD 2, the narrator may not ask "Do you mean X or Y?" when the player's command already names each option. In the draft path the narrator reply has a `clarify` list of thing names; `_early_stop` in draft_judge.py turns a valid list into a question. Build a kitchen-style state as `_add_shared` does in tests/test_draft_turn.py: two things with different shown names that share one bare alias, for example "red mug" and "blue mug" both aliased "mug". Write a local helper in the new file (copy the shape of `_clarify_result` but with a `command` argument; run with `repair_used=True` so the refusal is visible rather than repaired). Tests:
 4. (must FAIL now) command "Pick up the red mug and the blue mug." with clarify ["red mug","blue mug"]: the result has no question (`result.question` empty or None) and the first record's refusals contain the code `clarify_invalid`, and the game state is unchanged (`payload(state)` equals the payload before).
 5. control (must PASS now): command "Pick up the mug." (only the shared bare noun) with the same clarify list still produces a question with both options.
 6. (must FAIL now) command "Pick up the red mug." with clarify ["red mug","blue mug"]: one option is named, the other is not: this one STILL asks (assert it produces a question) , so pin the exact rule: it only stops when EVERY option is named by the command. (If this one already passes, that is fine; it is a control.)
 Keep each test under 5 seconds. Use the player-input guide docs/player-input-guide.md for the command wording (imperative, first person possessives where a possessive is needed)."""

PRESSURE_GREEN = """THE FIX (one change, one file): in storygame/runtime/draft_pressure.py `_moment_choice`, return None when the record changed the scene or ended the story. Add this near the top, beside the other early returns: `if record.transition_cause != "none" or record.story_complete: return None`. Keep the rest unchanged. Then run the pressure tests and the new tests/test_draft_output_guards.py (Guard 1 tests must now pass). If an OLD test in tests/test_draft_pressure.py, tests/test_draft_cues.py or tests/test_draft_record.py pinned a pressure moment on a record that has a non-"none" transition_cause, update that test to the new rule (the old behaviour was the defect: a 2C pressure line was appended to the first 3A turn). Never weaken an assertion. Files you may edit: storygame/runtime/draft_pressure.py, tests/test_draft_pressure.py, tests/test_draft_cues.py, tests/test_draft_record.py. Do NOT edit tests/test_draft_output_guards.py or draft_judge.py."""

CLARIFY_GREEN = """THE FIX (one change, two files): in storygame/runtime/draft_judge.py `_early_stop`, in the `reply.clarify` branch, after the existing checks and before `clarification_stop`, stop the question when the player's command already names every option. The command text for this turn is available on the call path (find it: `_early_stop` is called from the draft line runner with `prepared`/`starting`; thread the command string through if needed, the smallest change). Use `reference_binding._explicit_names(starting, command)` (returns explicit name spans as (start, end, entity_id) plus entity ids): an option counts as named if it owns at least one span whose text no OTHER option's entity shares (a bare shared noun such as "mug" matches several entities, so it does not count). If EVERY option is named, return `DraftLineResult("", (clarify_failure(base, raw, parsed, reply.prose, "clarify_invalid", ["clarify"]),))`, the same shape as the neighbouring clarify_invalid returns. Also add a repair message for this case where the repair texts for `clarify_invalid` live (storygame/runtime/draft_repair.py around the entry for clarify_invalid; read how messages are chosen first): "The command already names each of these; leave clarify empty." Keep it minimal: if the repair table has one message per code and cannot vary by cause, leave the existing message unchanged and do NOT add one. Then run the new tests/test_draft_output_guards.py (Guard 2 tests must pass) and every tests/test_draft_*.py file. If an OLD test pinned the old behaviour, update it, never weaken it. Files you may edit: storygame/runtime/draft_judge.py, storygame/runtime/draft_repair.py, tests/test_draft_turn.py, tests/test_draft_clarify_scenarios.py. Do NOT edit tests/test_draft_output_guards.py or draft_pressure.py."""

TESTS_RUN = "tests/test_draft_*.py"


def code_green(key: str, files: list[str], body: str) -> dict:
    task = c.green_task(key, files, body, timeout_s=2400)
    task["spec"] = task["spec"].replace("YOUR TASK: update tests to follow an intended story change.", "YOUR TASK: make one small engine change so the already-written red tests in tests/test_draft_output_guards.py pass.")
    task["spec"] = task["spec"].replace("You own exactly these test files:", "You own exactly these files:")
    task["check"] = c.green_check(files, key, extra_run=f".venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short {TESTS_RUN} > {c.WORK}/out/{key}-all.txt 2>&1 || {{ tail -80 {c.WORK}/out/{key}-all.txt; exit 1; }}")
    task["task_type"] = "code-fix"
    task["verified"] = f"{', '.join(files)} changed only; tests/test_draft_output_guards.py and every tests/test_draft_*.py pass; ruff clean."
    return task


red = {
    "run_name": "engine-guards-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("guards-red", "tests/test_draft_output_guards.py", 3, RED_BODY)],
}
green = {
    "run_name": "engine-guards-green",
    "workdir": c.WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [
        code_green("pressure-green", ["storygame/runtime/draft_pressure.py", "tests/test_draft_pressure.py", "tests/test_draft_cues.py", "tests/test_draft_record.py"], PRESSURE_GREEN),
        code_green("clarify-green", ["storygame/runtime/draft_judge.py", "storygame/runtime/draft_repair.py", "tests/test_draft_turn.py", "tests/test_draft_clarify_scenarios.py"], CLARIFY_GREEN),
    ],
}
here = Path(__file__).parent
(here / "engine-guards-red-manifest.json").write_text(json.dumps(red, indent=2) + "\n")
(here / "engine-guards-green-manifest.json").write_text(json.dumps(green, indent=2) + "\n")
