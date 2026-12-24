"""Ringer manifest: PR19 engine fixes (move then act, nesting, stub ending)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr19-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK reply-move-then-act. When the narration model's reply lists changes in order, a player move earlier in the same reply must make the destination's things nameable for the changes that follow it. Repro (tests/test_reply_move_then_act.py): scene 1A, Kristin stands in side_yard, command 'Pick up Michelle's reading glasses.', and the reply's changes are [place Kristin -> kitchen, place 'Michelle's reading glasses' -> Kristin]. Today the second change is name-checked against where Kristin stood BEFORE the reply, is refused with code name_not_available, and the whole change list (including the valid move) is dropped. Required: the changes are checked and applied in order against the state as it stands after the earlier changes, so the move lands and the take lands. Order must matter: [take, move] must still refuse the take, and a take without any move must still refuse with name_not_available.\n\nFiles you may change: storygame/runtime/draft_*.py, storygame/runtime/validation.py, storygame/runtime/state.py and storygame/runtime/world_model.py (find where a reply's changes are bound and checked for name availability, e.g. by grepping for name_not_available and for the function that applies reply changes). Keep the change small and story-agnostic. Do not change any story file, snapshot or other test. The red test file tests/test_reply_move_then_act.py is written: do NOT edit it; all 3 tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
S2 = COMMON + "TASK delivery-variant-nesting. In storygame/runtime/delivery_text.py `resolve_delivery_text` returns AMBIGUOUS whenever more than one delivery variant matches. Change it so that when several variants match and exactly one matching variant's `requires` set strictly contains (is a superset of) every other matching variant's `requires` set, that most specific variant wins. In every other multi-match case it must still return AMBIGUOUS. If a story-package compile-time check in storygame/story_package/loader.py rejects such nested variants, relax it only for strict nesting (an exact duplicate requires set stays an error). Also look for any other place that resolves delivery variants (grep for delivery_variants in storygame/runtime) and make it agree with resolve_delivery_text.\n\nFiles you may change: storygame/runtime/delivery_text.py, storygame/story_package/loader.py, storygame/runtime/engine.py, storygame/runtime/draft_request.py. Do not change any story file, snapshot or other test. The red test file tests/test_delivery_text_nesting.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
S3 = COMMON + "TASK people-elsewhere-ending. In storygame/runtime/draft_fallback.py the function people_elsewhere_line ends its sentence pair with 'Not from here. {protagonist} would have to go over.' (a stub). Replace that second sentence with '{protagonist} would have to go over there first.' wherever it is built (keep the first sentence about where the person is exactly as it is). Files you may change: storygame/runtime/draft_fallback.py only. Other tests that pin the old wording may exist: if a test in the regression list below fails only because it pins the old wording, you may update that string in that test file (tests/test_people_elsewhere_lines.py, tests/test_draft_fallback.py, tests/test_absent_person_is_stated.py, tests/test_refusal_lines.py); change nothing else in tests. The red test file tests/test_people_elsewhere_endings.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_reply_move_then_act.py tests/test_draft_turn.py tests/test_draft_repair.py tests/test_draft_additions.py tests/test_draft_missing_move.py tests/test_draft_player_named.py tests/test_1a_five_run_fixes.py tests/test_granted_find_drops_the_fallback.py tests/test_draft_refusal_lines.py tests/test_draft_fallback.py"
R2 = "tests/test_delivery_text_nesting.py tests/test_knowledge_projection.py tests/test_1a_departure_hold.py tests/test_markdown_story_package.py tests/test_package_validation_refusals.py tests/test_complication_text_safety.py"
R3 = "tests/test_people_elsewhere_endings.py tests/test_people_elsewhere_lines.py tests/test_draft_fallback.py tests/test_draft_refusal_lines.py tests/test_absent_person_is_stated.py tests/test_refusal_lines.py tests/test_fallback_says_where_a_thing_is.py"
A1 = "storygame/runtime/draft_*.py|storygame/runtime/validation.py|storygame/runtime/state.py|storygame/runtime/world_model.py"
A2 = "storygame/runtime/delivery_text.py|storygame/story_package/loader.py|storygame/runtime/engine.py|storygame/runtime/draft_request.py"
A3 = "storygame/runtime/draft_fallback.py"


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
    "run_name": "pr19-engine",
    "workdir": WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-move-then-act", S1, A1, "tests/test_reply_move_then_act.py", R1, 900),
        task("b-variant-nesting", S2, A2, "tests/test_delivery_text_nesting.py", R2, 900),
        task("c-stub-ending", S3, A3, "tests/test_people_elsewhere_endings.py", R3, 900),
    ],
}
Path(__file__).with_name("pr19-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
