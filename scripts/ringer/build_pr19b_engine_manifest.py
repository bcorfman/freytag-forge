"""Ringer manifest: PR19 engine fixes (move then act, nesting, stub ending)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr19b-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK possessive-reference. In storygame/runtime/reference_resolution.py a bare noun head that matches several things asks 'Do you mean X or Y?'. Scene 1A now has two phones: `friend_phone` (name \"$friend's phone\", no declared owner) and `player_phone` (owned by the player). Today 'Turn on the phone.' and 'Use my phone.' both ask which one. Add a possessive narrowing step in `_noun_matches` (or `_fresh_result`, wherever the candidate set for one noun is final) that uses only the DECLARED owner (the world's `owner(entity_id)`; held items do not count): (1) when the word right before the noun in the command is 'my' (ignoring a, an, the), keep only candidates whose declared owner is the protagonist; if none are, leave the candidates unchanged. (2) for any other phrase ('the phone', 'her phone', bare 'phone') when the candidates mix protagonist-owned things with others, drop the protagonist-owned ones. Two things that are both not hers must still ask exactly as today (tests/test_reference_protected.py covers that), and a single candidate is untouched. Story-agnostic: no story ids in code.\n\nFiles you may change: storygame/runtime/reference_resolution.py only. Do not change any story file, snapshot or other test. The red test file tests/test_possessive_reference.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_possessive_reference.py tests/test_reference_protected.py tests/test_reference_resolution.py tests/test_reference_clarification.py tests/test_reference_binding.py tests/test_reference_evidence_append.py tests/test_recent_cue_reference.py tests/test_draft_clarify_scenarios.py tests/test_web_demo_clarification.py"
A1 = "storygame/runtime/reference_resolution.py"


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
    "run_name": "pr19b-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-possessive-reference", S1, A1, "tests/test_possessive_reference.py", R1, 900),
    ],
}
Path(__file__).with_name("pr19b-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
