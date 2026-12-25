"""Ringer manifest: PR30 engine fix (arrival line)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr30-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK walk-arrival-line. The route walk (`_prepare_route_walk` in storygame/runtime/draft_turn.py) moves the protagonist before the model replies, so the model sees her already at the destination and writes flat prose such as 'Kristin is already in the driver's seat, so she does not need to go out to it'. Fix: when the walk moved her this turn (the stop place differs from the origin, whether she reached the target, boarded the vehicle, or stopped short), add one instruction line to the model's request telling it she just walked there. Mechanism: `_prepare_piece` builds `payload` (with an `instructions` list) and then optionally appends cue lines to `payload[\"instructions\"]` for the cue; add the walk's line the same way (append it to the instructions list of the request payload, after the existing lines, only on walk turns). Have `_prepare_route_walk` return the line as a third value (None when she did not move) and carry it to `_prepare_piece`; update its call site and nothing else that calls it. Line wording (plain, 12th-grade level, one sentence, no story ids): '{Protagonist} walked from {origin phrase} to {destination phrase} on this command. Show the walk and her arrival in the story text, and do not say she was already there.' where {Protagonist} is `fixed_actor_name(setup_state, protagonist)`, {origin phrase} and {destination phrase} come from `_place_phrase` (for a vehicle destination use the vehicle's own name from `world.name(vehicle_id)`; for the origin use the phrase of the place she started in), so the tests find 'walked from the kitchen to the side yard' and 'walked from the kitchen to' plus the word 'already'. No line when she did not move, when the walk did nothing, or when she stays because a person or a closed place stopped her at the origin. Keep the diff small.\n\nFiles you may change: storygame/runtime/draft_turn.py only. The tests in tests/test_route_boarding.py and tests/test_route_walk.py are written: do NOT edit them; all must pass, and so must every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_route_boarding.py tests/test_route_walk.py tests/test_draft_vehicle_seat.py tests/test_draft_missing_move.py tests/test_boarding_already_seated.py tests/test_boarding.py tests/test_draft_travel.py tests/test_draft_travel_repair.py tests/test_draft_route_return.py tests/test_draft_group_move.py tests/test_closed_place_travel.py tests/test_reply_move_then_act.py tests/test_1a_movement.py tests/test_1a_departure_hold.py tests/test_1a_staged_room.py tests/test_1a_five_run_fixes.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py"
A1 = "storygame/runtime/draft_turn.py"
NEW = "tests/test_route_boarding.py tests/test_route_walk.py"

def check(key: str, allowed_src: str, new: str, reg: str, budget: int) -> str:
    allowed_src_case = "|".join(allowed_src.split())
    return f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/{key}.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in
    {allowed_src_case}) ;;
    {'|'.join(new.split())}) echo "red test file must not be edited: $f"; exit 1;;
    tests/*.py) ;;
    *) echo "file not allowed: $f"; exit 1;;
  esac
done
git diff --cached HEAD --stat -- {new} | grep . && {{ echo "red tests were edited"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$')
.venv/bin/python -m ruff format --check $pyfiles
.venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 5 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 5 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le {budget} ] || {{ echo "check took $elapsed s, budget {budget} s"; exit 1; }}
echo "ok in $elapsed s"
"""


def task(key: str, spec: str, allowed_src: str, new: str, reg: str, budget: int) -> dict:
    return {
        "key": key,
        "task_type": "code-fix",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": 3000,
        "check_timeout_s": 1800,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr30-arrival",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-arrival", S1, A1, NEW, R1, 1500),
    ],
}
Path(__file__).with_name("pr30-arrival-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
