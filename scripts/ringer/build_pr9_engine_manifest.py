"""Ringer manifest: PR9 engine fix E7 (a too-large request drops its oldest already-shown lines)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr9-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + '\n\nWork in your current directory. Do not index the repo. Run ruff format and ruff check on the .py files you touch.\n\n### Problem\nEvery fired timed line and every delivered find adds a line to `already_shown`. Nothing ever trims that list. When a request passes REQUEST_LIMIT_BYTES (12 KB), the turn ends in `request_too_large`. The player sees "That part was not done. Type it again." The turn does not advance, so the same command fails every time.\n- Live target24-3A, turn 11: this is the cause. A local replay of the recorded commands and prose built a 12,425-byte request.\n- Idle-path headroom on main 58f6d3bc: 3A 1,115 bytes, 3B 296, 3C 124. Active play adds more find texts than idle play does.\n\n### Change (storygame/runtime/draft_request.py)\n- `_build_draft_payload` gains the keyword `shown_skip: int = 0`. Right after `already_shown` is built, apply `already_shown = already_shown[shown_skip:]`.\n- In `_build_draft_payload_with_trim`, keep the existing invented-thing trim exactly as it is. Only when that result is still over REQUEST_LIMIT_BYTES, binary-search the smallest `shown_skip` that fits, the same way the existing loop does, and rebuild with it.\n- Raise DraftRequestTooLarge only if dropping every already_shown line still does not fit.\n- A request that already fits must stay byte-identical. Nothing else changes.\n\n\nYou may edit ONLY: storygame/runtime/draft_request.py and existing tests under tests/ that pin the old behaviour (say in your final message why each was changed; any old test you cannot justify: stop and report it). The red test file tests/test_request_shown_trim.py is already written: do NOT edit it; all three tests must pass at the end. Do not run the whole suite.\n'
R1 = "tests/test_request_shown_trim.py tests/test_draft_request_limit.py tests/test_request_trimmed_record.py tests/test_idle_scenes.py tests/test_draft_turn.py tests/test_draft_request.py"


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
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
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
    "run_name": "pr9-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("e7-shown-lines-trim", S1, "storygame/runtime/draft_request.py", "tests/test_request_shown_trim.py", R1, 900),
    ],
}
Path(__file__).with_name("pr9-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
