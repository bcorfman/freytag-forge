from common import *

# Owner, 2026-12-16: the card's contents now need the laptop in reach; old tests still expect otherwise.
FILES = ("tests/test_cloudflare_transport.py tests/test_journey_prefix_equivalence.py "
         "tests/story_source/test_cli_edit_addresses.py")
LINE = ("$player recovers $friend's $key_evidence.noun from beneath the drawer. She takes it out to her truck and reads "
        "the files on her laptop. The card identifies the federal emergency program as the $federal_program, which was "
        "preparing to choose who remains.")
SPEC = PREAMBLE + r'''TASK FLOW-FIX. Small and quick: no new source code.
Rule now in the story (keep it): the memory card's two discoveries in scene 1A (read the files; play the damaged recording) need player_laptop within the player's reach.
A. 13 tests fail because their setup lets the card be read or played with no laptop in reach: run .venv/bin/python -m pytest -q -n 0 ''' + FILES + r'''. Change only each test's SETUP so the laptop is with the player (for example move player_laptop to the player the way that test builds its state); keep every assertion as strong as it is. Do not change the story reach rule or any file under storygame/.
B. The stall text of fact federal_program_known was garbled. Through the story CLI set its delivery fallback_text to exactly: ''' + LINE + r'''
Then `.venv/bin/python -m storygame.runtime.entry_snapshots write`. Re-freeze the step4-run files only if a rebuild differs (see below). Do not run the whole suite or the mutation gate.
''' + REFREEZE_SPEC
CHECK = r'''set -eu
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
.venv/bin/ruff check .
grep -q 'reads the files on her laptop. The card identifies' data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "the fallback text was not set to the sentence given"; exit 1; }
[ -z "$(git status --porcelain -- storygame packages)" ] || { echo "source code must not change"; exit 1; }
$PY .plans/new-game-plan/truck-flow-repro.py > /tmp/flowfix-repro.log 2>&1 || { grep -v '^ ' /tmp/flowfix-repro.log; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 ''' + FILES + r''' tests/test_draft_vehicle_seat.py tests/test_entry_snapshots.py tests/test_markdown_story_package.py tests/test_narration_safety.py tests/test_package_view_scope.py tests/test_1a_research_files_eligibility.py > /tmp/flowfix.log 2>&1 || { tail -40 /tmp/flowfix.log; exit 1; }
tail -2 /tmp/flowfix.log
rm .venv
git add -A
git diff --cached > /home/bcorfman/dev/ringer-work/flowfix/flowfix.patch
extra=$(git diff --cached --name-only | grep -v -E '^tests/|^data/stories/continuity-initiative/|^\.plans/new-game-plan/step4-run/' || true)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
'''
m = {"run_name": "m-fixes-flowfix", "repo": REPO, "workdir": "/home/bcorfman/dev/ringer-work/flowfix", "max_parallel": 1, "worktrees": True,
     "tasks": [{"key": "flowfix", "engine": "codex", "model": "gpt-5.6-luna", "engine_args": ["-c", "model_reasoning_effort=medium"],
                "task_type": "code-fix", "max_attempts": 2, "timeout_s": 1200, "check_timeout_s": 700,
                "verified": "Card tests carry the laptop and the stall text reads properly", "spec": SPEC, "check": CHECK}]}
json.dump(m, open(f"{REPO}/scripts/ringer/mfix-flowfix-manifest.json", "w"), indent=2)
