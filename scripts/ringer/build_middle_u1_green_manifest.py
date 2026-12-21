"""Ringer manifest: make the tests agree with U1 of the middle-act redesign."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

FILES = ["tests/test_scene_wants.py", "tests/test_middle_act_u1.py"]
BODY = """WHAT CHANGED (already committed in data/stories/continuity-initiative/source/scenes/): the two lines in 2B `pressure_moments.theorist` that said "Two minutes" and "next minute" were deleted, so only the "has stopped whispering" line remains; the 2A entry no longer recites repair steps; the 2C line `theorist_choice_2c` now argues one side; the 3A beat `override_deadline_3a` has a `when` on `military_override_codes_available`.
CURRENTLY FAILING: (1) tests/test_scene_wants.py::test_scene_pressure_moments_load_for_2b_2c_and_1a pins the old three-line 2B theorist list: update the expected list to the single remaining line (and keep every other expectation). (2) tests/test_middle_act_u1.py::test_2b_theorist_pressure_has_no_empty_hurry_lines is a bug in the new test: compiled text has `$theorist` resolved to the real first name, so `line.startswith("$theorist has stopped whispering")` can never match. Read the same value the way tests/test_scene_wants.py does, and match on the unchanged tail of the line ("has stopped whispering"). Keep every other test in tests/test_middle_act_u1.py as is; they pass."""

manifest = {
    "run_name": "middle-act-u1-green",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.green_task("u1-green", FILES, BODY)],
}
Path(__file__).with_name("middle-act-u1-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
