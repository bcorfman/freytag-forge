"""Ringer manifest: PR35 engine fix (Frank from the side yard and the seat wording)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr36-names"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/ or .plans/. Do not edit the red test files named below; they define the behaviour."""


S1 = COMMON + """TASK world-extended-name-match. Add a method `extended_name_match(self, name, candidate_ids)` to the `World` class in packages/worldkeeper/src/worldkeeper/model.py (next to matching_ids_loose). It returns the one entity id among `candidate_ids` that a shortened or re-worded name refers to, else None. Rules: (1) normalise `name` and each entity name or alias from `self.names(entity_id)`: casefold, drop a leading article (a, an, the) and a leading possessive word ending in 's, replace hyphens with spaces, split on spaces; (2) the player's name must have at least 2 words (one-word names are handled by other lookups, so return None); (3) its last word must equal the last word of one of the entity's names, where the two last words may differ only by a final plural s (same idea as matching_ids_loose); (4) every word of the player's name must appear, in the same order, among the words of that same entity name (an in-order subsequence; extra words in the entity name may be skipped; an exact match also qualifies); (5) return the id only if exactly one candidate matches; if two or more match, or none, return None. It must not search entities outside `candidate_ids`, and must not mutate anything. It is world-model logic with no story ids. The red tests are packages/worldkeeper/tests/test_extended_name_match.py; do not edit them. Files you may change: packages/worldkeeper/src/worldkeeper/model.py only. Do not run the whole suite."""
R1 = "packages/worldkeeper/tests"
A1 = "packages/worldkeeper/src/worldkeeper/model.py"
NEW = "packages/worldkeeper/tests/test_extended_name_match.py"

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
    packages/worldkeeper/tests/*.py) ;;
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
    "run_name": "pr36-world-name-match",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-name-match", S1, A1, NEW, R1, 600),
    ],
}
Path(__file__).with_name("pr36-name-match-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
