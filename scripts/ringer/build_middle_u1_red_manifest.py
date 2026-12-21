"""Ringer manifest: red tests for U1 of the middle-act redesign (owner, 2026-12-21)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

FILE = "tests/test_middle_act_u1.py"
SPEC = """THE STORY CHANGE (U1, subtractive; none of it is applied yet). Source files: data/stories/continuity-initiative/source/scenes/2A.yaml, 2B.yaml, 2C.yaml, 3A.yaml. Write one test per rule, so at least these five tests exist:

1. test_2a_entry_does_not_recite_the_steps: the 2A `entry` text no longer contains any of "Put your hands on the lines", "read the gauge", "trace the vent", and still contains "If there is a fault, show me".
2. test_2b_theorist_pressure_has_no_empty_hurry_lines: no line in 2B `pressure_moments.theorist` contains "Two minutes" or "next minute" (case-insensitive); the list is still non-empty and still has the line that begins "$theorist has stopped whispering".
3. test_2c_theorist_does_not_list_both_options: the 2C `lines.theorist_choice_2c` text is non-empty, starts with "$theorist" and no longer names both the uplink and the carts (it must not contain both the word "uplink" and the word "carts"); it must not contain "Pick one".
4. test_3a_override_deadline_is_guarded: in 3A the beat with id `override_deadline_3a` has a `when` condition requiring the fact `military_override_codes_available` to be true.
5. test_no_story_text_in_the_span_says_two_minutes: no `pressure_moments`, `lines` or `entry` string in scenes 2A, 2B, 2C or 3A contains "Two minutes" (case-insensitive).
Rules 1 to 5 must all fail today on an assert. Read the current values first to confirm each rule is currently violated."""

manifest = {
    "run_name": "middle-act-u1-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("u1-red", FILE, 4, SPEC)],
}
Path(__file__).with_name("middle-act-u1-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
