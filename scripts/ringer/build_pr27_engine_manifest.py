"""Ringer manifest: PR27 engine fix (repair a go-command whose reply stops short of the named place)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr27-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK go-command-target. A plain go-command such as 'Go into the back yard.' names one place by name or alias (the back yard is an alias of the side yard, reached through the back hall). The model sometimes answers with prose that keeps the player where she is, or with a clarify list (back hall, side yard); today neither is repaired. Required, story-agnostic, with no story or place ids in code. (1) Add a small helper in storygame/runtime/draft_repair.py, `go_command_target(state, command)`, that returns the entity id of the target place or None. It returns an id only when ALL hold: the command (casefolded, trailing punctuation and a leading 'please' removed) starts with one of the movement phrases 'go to ', 'go into ', 'go in ', 'go out to ', 'go through to ', 'walk to ', 'walk into ', 'head to ', 'head into ', 'head for ', 'step into ', 'enter '; the rest of the command with leading articles (a, an, the) removed binds with `_bind_place_name` (status bound, so a noun matching two places binds to neither) to an area; that area is in `reachable_places(state)[0]` and is not the protagonist's current place. Anything else returns None (so 'Go through the door.', 'Look at the back yard.', far places such as the finale controls, and closed places never trigger). (2) In storygame/runtime/draft_judge.py `_early_stop`, where `answered_entity_id in {item[0] for item in options}` already makes a clarify invalid, also treat the clarify as `clarify_invalid` when the target from `go_command_target(starting, prepared.request.payload['command'])` is among the clarify options. A clarify for any other command is untouched. (3) In `missing_player_move_names` (draft_repair.py) add a check that uses the command: if the target exists and the reply's final destination for the protagonist (the `to` of a protagonist `place` change, bound with `bind_name` and mapped to its place, or her current place when no such change) is not the target, return ((world name of the target, index)) where index is the position of the target in `attempt.about` when present, else 0. Keep the existing branches and the #1064 short-move branch working. The repair text for the no-move case is the existing one: 'Your reply is about {P}, but no change moves {protagonist} there. If your story text has {protagonist} go there, add the place change. If she stays where she is, rewrite the story text so she stays.' with field `attempt.about.{index}`; the short-move case keeps its existing text. `missing_player_move_names` needs the command: pass it as a new optional keyword argument (default None) and update its callers in the draft turn path (find them with grep in storygame/) to pass the piece's command; when it is None the new check is skipped. Never move the player in code: only the model's repair reply may. If the repair reply still stays put, publish it as the existing path does (no extra loop).\n\nFiles you may change: storygame/runtime/draft_repair.py, storygame/runtime/draft_judge.py, and the one or two storygame/runtime caller files that need to pass the command (draft_turn.py or similar). The red test tests/test_draft_go_command_target.py is written: do NOT edit it; all its tests must pass. If an existing test pinned old behaviour, update only that expectation and say which. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_draft_go_command_target.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py tests/test_draft_missing_move.py tests/test_draft_travel_repair.py tests/test_draft_repair.py tests/test_draft_insert_and_go.py tests/test_closed_place_travel.py tests/test_draft_guard_new.py tests/test_draft_makes.py tests/test_1a_five_run_fixes.py tests/test_1a_complete_fixes.py tests/test_draft_clarify_scenarios.py tests/test_reference_clarification.py tests/test_web_demo_clarification.py tests/test_draft_travel.py tests/test_draft_finale_places.py tests/test_3c_kristin_place.py tests/test_3c_finale_journey.py tests/test_3c_cut_in.py"
A1 = "storygame/runtime/draft_repair.py storygame/runtime/draft_judge.py storygame/runtime/draft_turn.py"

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
    "run_name": "pr27-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-go-command-target", S1, A1, "tests/test_draft_go_command_target.py", R1, 900),
    ],
}
Path(__file__).with_name("pr27-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
