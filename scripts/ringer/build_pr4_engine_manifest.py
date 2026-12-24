"""Ringer manifest: PR4 engine fix E4 (a refused find refuses the place moves its facts own)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr4-engine-e4"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 6 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

E4_FILES = "tests/test_refused_find_keeps_its_moves.py"
E4_REG = (
    "tests/test_draft_denied_discovery.py tests/test_draft_review.py tests/test_draft_repair.py "
    "tests/test_draft_reply_check.py tests/test_draft_turn.py tests/test_draft_cues.py tests/test_draft_vehicle_seat.py "
    "tests/test_granted_find_drops_the_fallback.py tests/test_3b_screen_lever.py tests/test_forced_finds_have_costs.py"
)

E4_SPEC = (
    COMMON
    + f"""

You may edit ONLY: storygame/runtime/draft_judge.py, storygame/runtime/draft_repair.py, and existing tests under tests/ that pin the old behaviour (see below).

GOAL. When the review step refuses a find the model asked for (a discovery handle in the reply), the reply's own place changes of the things that find would move must be refused too, so a refused find cannot happen in the world anyway. Today the judge refuses the find but the reply's place changes still commit (example: a refused swap still hands the real data case to another character). One repair call follows, as for other refusals.

CHANGE.
1. storygame/runtime/draft_judge.py, function `_commit_without_discovery_context`, before its existing code: compute, from typed data only, the set `owned` = every thing id moved (`effect.move`) by the fact effects (`package.world.fact_effects.get(fact_id, ())`, only effects that have a `move`) of each fact in `knowledge_indexes.by_id[claim_id].establishes`, where `claim_id = context.prepared.request.handles.get(context.discovery["requested"])`. Drop ids for which `world.is_a(id, "character")` or `world.is_a(id, "group")` (world = world_for(package, context.prepared.state.facts)). Put this calculation in a small private helper. Then `fields = [f"changes.{{i}}" for i, record in enumerate(context.change_result.records) if record.get("op") == "place" and record.get("thing") in owned]`. If `fields` is non-empty, return a refusal built like the other refusals in this module: finish_refusal(context.base, stop="piece_failure", refusals=[refusal(12, "discovery_denied", ["discovery"]), refusal(12, "find_owns_move", fields)], raw_replies=[context.raw, review_raw], parsed=context.parsed, prose=context.reply.prose, model_calls=context.draft_calls, discovery=context.discovery, review=context.review, usable=True) wrapped the same way the module's existing refusal returns are. Read the function first and adapt names (for example how `review_raw` and the result type are really named and how the records of changes are really shaped; `context.change_result.records` entries may be objects or dicts). Otherwise keep today's code unchanged.
2. storygame/runtime/draft_repair.py, `_REASONS`: add "find_owns_move": "Only the listed discovery can move that, and it was not earned. Leave it where it is."

No story names, no phrase matching, no story file changes. Leave alone finish_review, _build_context, _apply_reply_changes, the exact-handoff rule, granted finds, finds the game decides itself, and `_repair_once`.

RED TESTS (already written, do NOT edit): {E4_FILES}. All must pass at the end.

OLD TESTS. Update an old test ONLY if it asserts that a refused find's owned-thing move committed; say why in your final message. Regression files that must pass: {E4_REG}. Run only these; do not run the whole suite."""
)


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
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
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
    "run_name": "pr4-engine-e4",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task(
            "e4-refused-find-keeps-moves",
            E4_SPEC,
            "storygame/runtime/draft_judge.py|storygame/runtime/draft_repair.py",
            E4_FILES,
            E4_REG,
            600,
        ),
    ],
}
Path(__file__).with_name("pr4-engine-e4-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
