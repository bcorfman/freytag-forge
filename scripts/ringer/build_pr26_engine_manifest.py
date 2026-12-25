"""Ringer manifest: PR26 engine fix (repair a go-command whose reply stops short of the named place)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr26-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK short-move-repair. The draft repair in storygame/runtime/draft_repair.py already asks the model to add a missing player move when the reply is about a reachable place but no change moves the player (`missing_player_move_names`, wording built in `repair_payload`). Extend it to one more case: the reply DOES move the player (a `place` change for the protagonist) but only to a place short of a reachable place the reply names in `attempt.about`. Example: the player is in the kitchen and commands 'Go into the back yard.'; the reply lists about=['back yard'] and moves her to 'back hall', which is on the way. Today nothing is repaired and she ends in the back hall. Required behaviour: when (a) the reply has a `place` change for the protagonist whose destination is a place D, (b) `attempt.about` names a place P that binds to a place (use `_bind_place_name`), P is in the set of places reachable from where she stands now (`reachable_places(state)`, minus her current place), P is not D, and (c) P is not already satisfied by the same reply moving her there, then `missing_player_move_names` returns that `(name, index)` so the repair runs. The repair problem for this case must read exactly: 'Your reply is about {P}, but the place change moves {protagonist} to {D}. If your story text has {protagonist} go to {P}, change the place change to {P}. If she stops at {D}, rewrite the story text so it does not say or imply she is going to {P}.' with field `attempt.about.{index}` (P and D are the world names of the places, protagonist is `protagonist_name(state.package)`). Never move the player yourself: this only asks the model to repair its own reply; if the second reply still stops short, publish it as the existing missing-move path does (do not loop more than that path already does). Do NOT trigger when the player is not moved at all and the first branch already handles it, when P equals D, when P is not reachable (the finale case: a command naming a far place while the reply keeps her at her post must publish unchanged), or when the destination D is itself named in `attempt.about` (the reply already moved her to a place the command named). Story-agnostic: no story or place ids in code. Keep the diff small and reuse the existing helpers.\n\nFiles you may change: storygame/runtime/draft_repair.py only. The red test tests/test_draft_short_move_repair.py is written: do NOT edit it; all its tests must pass. If an existing test pinned old behaviour, update only that expectation and say which. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py tests/test_draft_missing_move.py tests/test_draft_travel_repair.py tests/test_draft_repair.py tests/test_draft_insert_and_go.py tests/test_closed_place_travel.py tests/test_draft_dropped_state.py tests/test_draft_guard_new.py tests/test_draft_lock_change.py tests/test_draft_makes.py tests/test_draft_opens.py tests/test_draft_owned_line.py tests/test_draft_placed_line.py tests/test_1a_five_run_fixes.py tests/test_3c_kristin_place.py tests/test_3c_finale_journey.py tests/test_3c_pumps_are_forced.py tests/test_3c_phase_one_delivery.py tests/test_3c_cut_in.py"
A1 = "storygame/runtime/draft_repair.py"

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
    "run_name": "pr26-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-short-move-repair", S1, A1, "tests/test_draft_short_move_repair.py", R1, 900),
    ],
}
Path(__file__).with_name("pr26-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
