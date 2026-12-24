"""Ringer manifest: PR19 engine fixes (move then act, nesting, stub ending)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr19c-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK possessive-owner-check. storygame/runtime/draft_names.py `bind_name` has a fallback (added in this branch) that, when a name has an owner prefix like \"Josephine's reading glasses\" and nothing binds, retries on the part after the possessive (\"reading glasses\"). Tighten it: after stripping the \"X's \" prefix and binding the rest to a thing that is in scope, accept the thing only if (a) the thing has a DECLARED owner (the world's `owner(entity_id)`) and X names that owner (use the same loose name matching the function already uses, e.g. world.matching_ids_loose(X) contains the owner id, or the owner's display name matches), or (b) the thing has NO declared owner and its own name does not start with a different possessive \"Y's \" prefix (for example the unowned thing named \"reading glasses\" still accepts \"Josephine's reading glasses\"). Otherwise return NameBinding(\"unavailable\"). Expected: \"Josephine's truck\" and \"Frank's phone\" are unavailable; \"Josephine's reading glasses\", \"Claire's truck\", \"Josephine's phone\" and \"Claire's phone\" still bind. Story-agnostic: no story ids in code.\n\nFiles you may change: storygame/runtime/draft_names.py only. Do not change any story file, snapshot or other test. The red test file tests/test_possessive_name_binding.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_possessive_name_binding.py tests/test_reply_move_then_act.py tests/test_draft_names.py tests/test_draft_names_short.py tests/test_draft_turn.py tests/test_draft_repair.py tests/test_draft_additions.py tests/test_draft_player_named.py tests/test_1a_five_run_fixes.py tests/test_granted_find_drops_the_fallback.py tests/test_draft_refusal_lines.py tests/test_draft_fallback.py"
A1 = "storygame/runtime/draft_names.py"


def check(key: str, allowed_src: str, new: str, reg: str, budget: int) -> str:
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
    {allowed_src}) ;;
    tests/{new.split('/')[-1]}) echo "red test file must not be edited: $f"; exit 1;;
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
    "run_name": "pr19c-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-possessive-owner", S1, A1, "tests/test_possessive_name_binding.py", R1, 900),
    ],
}
Path(__file__).with_name("pr19c-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
