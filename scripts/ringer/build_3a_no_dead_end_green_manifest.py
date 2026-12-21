"""Ringer manifest: update pinned tests for the 3A no-dead-end design (owner-approved 2026-12-21)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

FILES = [
    "tests/test_act2_knowledge_sources.py",
    "tests/test_markdown_story_package.py",
    "tests/test_middle_act_costs.py",
    "tests/test_pacing_links.py",
    "tests/test_pacing_links_story.py",
    "tests/test_scene_relative_pacing.py",
    "tests/test_richer_3a.py",
]

BODY = """WHAT CHANGED (already committed under data/stories/continuity-initiative/; read 3A.yaml, 3A.match.yaml, 3B.yaml, 3C.yaml to confirm before relying on it). Scene 3A no longer has a dead end:
- 3A turns changed from min 12 / nudge 13 / handoff 16 to min 13 / nudge 14 / handoff 17 (the single-text-per-turn rule needed one more turn).
- Recovery storylet SL-3A-K (reveal sl_3a_k) is now textless like SL-2C-E: its only variant has no text, no earn_when, claim id k_signal_recovery_ready (world-only) plus extra claim k_sl_3a_k_route_effects, both delivered by the beat signal_recovery_3a. The claim k_sl_3a_k_r1 and its match entry no longer exist. The text moved into beats.
- New beats in 3A: friend_sees_player_3a (turn 3), treatment_wing_sealed_3a (turn 10; a runner brings the one-use authorization if the player has no codes; sets military_override_codes_available and official_left_behind), reunion_under_fire_3a (turn 12), signal_nudge_3a (turn 12, now sets the new fact signal_last_call_given instead of signal_recovery_ready), signal_recovery_3a (turn 13, now when signal_window_missed and signal_last_call_given, carries the text 'keys the signal herself ... two blocks', sets signal_recovery_ready and detention_uprising_started and blocks_sealed_late, delivers k_signal_recovery_ready and k_sl_3a_k_route_effects). signal_window_3a text no longer says the signal is given. detention_lockdown_3a gained two guarded lines. New facts: friend_sighted, official_left_behind, reunion_deferred, signal_last_call_given.
- SL-3A-D r2 text now says 'The senior official ... framed proves ...'. 3B entry_additions and the 3C ending additions gained entries for official_left_behind, reunion_deferred and antagonist_framed_officials_known.

HOW EACH FAILING TEST MOVES (update every test to the new intended state, never weaken):
- tests/test_middle_act_costs.py: the two tests on signal_window_3a text and on SL-3A-K text. The window beat now carries last-call text with 'Josephine' or '$friend' and the radio or key but NOT the signal being given; the recovery text ('keys the signal herself', 'two blocks', Josephine or $friend) lives in the beat signal_recovery_3a, and the SL-3A-K variant has no text. Rewrite them to assert exactly that, keeping the intent (the cost is two blocks sealed; Josephine gives it herself).
- tests/test_pacing_links_story.py: it currently pins a reported gate problem about signal_recovery_3a and k_sl_3a_k_r1. That problem is gone; the real story now reports NO pacing-link problems. Change the expectation to an empty list. This is the one place where pinning a problem is wrong: never pin a reported problem.
- tests/test_pacing_links.py: unlinked pressure item count is now 13 (two more textless recovery claims); update the number and keep the other assertions.
- tests/test_scene_relative_pacing.py: 3A is now (13, 14, 17); update only that entry.
- tests/test_richer_3a.py test_3a_reveal_ids_and_dependencies_are_unchanged: drop k_sl_3a_k_r1 from the expected ids and its dependency row; add nothing else.
- tests/test_act2_knowledge_sources.py and tests/test_markdown_story_package.py: the realization operations for SL-3A-K now include signal_recovery_ready instead of the old pair (read the actual compiled operations and confirm they follow from the commits listed in 3A.yaml), and the reviewed authored-handoff-candidate set loses k_sl_3a_k_r1 (and gains nothing, since the new claims are world-only); also check the heading counts.
"""

GENERAL = open(Path(__file__).with_name("general_spec.txt")).read()

task = c.green_task("nde-green", FILES, BODY + "\n" + GENERAL, timeout_s=2400, flags="--run-in-flux")
task["check_timeout_s"] = 1200
manifest = {"run_name": "3a-no-dead-end-green", "workdir": c.WORK, "max_parallel": 1, "worktrees": True, "repo": c.REPO, "tasks": [task]}
Path(__file__).with_name("3a-no-dead-end-green-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
