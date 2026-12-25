"""Ringer manifest: PR28b engine fix (World.walk_stop and the blocks_passage mark)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr28b-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK walk-stop-and-blocks-passage. Two small pieces. (1) In packages/worldkeeper/src/worldkeeper/model.py add `World.walk_stop(self, origin_id, hops, *, closed, blockers)` returning a 3-tuple `(last_id, reason, cause_id)`. `hops` is the ordered tuple of area ids from `World.route`; `closed` is a frozenset of area ids that are shut; `blockers` is a frozenset of entity ids (people or groups) that stop a walk through the place where they stand. Walk the hops in order. Before entering a hop: if the hop is in `closed`, stop with reason 'closed' and cause = that hop; else if any blocker is currently standing in that hop (use the blocker's `self.area(blocker_id)` and compare with the hop id; ignore blockers that do not exist), stop with reason 'person' and cause = that blocker's id (if several, the smallest id). `last_id` is the last hop entered, or `origin_id` when the first hop is blocked. A blocker standing in the origin place does NOT stop her. When every hop is entered return `(last hop, None, None)`; with no hops return `(origin_id, None, None)`. Read packages/worldkeeper/tests/test_walk_stop.py for the exact cases. (2) The authored mark `blocks_passage` (optional boolean, default false) on a story entity: add it to the entity base used by characters and groups in storygame/story_package/models.py (a StrictBool field named blocks_passage), accept it as a key for characters and groups in storygame/story_source/l1_root.py (`_CHARACTER_KEYS` and wherever groups' keys are listed) with a boolean-only check so 'sometimes' is rejected with an error that names blocks_passage, and carry it through the builder in storygame/story_source/c_world.py. Add `passage_blockers(package) -> frozenset[str]` to storygame/runtime/world_model.py returning the ids of every entity with the mark set to true. No story data changes in this task.\n\nFiles you may change: packages/worldkeeper/src/worldkeeper/model.py, storygame/story_package/models.py, storygame/story_source/l1_root.py, storygame/story_source/c_world.py, storygame/runtime/world_model.py. The red tests packages/worldkeeper/tests/test_walk_stop.py and tests/test_blocks_passage.py are written: do NOT edit them; all their tests must pass. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "packages/worldkeeper/tests/test_walk_stop.py packages/worldkeeper/tests/test_route.py packages/worldkeeper/tests/test_scene_view.py tests/test_blocks_passage.py tests/test_place_reached_through.py tests/test_markdown_story_package.py tests/test_story_golden.py tests/test_closed_place_travel.py tests/test_draft_travel.py"
A1 = "packages/worldkeeper/src/worldkeeper/model.py storygame/story_package/models.py storygame/story_source/l1_root.py storygame/story_source/c_world.py storygame/runtime/world_model.py"
NEW = "packages/worldkeeper/tests/test_walk_stop.py tests/test_blocks_passage.py"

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
    "run_name": "pr28b-walk",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-walk", S1, A1, NEW, R1, 900),
    ],
}
Path(__file__).with_name("pr28b-walk-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
