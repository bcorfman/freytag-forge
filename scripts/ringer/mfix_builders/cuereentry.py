from light import *

# Owner, 2026-12-18: nightly-only failure. The 1A first hint for federal_program_known now carries skip_cue_when, so
# "Search the drawer." (which opens the drawer and shows the initials) no longer starts a cue stage.
SPEC = r'''TASK CUEREENTRY (no model or network call). tests/test_cue_escalation.py::test_scene_reentry_clears_cues_and_allows_a_new_escalation is marked nightly (PR CI skips it), and it fails in the nightly run: after the scene is re-entered, `engine.turn("Search the drawer.")` followed by twelve "Inspect the workstation." turns and one more no longer gives `cue_stages == (CueStage(fact_id=FACT_ID, stage=2, last_turn=28, visit_entered_at=14),)`; it gives `()`. Reproduce: .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 --run-nightly --no-cov tests/test_cue_escalation.py::test_scene_reentry_clears_cues_and_allows_a_new_escalation

Suspected cause (verify it, do not assume): since commit 9c8c46ac the 1A delivery for federal_program_known has `skip_cue_when` (see data/stories/continuity-initiative/source/scenes/1A.yaml, the `federal_program_known` fact's delivery, and storygame/ code that reads `skip_cue_when`), and "Search the drawer." now opens the drawer and shows the KMS initials, so the first hint is skipped and the stage numbers shift. Read how the sibling tests in the same file reach their first escalation without opening the drawer.

THE CHANGE: test only. Keep what the test proves (leaving the scene and re-entering it clears the cue state, and a new first hint then a stage-2 escalation can happen on the new visit). Replace the first post-reentry command with one that does not open the drawer or show the initials, keeping the turn arithmetic consistent, and update the expected `last_turn`/`visit_entered_at` only if the real values change because of the command count; say exactly what you changed and why. Do NOT weaken the assertions (the exact CueStage and delivered_cue_ids checks stay). If after this the escalation genuinely cannot happen because of a real engine or story defect, stop: change nothing, and say so plainly in your final message with the evidence. Edit only tests/test_cue_escalation.py. No storygame, story-data or fixture edits.
'''
CHECK = r'''timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --run-nightly --no-cov tests/test_cue_escalation.py > $W/out/ce.log 2>&1 || { tail -30 $W/out/ce.log; exit 1; }
tail -1 $W/out/ce.log
[ -z "$(git status --porcelain -- data storygame)" ] || { echo "story data or runtime changed"; exit 1; }
'''
light("cuereentry", SPEC, CHECK, r"^tests/test_cue_escalation\.py$", "The scene re-entry cue test no longer relies on the drawer opening", [])
