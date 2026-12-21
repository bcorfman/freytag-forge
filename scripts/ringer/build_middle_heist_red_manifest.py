"""Ringer manifest: red tests for the heist revision (2B heist, 2C case dilemma, decision prose)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

READ_FIRST = "FIRST read .plans/middle-act-redesign/heist-revision.md (the whole file) for the intended design, then tests/test_middle_act_u3.py and tests/test_middle_act_u4.py as the model of how to load the package and read a scene's storylets, facts, beats and placements. Confirm every existing id against the real source (catalog.yaml, scenes/2A.yaml, 2B.yaml, 2C.yaml under data/stories/continuity-initiative/source/). For ids this spec names as NEW, test for that exact id."

BODY = READ_FIRST + """

THE STORY CHANGE (none of it is applied yet). Write one test per rule below, at least these, each failing today on an assert.

Removed names (must not appear as an id anywhere in the compiled package: items, facts, beats, storylet facts, claims requires):
1. Item `copied_secret_system_files` and item `broadcast_uplink` and item `monitor_light` do not exist. The facts `player_file_read`, `held_transfers_seen`, `ticket_header_matched`, `uplink_eye_seen`, `committed_to_transmit`, `committed_to_rescue`, `evidence_not_transmitted` and `evidence_ready_to_transmit` do not exist in any scene's facts. Storylets SL-2B-F, SL-2B-G and SL-2C-H do not exist.

2B (the audit office heist):
2. New catalog item `evidence_case` exists (not fixed, so it can be carried). New fixed items `audit_desk`, `binder_cart`, `sweep_reader`, `audit_photo` and `case_plate` exist. New catalog character `audit_clerk` exists. Scene 2B lists all of them in its items or participants as fits, places `evidence_case` NOT with the player (its parent is `audit_desk`), and places `audit_clerk` as a character.
3. Scene 2B declares the new fact `case_taken`, and its on_assert moves `evidence_case` to the player (parent `player`). The facts `theorist_name_kept` and `theorist_name_erased` NO LONGER move any item (their on_assert has no `move`).
4. Storylet SL-2B-A has at least three variants and every variant asserts `case_taken`. The three earn_when texts differ and contain, in order of variants, the words "radio" (variant one), "cart" (variant two) and "reader" (variant three).
5. The variant of SL-2B-A that uses the reader is only available when `badge_taken` is true (look at its `when` or the storylet's available_while; assert `badge_taken` appears there).
6. Storylet SL-2B-E ("The Badge Checks") is only available when `badge_taken` is true and no longer requires any record read: its available_while or `when` has no `case_taken`-style requirement on a file and contains `badge_taken`.
7. Storylet SL-2B-B (the plate) still has the keep variant and the erase variant, still asserting `theorist_name_kept` and `theorist_name_erased` respectively, and its variant text of both mentions "plate" and "photo" (case-insensitive) and does not contain the word "record" or "terminal".
8. The storylet SL-2B-C variant text and earn_when do not contain "terminal" nor "type"; the variant text mentions "note".
9. A new fact `sweep_let_them_walk` exists in 2B; the recovery variant of SL-2B-D (the one that fires without an earn_when) asserts it; scene 2C has an `entry_additions` entry whose `when` includes `sweep_let_them_walk`.
10. The beat `loop_voice_signed_2b` is guarded on `case_taken` (its when) and not on any file read.
11. Storylet SL-2C-G (the cart tags) no longer requires `held_transfers_seen` and its earn_when does not contain "tags" or "read".
12. 2B decision prose: scene 2B has a beat with id `decision_case_2b` at turn 2 whose say text is verbatim and mentions, case-insensitively, each of: "clerk", "radio", "cart", "reader".

2C (the case is the price):
13. New 2C facts exist: `case_kept`, `case_handed_over`, `case_swapped`, `carts_gone`, `executive_expects_decoy`, `route_plan_ready`. `detention_sectors_sealed` still exists.
14. Storylet SL-2C-D has exactly three variants. Their asserted facts: one asserts `case_kept`, `detention_sectors_sealed` and `carts_gone`; one asserts `case_handed_over` and not `carts_gone`; one asserts `case_swapped` and `executive_expects_decoy` and not `carts_gone`. Every variant asserts `route_plan_ready` and `combined_broadcast_rescue_plan_known`.
15. The bridge `bridge_2c_combined_plan` requires `route_plan_ready` (in its activation facts) and not the removed fact `evidence_ready_to_transmit`.
16. The fact `case_handed_over` has an on_assert `move` of `evidence_case` whose parent is `executive`; `case_kept` and `case_swapped` have no `move`.
17. 2C decision prose: scene 2C has a beat `decision_case_2c` (verbatim say text, at turn 2 or 3) mentioning, case-insensitively, each of: "hand", "decoy" or "swap", "refuse" or "keep", and "latch".
18. The text of SL-2C-D variants and the 2C entry do not contain the words "uplink" or "transmit" or "upload".

Class guard (screen beats):
19. A parametrized test over scenes 2A, 2B and 2C: for every storylet variant `earn_when` and `intent` in that scene, none contains any of the whole words: terminal, console, screen, uplink, queue, upload, monitor, log. Exempt exactly these (file, storylet id) pairs by name in a small dict at the top of the test, with a comment each: none are exempt in 2B or 2C; in 2A exempt only the gauge storylet SL-2A-B ("reads the gauge" is a physical dial) if its text trips the guard. SL-2A-F (alarm log) must NOT be exempt, so this fails today on 2A.
20. Scene 2A storylet SL-2A-F's earn_when asks the supervisor (contains "supervisor" and "alarm") and does not contain "log".
Group the 2B tests, the 2C tests and the guard in separate parts of one file."""

manifest = {
    "run_name": "middle-act-heist-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("heist-red", "tests/test_middle_act_heist.py", 18, BODY)],
}
Path(__file__).with_name("middle-act-heist-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
