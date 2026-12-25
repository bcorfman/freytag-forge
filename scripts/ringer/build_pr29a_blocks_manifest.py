"""Ringer manifest: PR29a engine fix (blocks_passage_when)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr29a-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK blocks-passage-when. A character or group may block passage only while a story fact is true. Today `blocks_passage: bool` (default False) exists on Npc and Group in storygame/story_package/models.py, is accepted by storygame/story_source/l1_root.py, and `passage_blockers(package)` in storygame/runtime/world_model.py returns the marked ids. Add an optional typed field `blocks_passage_when: str | None` (default None, id pattern like `closes_when` on Location in the same models.py) on both Npc and Group; accept it in l1_root.py on characters and groups exactly as `closes_when` is accepted on places (string with the id pattern); and in storygame/story_source/c_world.py, next to the existing `closes_when` check, raise ValueError(\"character '<id>' blocks_passage_when names unknown fact or scene entry '<fact>'\") (use the word group instead of character for groups) when the fact id is not in `fact_ids`. Change `passage_blockers` to `passage_blockers(package, facts)` where facts is a FactStore: it returns the ids of characters and groups with blocks_passage true, plus those whose blocks_passage_when fact is true in `facts` (reuse the module's `_true(facts, fact_id)` helper). Update the one call site in storygame/runtime/draft_turn.py (`_prepare_route_walk`) to pass `setup_state.facts`. Then edit data/stories/continuity-initiative/source/catalog.yaml: in the `officer:` character replace the line `    blocks_passage: true` with `    blocks_passage_when: patrol_in_house` (keep indentation; leave `corridor_guards` as is); do not edit any other data file or snapshot. Story-agnostic: no story ids in code. Keep the diff focused.\n\nFiles you may change: packages/worldkeeper/** is NOT needed; change only storygame/story_package/models.py, storygame/story_source/l1_root.py, storygame/story_source/c_world.py, storygame/runtime/world_model.py, storygame/runtime/draft_turn.py and data/stories/continuity-initiative/source/catalog.yaml. The red test tests/test_blocks_passage.py is written: do NOT edit it; all its tests must pass. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_blocks_passage.py tests/test_place_reached_through.py tests/test_route_walk.py tests/test_closed_place_travel.py tests/test_draft_travel.py tests/test_draft_vehicle_seat.py tests/test_draft_short_move_repair.py"
A1 = "storygame/story_package/models.py storygame/story_source/l1_root.py storygame/story_source/c_world.py storygame/runtime/world_model.py storygame/runtime/draft_turn.py data/stories/continuity-initiative/source/catalog.yaml"
NEW = "tests/test_blocks_passage.py"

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
    "run_name": "pr29a-blocks",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-blocks-when", S1, A1, NEW, R1, 900),
    ],
}
Path(__file__).with_name("pr29a-blocks-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
