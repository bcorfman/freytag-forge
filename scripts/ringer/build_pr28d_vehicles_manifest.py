"""Ringer manifest: PR28d engine fix (vehicle targets left to boarding)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr28d-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK walk-leaves-vehicles. The engine route walk added in `_prepare_route_walk` (storygame/runtime/draft_turn.py) now also fires for 'Go to the truck.' and similar, which breaks the existing automatic boarding: tests/test_draft_vehicle_seat.py::test_the_reply_says_she_is_in_the_drivers_seat, ::test_going_to_the_truck_from_indoors_seats_her and ::test_a_walk_to_the_truck_with_no_listed_move_is_added now fail with 'fake model called after the case entries' (the walk moved her into the truck, so the boarding step no longer applies and a repair is requested). Fix: `_prepare_route_walk` must do nothing (return the command unchanged and no sentence) when the target place is a vehicle (`world.is_a(target, 'vehicle')`) or has a vehicle among its ancestors (`world.chain(target)`), or when the protagonist's current place is a vehicle or inside one. Vehicle journeys stay with the existing boarding and model path. Do not change anything else. Keep the diff to a few lines.\n\nFiles you may change: storygame/runtime/draft_turn.py only. Do not edit any test. All tests in the regression list must pass. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_draft_vehicle_seat.py tests/test_route_walk.py tests/test_boarding_already_seated.py tests/test_draft_travel.py tests/test_draft_travel_repair.py tests/test_draft_route_return.py tests/test_draft_group_move.py tests/test_draft_missing_move.py tests/test_closed_place_travel.py tests/test_reply_move_then_act.py tests/test_1a_movement.py tests/test_1a_complete_fixes.py tests/test_1a_five_run_fixes.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py tests/test_draft_repair.py tests/test_draft_finale_places.py"
A1 = "storygame/runtime/draft_turn.py"
NEW = "tests/test_route_walk.py"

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
    "run_name": "pr28d-vehicles",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-vehicles", S1, A1, NEW, R1, 1500),
    ],
}
Path(__file__).with_name("pr28d-vehicles-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
