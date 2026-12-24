"""Ringer manifest: PR7 engine fix A (an authored find replaces the model's retelling)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr7-engine-a"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 6 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

A_FILES = "tests/test_authored_find_replaces_retelling.py"
A_REG = "$(grep -l discovery tests/test_*.py | tr '\\n' ' ')"

A_SPEC = (
    COMMON
    + f"""

You may edit ONLY: storygame/runtime/draft_judge.py and existing tests under tests/ that pin the old behaviour (see below).

GOAL. When a granted find (a discovery handle the model asked for) has authored delivery text and the model's reply brings nothing beyond what the find owns, publish the authored delivery instead of the model's prose, so the model's retelling of the action never precedes or contradicts it. Today every granted find publishes the model's prose followed by the authored text (only forced exact-handoff finds with no changes drop the prose, via `use_authored_observation`).

CHANGE, only storygame/runtime/draft_judge.py:
1. Add a private helper `_find_covers_reply(starting, reveal_id, reply, changes) -> bool`:
    item = starting.package.knowledge_indexes.by_id[reveal_id]
    owned = {{effect.move for fact in item.establishes for effect in starting.package.world.fact_effects.get(fact.fact_id, ()) if effect.move}}
    owned |= set(item.entity_ids) | set(item.reach_entity_ids)
    return not reply.additions and not reply.commitments and all(record.get("thing") in owned for record in changes.records)
  Read the real code first: adapt names (`starting`, `changes.records` entries may be objects or dicts, `entity_ids` and `reach_entity_ids` are the find's fields on the knowledge index item; use whatever the real names are).
2. In `_build_proposal`, pass `include_draft_prose=not (use_authored_observation or (reveal_id is not None and _find_covers_reply(starting, reveal_id, reply, changes)))` where the existing call passes its include_draft_prose argument. Keep the existing meaning for every other case.

LEAVE ALONE: use_authored_observation, _validated_proposal, the verbatim complication append, _commit (including the missing-name fallback handling), _commit_without_discovery_context (a refused find keeps the model prose), the review request (the review still sees the model prose), story files. No phrase matching, no story names in engine code.

RED TESTS (already written, do NOT edit): {A_FILES}. All must pass at the end (two twins already pass and must keep passing).

OLD TESTS. Allowed updates, and say why for each in your final message: tests/test_draft_nudge.py::test_nudge_text_normal_search_earns_fact_and_moves_normally (it pins a duplicated sentence the change removes) and tests/test_draft_reply_check.py::test_please_plug_the_card_is_granted_without_a_review (the authored result now replaces the model's retelling of the command). Any OTHER failing old test: stop and report it in your final message without changing it.

Regression run with -n 8: every tests/test_*.py file that contains the word "discovery" (find them with `grep -l discovery tests/test_*.py`, about 70 files) plus the new file. Do not run the whole suite."""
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
    "run_name": "pr7-engine-a",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-authored-find-replaces-retelling", A_SPEC, "storygame/runtime/draft_judge.py", A_FILES, A_REG, 900),
    ],
}
Path(__file__).with_name("pr7-engine-a-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
