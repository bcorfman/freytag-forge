"""Ringer manifest: PR28a engine fix (World.route and the reached_through place field)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr28a-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK route-and-reached-through. Two pieces, both small. (1) In packages/worldkeeper/src/worldkeeper/model.py add `World.route(self, origin_id, target_id, reached_through)` returning a tuple of area ids: the ordered places a walker passes through, ending at the target. `reached_through` is a mapping from an area id to the area id that must be passed first. Rules: return () when origin or target is not an existing area or they are equal. Hops for a target T: first, if T has an entry R in reached_through and R is not the origin and the origin is not inside R, the hops of route(origin, R) come first (guard against loops: never visit the same area twice, so a loop in the map still ends); then the ancestors of T (use self.chain(T), outermost first) that are areas and do not contain the origin and are not the origin itself; then T. Drop duplicates, keeping the first occurrence. Examples (house > kitchen, back_hall; outside > side_yard, truck > driver_seat; reached_through {side_yard: back_hall}): route(kitchen, side_yard) = (back_hall, outside, side_yard); route(kitchen, driver_seat, {}) = (outside, truck, driver_seat); route(kitchen, back_hall, {}) = (back_hall,); route(back_hall, side_yard, map) = (outside, side_yard); route(side_yard, kitchen, {}) = (house, kitchen). Read packages/worldkeeper/tests/test_route.py for the exact cases. (2) The authored place field `reached_through` (an optional place id), plumbed exactly like `closes_when` but naming a place: add it to `Location` in storygame/story_package/models.py (`reached_through: str | None = Field(default=None, pattern=_ID)`), to `_PLACE_KEYS` and the id-reference checks in storygame/story_source/l1_root.py where closes_when and parent are handled, to the place builder in storygame/story_source/c_world.py (raise ValueError(f\"place '{place_id}' reached_through names unknown place '{value}'\") when the id is not a declared place). Add `reached_through_map(package) -> dict[str, str]` to storygame/runtime/world_model.py returning {place id: reached_through} for every location that sets it. No story data changes in this task.\n\nFiles you may change: packages/worldkeeper/src/worldkeeper/model.py, storygame/story_package/models.py, storygame/story_source/l1_root.py, storygame/story_source/c_world.py, storygame/runtime/world_model.py. The red tests packages/worldkeeper/tests/test_route.py and tests/test_place_reached_through.py are written: do NOT edit them; all their tests must pass. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "packages/worldkeeper/tests/test_route.py packages/worldkeeper/tests/test_scene_view.py tests/test_place_reached_through.py tests/test_markdown_story_package.py tests/test_story_golden.py tests/test_closed_place_travel.py tests/test_draft_travel.py tests/test_1a_movement.py"
A1 = "packages/worldkeeper/src/worldkeeper/model.py storygame/story_package/models.py storygame/story_source/l1_root.py storygame/story_source/c_world.py storygame/runtime/world_model.py"
NEW = "tests/test_place_reached_through.py packages/worldkeeper/tests/test_route.py"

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
        "timeout_s": 2400,
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr28a-route",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-route", S1, A1, NEW, R1, 900),
    ],
}
Path(__file__).with_name("pr28a-route-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
