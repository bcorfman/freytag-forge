"""Ringer manifest: a command about a person in another place gets a located answer (owner, 2026-12-23)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/people-elsewhere-narrow"
NEW_TESTS = "tests/test_people_in_other_places.py packages/worldkeeper/tests/test_people_named_by_descriptor.py"
REGRESSION = "packages/worldkeeper/tests tests/test_draft_*.py tests/test_place_scoped_feed.py"

SPEC = f"""Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files. You may edit ONLY these two files: storygame/runtime/draft_turn.py and storygame/runtime/draft_fallback.py. Do not edit tests, data/, docs/, scripts/, packages/ or .plans/.

CONTEXT. The engine answers a player command that names only people who stand in another reachable place (for example an officer at the front door while the player is in the kitchen) with a fixed line and NO model call. This is `_people_elsewhere_ids` / `_people_elsewhere_result` in storygame/runtime/draft_turn.py and `people_elsewhere_line` in storygame/runtime/draft_fallback.py. A review found it fires on too many commands. Fix these points, all of them:

1. CLOSE-CONTACT ONLY. In `_people_elsewhere_ids` replace the "any command without a travel word" test with: the command (after stripping a leading "please") must START with one of these verbs (whole word, case-insensitive): ask, question, interrogate, talk, speak, tell, show, give, hand, pass, take, grab, search, frisk, help, push, pull, hit, stop, calm, comfort, hug. AND it must contain none of these channel/signalling words (whole words, case-insensitive): radio, phone, call, intercom, speaker, speakers, shout, yell, wave, signal, whistle, gesture, watch, look, listen, observe, and the two-word phrase "over the". Keep the travel-word exemption but change its list to: go, walk, run, head, step, move, follow, approach, leave, exit, enter, return, drive, climb, cross, open, lead, guide, join, meet, chase, and the phrase "catch up". REMOVE the word "outside" from it (it describes a place, not a movement). Keep every other existing condition (companions, authored-claim people, own-area things).
2. WORDS THAT SAY WHERE THE PERSON IS must not defeat it. Today `named_in_scope - named_elsewhere` being non-empty sends the command to the model. Before that check, drop from `named_in_scope`: (a) the id of each named-elsewhere person's own area, and (b) every entity whose `world.area(...)` equals a named-elsewhere person's area. So "Question the officer at the front door." and "Question the officers outside the house." are still answered by the engine. Entities that are in the PROTAGONIST's area still send the command to the model.
3. THE LINE (`people_elsewhere_line`): (a) Subject name: for each person use `bearing_name(state, id)`, EXCEPT when the person's `world.names(id)` contains aliases: then prefer an alias that starts with "the " (use the shortest such alias), otherwise keep `bearing_name`. For the 1A officer this must give "The officer is outside the house, by the front door." (b) Locations: give one clause per DISTINCT area. When all named people share an area keep the current wording "{{Names}} {{is|are}} {{area}}, {{place text}}." When they are in different areas write "{{Name1}} is {{area1}}, {{place1}}, and {{Name2}} is {{area2}}, {{place2}}." (any number, joined with ", and " before the last; drop ", {{place}}" when place text is None). (c) Second sentence rotates with `state.turn_index % 3`: 0 -> "{{P}} would have to go there to do that.", 1 -> "Not from here. {{P}} would have to go over.", 2 -> "From here, {{P}} could only call out." where P is the protagonist name as now. Use no pronouns.

TESTS (already written and committed; do NOT edit them): {NEW_TESTS}. All must pass. These must keep passing unchanged: {REGRESSION}.
"""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/people-elsewhere-narrow.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/runtime/draft_turn.py|storygame/runtime/draft_fallback.py) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
git diff --cached HEAD -U0 -- storygame/runtime/draft_turn.py storygame/runtime/draft_fallback.py packages | grep -E '^\\+' | grep -v '^+++' | grep -i -E "officer|Delgado|federal" && {{ echo "engine code must not name the story's officer"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$')
.venv/bin/python -m ruff format --check $pyfiles
.venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 --tb=short {NEW_TESTS} > {WORK}/out/new.txt 2>&1 || {{ tail -60 {WORK}/out/new.txt; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 --tb=short -rs {REGRESSION} > {WORK}/out/reg.txt 2>&1 || {{ tail -80 {WORK}/out/reg.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 600 ] || {{ echo "check took $elapsed s, budget 600 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "people-elsewhere-narrow",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "people-elsewhere-narrow",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/people-elsewhere-narrow.patch"],
            "verified": "The new red tests pass, regression suites pass, only the two allowed files changed, ruff clean.",
        }
    ],
}
Path(__file__).with_name("people-elsewhere-narrow-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
