"""Ringer manifest: red tests for U4 (2A gate rebuild) of the middle-act redesign."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

READ_FIRST = "FIRST read .plans/middle-act-redesign/work-units.md (section U4) and .plans/middle-act-redesign/act2-scenes.md (section 2A The Gate) for the intended design. The design names ids; confirm each against the real source (catalog.yaml, scenes/2A.yaml, scenes/2B.yaml under data/stories/continuity-initiative/source/) and use the real current ids for things that already exist. Where the design invents a new id, test for that exact id. Read tests/test_middle_act_u3.py as the model of how to load the package and read a scene's storylets, facts and placements."

U4 = READ_FIRST + """

THE STORY CHANGE (U4; none of it is applied yet): scene 2A stops using the two forged inspector badges. The player gets in by talking the supervisor in, or by taking a badge from a county pump tech at a side gate (distract, trick, or knock out and hide him). Write one test per rule, at least these:
1. The item `inspector_badges` is gone from the catalog and from scene 2A `items`, and the compiled 2A `entry` text no longer contains the phrase "inspector badges" nor the word "forged".
2. The 2A entry text still names the work order (the string "work order" appears in it).
3. New catalog character `pump_tech` has a state axis with the two poles `conscious` and `unconscious` and does NOT carry an `unavailable` pole (so knocking him out never stops the game). Read how the theorist declares its axis in catalog.yaml and how the loader exposes it.
4. New catalog items `tech_badge`, `pump_truck`, `pump_shed`, `side_gate` and `side_gate_reader` exist; the last four are fixed; scene 2A lists all five in its `items`; scene 2A places `pump_tech` as a character in the scene and places `tech_badge` with parent `pump_tech`.
5. No scoped alias of `pump_truck` is "van", none of `side_gate_reader` is "reader", and none of `side_gate` is "gate" (those words belong to other things).
6. Scene 2A declares the facts `gate_talked_in`, `badge_taken`, `tech_knocked_out`, `tech_hidden` and `tech_left_in_open`.
7. Scene 2A has a storylet (storylet id SL-2A-I) with at least three variants. Every variant asserts `badge_taken`. At least one variant asserts `tech_knocked_out`; at least one variant asserts neither `tech_knocked_out` nor `tech_hidden`.
8. Some storylet variant asserts `tech_hidden` and some other path asserts `tech_left_in_open` (a variant of SL-2A-I or a second storylet, your choice of how to find it: search every 2A storylet realization).
9. The player can leave 2A by the badge route: a bridge in 2A that fires on `badge_taken` commits `restricted_corridor_access` (so the exit `t_2a_2b`, which requires it, is reachable), and the talk-in outcome of the existing supervisor storylet SL-2A-C asserts `gate_talked_in` in at least one variant.
10. The incident `i_2a_real_leak` (in 2A source `incidents`) lists every SL-2A-I claim among its `observed_by`, so a player who already took the badge is not also swept up by the missed-window recovery. If the incident was renamed or restructured, test the same intent against the real incident list and state your reading in the docstring.
11. The storylet SL-2A-E ("The Badge Readers") no longer talks about forged badges: its variant text does not contain "forged" nor "badges were", and its text contains the word "reader" or "readers".
12. In 2B, scene source text no longer contains the phrase "two badges were forged" (read the compiled 2B outline prose and storylet text).
13. A knock-out has a cost the player can feel: some 2A variant text that asserts `tech_knocked_out` contains the words "hurt" or "shaken" or "didn't come here to hurt" (case-insensitive any), because the theorist reacts to it.
14. The 2A `wants` block (scene source `wants:`) gains an entry for `pump_tech`.
Each must fail today on an assert."""

manifest = {
    "run_name": "middle-act-u4-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("u4-red", "tests/test_middle_act_u4.py", 9, U4)],
}
Path(__file__).with_name("middle-act-u4-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
