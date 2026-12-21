"""Ringer manifest: red tests for U2 (experiment records) and U3 (transit token) of the middle-act redesign."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

READ_FIRST = "FIRST read .plans/middle-act-redesign/work-units.md (the section for your unit) and .plans/middle-act-redesign/act3-scenes.md (and act2-scenes.md for 2C) for the intended design. The design names ids; confirm each against the real source (catalog.yaml, scenes/*.yaml, scenes/*.match.yaml under data/stories/continuity-initiative/source/) and use the real current ids for things that already exist. Where the design invents a new id, test for that exact id."

U2 = READ_FIRST + """

THE STORY CHANGE (U2; none of it is applied yet): the experiment records get a reason to be missing, and the framed official stops sitting behind an unexplained gate. Write one test per rule, at least these:
1. New fixed things `records_cabinet` and `records_transfer_slip` exist in the catalog and 3A places them in the place `medical_level` (find the real place id the medical level uses).
2. The item `detention_medical_records` is placed in the place `executive_office` by scene 3B, and "experiment records" is among its scoped aliases.
3. Scene 3A no longer moves `detention_medical_records` with an `on_assert` (or any other effect) when `behavioral_experiments_known` becomes true.
4. In 3A the character `senior_official` is placed in the place `medical_level` (not under the captives or the detention level).
5. A fact `official_believes` exists, and the storylet that sets `military_override_codes_available` (SL-3A-D, find its real id) requires `official_believes` and no longer requires `behavioral_experiments_known`.
6. The storylet SL-3A-E is gone from 3A (retired; its job moves to the transfer slip).
7. In 3A the lines `medical_point_3a` and `friend_points_3a` (find them under `lines:` or in text) no longer contain the words "experiment records".
8. Josephine's problem line: the text of storylet SL-3A-A mentions the gate authorization or the official (check that the string "authorization" or "official" appears in its text), because she now states the problem instead of pointing at the medical level.
Each must fail today on an assert."""

U3 = READ_FIRST + """

THE STORY CHANGE (U3; none of it is applied yet): the transit token (item `route_clue`) gets a job: it opens the notched stair door from 2C down to Josephine's block in 3A. Write one test per rule, at least these:
1. A fixed thing `transfer_stair_door` exists in the catalog, is placed in scene 2C, and its description or placement text contains the word "notch".
2. The item `route_clue` is no longer listed in scene 2A `items`, and is listed (or placed) in scene 2C and in scene 3A.
3. Scene 2C has a storylet whose outcome sets the fact `transfer_door_opened`, and another whose outcome sets `transfer_door_forced` (find how storylets set facts, for example SL-2C-D and SL-2C-E in 2C.yaml).
4. Scene 2C has two bridges (or equivalents) that set `transfer_stairs_reached`, one from `transfer_door_opened` and one from `transfer_door_forced`.
5. The exit `t_2c_3a` of scene 2C requires both `combined_broadcast_rescue_plan_known` and `transfer_stairs_reached`.
6. The purge recovery storylet `sl_2c_e` in 2C commits `transfer_door_forced`, so a player who was driven from the corridor is never stranded.
7. Scene 3A has an `entry_additions` entry whose condition is the fact `transfer_door_forced`.
Each must fail today on an assert."""

manifest = {
    "run_name": "middle-act-u2u3-red",
    "workdir": c.WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [
        c.red_task("u2-red", "tests/test_middle_act_u2.py", 6, U2),
        c.red_task("u3-red", "tests/test_middle_act_u3.py", 5, U3),
    ],
}
Path(__file__).with_name("middle-act-u2u3-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
