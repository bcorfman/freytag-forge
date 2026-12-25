"""Ringer manifest: PR31 engine fix (Frank from the side yard and the seat wording)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr31-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK people-elsewhere-ancestor. `World.people_elsewhere(observer_id, ids, areas)` in packages/worldkeeper/src/worldkeeper/model.py returns visible people in the given areas other than the observer's own area. A person standing in a wider place that CONTAINS the observer's area (the observer is in the side yard, the person is in the outside area that holds the side yard) is wrongly counted as elsewhere, so a neighbour at the fence is refused with 'From here, Claire could only call out.' Fix: a person whose area is an ancestor of the observer's area (use `self.chain(observer_area)`, the parents of an area, excluding the area itself) is not elsewhere. People in the observer's own area, in a smaller place inside it, or in an unrelated part of the map behave exactly as before. Keep the change to a couple of lines. Add nothing else.\n\nFiles you may change: packages/worldkeeper/src/worldkeeper/model.py only. The red tests packages/worldkeeper/tests/test_people_elsewhere_ancestor.py and tests/test_frank_from_the_side_yard.py are written: do NOT edit them; all must pass, and so must every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "packages/worldkeeper/tests/test_people_elsewhere_ancestor.py packages/worldkeeper/tests/test_people_named_by_descriptor.py tests/test_frank_from_the_side_yard.py tests/test_people_elsewhere_endings.py tests/test_people_elsewhere_lines.py tests/test_people_elsewhere_group_grammar.py tests/test_people_elsewhere_scoped_names.py tests/test_people_in_other_places.py tests/test_already_shown_elsewhere_lines.py tests/test_1a_five_run_fixes.py tests/test_1a_staged_room.py"
A1 = "packages/worldkeeper/src/worldkeeper/model.py"
NEW = "packages/worldkeeper/tests/test_people_elsewhere_ancestor.py tests/test_frank_from_the_side_yard.py"

S2 = COMMON + "TASK walk-seat-wording. In storygame/runtime/draft_turn.py `_prepare_route_walk` adds one instruction line for the model on walk turns: '{Protagonist} walked from {origin} to {destination} on this command. Show the walk and her arrival in the story text, and do not say she was already there.' When the walk boarded her into a vehicle (she ends in the vehicle's driver seat), the model sees her already seated and writes contradictions such as 'Claire gets out of the driver's seat and walks from the kitchen to her truck'. Fix the wording for that case only: when she ended aboard a vehicle, the line must say she walked from the origin to the vehicle and is now in the seat she ended in: '{Protagonist} walked from {origin phrase} to {vehicle name} on this command and is now in {seat phrase}. Show the walk and her getting in, and do not say she was already there or that she gets out.' where {seat phrase} reads like the story's own seat wording (for the driver seat 'the driver's seat': use the seat entity's name with its article as `_place_phrase` writes places, or the plain name). The existing tests (walked from the kitchen to ... and the word already) must still pass, and the new test needs both 'walked from the kitchen to' and 'now in the driver's seat' in one line. Place walks (no vehicle) keep today's wording exactly. Keep the diff small.\n\nFiles you may change: storygame/runtime/draft_turn.py only. The red tests in tests/test_route_boarding.py and tests/test_route_walk.py are written: do NOT edit them; all must pass, and so must every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R2 = "tests/test_route_boarding.py tests/test_route_walk.py tests/test_draft_vehicle_seat.py tests/test_draft_missing_move.py tests/test_boarding_already_seated.py tests/test_boarding.py tests/test_draft_travel.py tests/test_1a_departure_hold.py tests/test_1a_movement.py tests/test_1a_staged_room.py"
A2 = "storygame/runtime/draft_turn.py"
NEW2 = "tests/test_route_boarding.py tests/test_route_walk.py"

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
    "run_name": "pr31-frank-seat",
    "workdir": WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-frank", S1, A1, NEW, R1, 900),
        task("a-seat", S2, A2, NEW2, R2, 900),
    ],
}
Path(__file__).with_name("pr31-frank-seat-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
