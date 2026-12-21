"""Ringer manifest: red tests for the middle-act pressure and cost pass (2C carts, 3A signal, 3B relay, readers)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

BODY = """FIRST read tests/test_middle_act_heist.py (the model for helpers: PACKAGE, _source_scene, _reveal, _route, fact lookups) and .plans/middle-act-redesign/work-units.md sections U7, U8, U9. Then write ONE new file tests/test_middle_act_costs.py. Reuse the helper style of the heist file by copying the small helpers you need (do not import from the other test file). Write at least one test per rule below; each must fail today on an assert, never on an import or key error: use `.get(...)`, `next(..., None)` and `assert x is not None` style lookups so a missing thing fails an assert.

The rules (none of this is in the story yet):

A. Scene 2C, carts clock (U7):
1. Scene 2C has a beat `carts_rolling_2c` at turn 3 with a verbatim say text that mentions "carts" and "latch", whose `when` requires each of `case_kept`, `case_handed_over` and `case_swapped` to be false (so it only fires while the player has not chosen), and that sets the declared fact `carts_rolling_seen`.
2. Every variant of the recovery storylet SL-2C-E (reveal id `sl_2c_e`) asserts `carts_gone` (look at `commits` in the source variants, and at the compiled route realizations' assert operations).
3. Scene 3A `entry_additions` has an entry whose `when` is exactly `carts_gone` and whose text mentions "carts"; and the 3A `entry_additions` entry for `detention_sectors_sealed` no longer mentions "carts" (the carts line moved to the carts_gone entry).

B. Scene 3A, the signal clock (U8):
4. Scene 3A has an incident with id `i_3a_signal` whose `reveal` is `sl_3a_c`, whose `outcomes` are exactly [r1, r2], whose `recovery` is `sl_3a_k`, and whose `missed_window` is the beat `signal_window_3a`.
5. Beat `signal_window_3a` exists in 3A at a turn greater than the latest_turn of storylet SL-3A-C's window, with a verbatim say text mentioning "Josephine" and "signal"; it sets the declared fact `signal_window_missed`.
6. A recovery storylet SL-3A-K (reveal `sl_3a_k`, exactly one variant r1) exists, only available when `signal_window_missed` is true, and asserts both `detention_uprising_started` and the new fact `blocks_sealed_late`. Its text mentions "Josephine" and "signal" and says two blocks stay shut.
7. The earn_when of SL-3A-C variant r1 no longer contains "Players may lead" and does contain the words "signal" and "radio".
8. Scene 3B `entry_additions` has an entry whose `when` is `blocks_sealed_late`; the 3C ending `additions` has an entry whose `when` includes `blocks_sealed_late`.
9. The compiled package keeps `command_levels_assault_underway` reachable: scene 3A's exit t_3a_3b still exists and some storylet or beat in 3A asserts every fact it needs (assert the SL-3A-K recovery path reaches `detention_uprising_started`, which is what SL-3A-C asserts today).

C. Scene 3B, the relay cost (U9, owner decision 7):
10. Scene 3B has a beat `relay_drop_3b` at a turn after `relay_power_3b`, verbatim say text mentioning "theorist" (the story-variable form `$theorist` is fine) and "relay", with `when` requiring `relay_power_failing` true, that sets the declared fact `theorist_hurt_at_relay`.
11. The confession stays whole: no storylet or beat in 3B that asserts `theorist_hurt_at_relay` also asserts or unsets `theorist_confession_available`, and storylet SL-3B-C's variants still assert `theorist_confession_available`.
12. Scene 3C ending `additions` has an entry whose `when` includes `theorist_hurt_at_relay`, and its text mentions "relay".

D. The plate and the knock-out as costs people can see (V4):
13. Scene 3B `entry_additions` has an entry whose `when` includes `theorist_name_kept` and whose text mentions "plate".
14. Scene 3B `entry_additions` has an entry whose `when` includes `tech_knocked_out` and whose text mentions "badge" and mentions "Josephine" (as `$friend` is also fine: accept either the literal word or the variable `$friend`).

E. Class guard extended (heist-revision.md Tests item 1):
15. For scenes 3A and 3B, no storylet's `earn_when` or `intent` (all variants, source yaml) contains a device word from this list as a whole word, case-insensitive: terminal, console, screen, uplink, queue, upload, monitor, log. Exempt exactly the (scene, storylet_id) pairs that fail today for a reason that is NOT a story change you are asked to make, listed in one named constant with a comment saying why; if a failing one is the console in SL-3B-A or the Director's channel in SL-3B-D, do NOT exempt it (those are the targets). Make the test parametrized by scene and storylet so each failure names its storylet.

F. Decision prose and facts:
16. Every new fact named above (`carts_rolling_seen`, `signal_window_missed`, `blocks_sealed_late`, `theorist_hurt_at_relay`) is declared in the facts of the scene named (2C, 3A, 3A, 3B respectively), and every new beat has a non-empty `say`.
"""

manifest = {
    "run_name": "middle-act-costs-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("costs-red", "tests/test_middle_act_costs.py", 12, BODY)],
}
Path(__file__).with_name("middle-act-costs-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
