"""Ringer manifest: PR29b engine fix (boarding as a route walk)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr29b-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK boarding-as-route-walk. Going to her own vehicle on foot is a route: out to where the vehicle stands, then into its driver seat, and it can be interrupted. Today `_prepare_route_walk` (storygame/runtime/draft_turn.py) deliberately does nothing for vehicles, and boarding happens later in `_automatic_boarding_change` (storygame/runtime/draft_judge.py) after the model replies. Extend `_prepare_route_walk` to walk boarding. Foot commands only: use the existing `_command_vehicle(command, world, protagonist)` in storygame/runtime/draft_judge.py (move it into storygame/runtime/draft_repair.py if importing it would be circular, keep a re-export so existing imports still work) to find the vehicle; commands like 'Drive to the park.' or 'Look at the truck.' return None and must be left alone exactly as today. Do nothing (return the command unchanged and no sentence) when the protagonist is already aboard the vehicle (`world.vehicle_aboard(protagonist)` is not None) or inside any vehicle, or the vehicle's area is not in `reachable_places(state)[0]`, or the scene has route_walk false. Otherwise: area_hops = world.route(origin, world.area(vehicle), reached_through_map(package)) when origin differs from the vehicle's area, else (); hops = (*area_hops, vehicle_id). stop = world.walk_stop(origin, hops, closed=..., blockers=passage_blockers(package, facts)) exactly as the place walk does; if the stop reached the end, len(hops) > 1 and `setup_engine.text_beat_due()` is true, the walk ends after the first hop with reason 'event' (so a due beat stops her outside the house). If she reaches the vehicle, move her with the same place Change the place walk uses but with the VEHICLE's name as the destination (this is exactly what `_automatic_boarding_change` produces, so the seat rules and driver seat apply); the command the model then sees is the original command unchanged. If she stops short at an area, move her there as the place walk does and rewrite the command to 'Go to {phrase}.' with `_place_phrase` (for the outside this reads 'Go to outside the house.'; the test pins exactly that string); if a person or a closed place stops her at the origin the command becomes 'Stay in {phrase}.'. Stop sentences are the same as the place walk's. `_automatic_boarding_change` must not add a second boarding: when the walk ran, the model's command is either unchanged-and-already-aboard (the existing `vehicle_aboard` guard already returns None) or rewritten so `_command_vehicle` returns None; verify with the tests, do not add flags unless needed. Keep the place walk behaviour identical. Story-agnostic: no story or place ids in code. Keep the diff focused.\n\nFiles you may change: storygame/runtime/draft_turn.py, storygame/runtime/draft_repair.py, storygame/runtime/draft_judge.py. The red test tests/test_route_boarding.py is written: do NOT edit it; all its tests must pass. If an existing test in the regression list fails only because it pinned the old boarding timing and the new behaviour is the intended one, you may edit that test file (say which in your final summary); otherwise do not edit tests. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_route_boarding.py tests/test_route_walk.py tests/test_draft_vehicle_seat.py tests/test_boarding_already_seated.py tests/test_boarding.py tests/test_draft_missing_move.py tests/test_draft_travel.py tests/test_draft_travel_repair.py tests/test_draft_route_return.py tests/test_draft_group_move.py tests/test_closed_place_travel.py tests/test_reply_move_then_act.py tests/test_1a_movement.py tests/test_1a_complete_fixes.py tests/test_1a_departure_hold.py tests/test_1a_staged_room.py tests/test_1a_five_run_fixes.py tests/test_people_in_other_places.py tests/test_draft_finale_places.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py tests/test_draft_repair.py"
A1 = "storygame/runtime/draft_turn.py storygame/runtime/draft_repair.py storygame/runtime/draft_judge.py"
NEW = "tests/test_route_boarding.py"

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
    "run_name": "pr29b-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-boarding", S1, A1, NEW, R1, 1500),
    ],
}
Path(__file__).with_name("pr29b-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
