from light import *

FILES = "tests/test_affordance_map.py tests/story_source/test_cli_add_name.py tests/test_late_scene_repro.py tests/test_scene_retire_adapter.py tests/test_story_names.py"
SPEC = r'''TASK FINALE-PINS (no real model or network call). Three finale changes were just merged into your tree (the evidence package and broadcast controls, the scene's own places listed first, the flood at turn 15). Five tests now fail: ''' + FILES + r'''
Run them first: .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 --tb=short <those files>. Fix ONLY these, all through the story CLI (`.venv/bin/python -m storygame.story_cli --story continuity-initiative ...`, then `.venv/bin/python -m storygame.runtime.entry_snapshots write`; long text through a Python subprocess with list arguments):
 1. `.venv/bin/python -m storygame.story_cli --story continuity-initiative names --check` fails: catalog.yaml `finale_evidence_package` is named "Josephine's evidence package". Name it with the variable the way `friend_phone` is named (`$friend's evidence package`), keep the scoped alias `evidence package`. The check must print nothing and exit 0.
 2. Scene 3C's placements wrongly put `executive_desk` at broadcast_chamber (and list it in the scene's things). The desk belongs to 3B's executive office and must stay where it was. Remove it from 3C's things and placements; tests/test_scene_retire_adapter.py::test_a_thing_in_a_place_the_player_can_still_walk_to_stays must pass unchanged.
 3. tests/test_late_scene_repro.py pins the alias map: add the three new aliases (evidence package, networks, news networks) the new declarations add.
 4. tests/test_affordance_map.py pins recorded findings: the new declarations add findings for finale_evidence_package and route_clue at gate t_1c_2a:facility_infiltration_needed. Read what each finding says. If it is the same kind of finding the list already records for other things, update the recorded list. If it shows a real mistake in the new story declarations, fix the story instead and say what.
Then rebuild the frozen request files if they changed (see RE-FREEZE below). This is ONE change: fix nothing else; do not weaken a test of behaviour that stays. In your final message say what each failing test was and what you changed.

''' + REFREEZE_SPEC + "\nEdit only: data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale).\n"
CHECK = r'''timeout 400 $PY -m pytest -q -p no:cacheprovider -n 8 ''' + FILES + r''' tests/test_draft_finale_evidence.py tests/test_draft_finale_places.py tests/test_draft_finale_flood.py > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
$PY -m storygame.story_cli --story continuity-initiative names --check || { echo "names check fails"; exit 1; }
[ -z "$(git status --porcelain -- frontend storygame packages)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN
light("finale-pins", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "The finale's story passes the names check and the old tests agree with it", [])
