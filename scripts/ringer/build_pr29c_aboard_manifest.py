"""Ringer manifest: PR29c engine fix (keep her aboard)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr29c-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK keep-her-aboard. The route walk (`_prepare_route_walk` in storygame/runtime/draft_turn.py) now boards the protagonist into her vehicle before the model replies. If the model's reply then contains a `place` change that moves the protagonist somewhere that is not the vehicle or one of its seats (for example the command 'Go to the truck.' and a reply that says she 'walks outside' with a place change to the outside), that change currently takes her back out of the truck. Fix it: when the walk boarded her this turn, reply `place` changes for the protagonist whose destination is not the vehicle or one of its seats are dropped before the changes are applied, so she stays seated. Where: `_apply_reply_changes` in storygame/runtime/draft_judge.py builds `changes` from `reply.changes`; the walk's result is carried on `prepared.base` (see `_route_walk_text` and `_route_walk_repair_state` in draft_turn.py): carry a small extra entry on the same dict, e.g. `_route_walk_boarded` holding the vehicle id when the walk boarded her, set it in `_prepare_piece` alongside `_route_walk_text`, and read it in `_apply_reply_changes`. A reply that already moves her into the vehicle or its seat is unaffected, and so is every turn where the walk did not board her. Do not drop changes for anyone else and do not drop non-place changes. Story-agnostic. Keep the diff small (about 15 lines).\n\nFiles you may change: storygame/runtime/draft_turn.py, storygame/runtime/draft_judge.py. The failing test tests/test_draft_vehicle_seat.py::test_a_reported_walk_outside_still_seats_her is the red test: do NOT edit it; it must pass, and so must every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_draft_vehicle_seat.py tests/test_route_boarding.py tests/test_route_walk.py tests/test_draft_missing_move.py tests/test_boarding_already_seated.py tests/test_boarding.py tests/test_draft_travel.py tests/test_draft_travel_repair.py tests/test_draft_route_return.py tests/test_draft_group_move.py tests/test_closed_place_travel.py tests/test_reply_move_then_act.py tests/test_1a_movement.py tests/test_1a_departure_hold.py tests/test_1a_staged_room.py tests/test_1a_five_run_fixes.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py"
A1 = "storygame/runtime/draft_turn.py storygame/runtime/draft_judge.py"
NEW = "tests/test_draft_vehicle_seat.py"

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
    "run_name": "pr29c-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-aboard", S1, A1, NEW, R1, 1500),
    ],
}
Path(__file__).with_name("pr29c-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
