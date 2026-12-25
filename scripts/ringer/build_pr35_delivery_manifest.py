"""Ringer manifest: PR35 engine fix (Frank from the side yard and the seat wording)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-fix2"
WORK = "/home/bcorfman/dev/ringer-work/pr35-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK one-delivery-per-line. `run_draft_line` in storygame/runtime/draft_turn.py splits a compound command into pieces (draft_line.pieces_for_line) and runs each piece. When a piece forces an exact authored handoff for a claim that is repeatable (for example SL-3C-J, claim k_sl_3c_j_r1, in scene 3C), a command like 'Power the pumps and hold the barrier.' splits into 'Power the pumps.' and 'Hold the barrier.', and both pieces force the same claim, so its authored text is published twice (joined by a blank line). Required behaviour: within ONE line, a claim already delivered by an earlier piece of the same line must not be delivered again by a later piece; that later piece publishes no authored text for it and does not commit or deliver it a second time, but the piece still runs normally otherwise (its record is kept, the model call and any other effects are unchanged). This must be story-agnostic: no story ids, scene ids or claim ids in the code. Non-repeatable claims already cannot repeat, so only the repeatable case changes. Keep the diff small and put the logic where a piece's forced/granted discovery is decided (look at _run_piece and _prepare_piece in storygame/runtime/draft_turn.py and compose_published in storygame/runtime/draft_line.py); pass the set of claims delivered earlier in the line from run_draft_line. Files you may change: storygame/runtime/draft_turn.py, storygame/runtime/draft_line.py, storygame/runtime/draft_judge.py only. The red test tests/test_final_playthrough_fixes.py::test_a_compound_command_delivers_a_repeatable_authored_line_once is written: do NOT edit tests; it must pass, along with every test in the regression list. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_final_playthrough_fixes.py tests/test_3c_pumps_are_forced.py tests/test_3c_finale_journey.py tests/test_3c_cut_in.py tests/test_command_split.py tests/test_command_split_negation.py tests/test_draft_turn.py tests/test_draft_lines.py tests/test_draft_line_cases.py tests/test_route_boarding.py tests/test_1b_gate_escape.py tests/test_forced_find_drops_a_denying_lead.py"
A1 = "storygame/runtime/draft_turn.py storygame/runtime/draft_line.py storygame/runtime/draft_judge.py"
NEW = "tests/test_final_playthrough_fixes.py"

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
    "run_name": "pr35-one-delivery",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-one-delivery", S1, A1, NEW, R1, 600),
    ],
}
Path(__file__).with_name("pr35-one-delivery-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
