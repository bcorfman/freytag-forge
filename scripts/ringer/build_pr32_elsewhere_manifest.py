"""Ringer manifest: PR32 engine fix (Frank from the side yard and the seat wording)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr32-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK one-elsewhere-rule. Two places decide whether a person is 'elsewhere' from the observer. `World.people_elsewhere(observer_id, ids, areas)` in packages/worldkeeper/src/worldkeeper/model.py already skips a person whose area is the observer's own area or an ancestor of it (the wider place around her). `elsewhere_entity` in storygame/runtime/draft_names.py still uses only `area != here`, so Frank (in outside_house) is found 'elsewhere' when she stands in the side yard (a child of outside_house). Fix: add a World method `is_elsewhere(self, observer_id, entity_id) -> bool` in model.py: True when the entity's area is not None and differs from the observer's area and is not an ancestor of the observer's area (use self.area and self.chain as people_elsewhere does). Make `people_elsewhere` use it for its area test (keep its other conditions), and make `elsewhere_entity` use `world.is_elsewhere(state.package.world.protagonist_id, entity_id)` in place of `area != here`. Behaviour elsewhere is unchanged. Keep the diff small.\n\nFiles you may change: packages/worldkeeper/src/worldkeeper/model.py and storygame/runtime/draft_names.py only. The red tests packages/worldkeeper/tests/test_people_elsewhere_ancestor.py and tests/test_frank_from_the_side_yard.py are written: do NOT edit them; all must pass, and so must every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "packages/worldkeeper/tests/test_people_elsewhere_ancestor.py packages/worldkeeper/tests/test_people_named_by_descriptor.py tests/test_frank_from_the_side_yard.py tests/test_people_elsewhere_endings.py tests/test_people_elsewhere_lines.py tests/test_people_elsewhere_group_grammar.py tests/test_people_elsewhere_scoped_names.py tests/test_people_in_other_places.py tests/test_already_shown_elsewhere_lines.py tests/test_1a_five_run_fixes.py tests/test_1a_staged_room.py"
A1 = "packages/worldkeeper/src/worldkeeper/model.py storygame/runtime/draft_names.py"
NEW = "packages/worldkeeper/tests/test_people_elsewhere_ancestor.py tests/test_frank_from_the_side_yard.py"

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
    "run_name": "pr32-elsewhere",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-elsewhere", S1, A1, NEW, R1, 900),
    ],
}
Path(__file__).with_name("pr32-elsewhere-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
