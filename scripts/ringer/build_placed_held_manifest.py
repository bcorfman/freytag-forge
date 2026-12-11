"""Build the Ringer manifest that puts authored placement text on the draft request's THINGS rows."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/placed-held"
ALLOWED = "storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py"

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch` (it adds a `placed` key to THINGS rows). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports them as a patch of the whole diff. Keep Python ruff-formatted (`.venv/bin/ruff format <file>`, `.venv/bin/ruff check <file>`). You may edit ONLY these files: {ALLOWED}. Do not edit story files, frozen payloads, docs or plans.

GOAL. After the base patch, a thing row carries `placed` (the story's authored placement text) even when the thing is held by a person, where it only repeats what `held_by` already says ("Held by: Kristin. It is with Kristin."). Drop it there.

CHANGE. In `_scene` in storygame/runtime/draft_request.py, do NOT add `placed` to a row that has `held_by`. Nothing else changes.

TESTS. In tests/test_draft_request.py add one test with `placed` in its name: take a request in which a thing is held by a person and has authored placement text (use the real story, for example Michelle's memory card or the Transit token once Kristin holds them, or build the state the way the neighbouring tests do), and assert the row has `held_by` and no `placed` key, while Michelle's phone (not held) keeps `placed == "on the kitchen floor"`. Then run tests/test_draft_request.py, tests/test_draft_request_limit.py, tests/test_draft_wire.py, tests/test_door_request.py and tests/test_draft_names_plural.py; all must pass. Step 4 tests are NOT part of this task (their frozen payload files are re-frozen by the orchestrator afterwards): do not run or edit them."""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s {REPO}/.venv .venv
git add -A
git diff --cached > {WORK}/out/placed-held.patch
changed=$(git diff --cached --name-only)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case " {ALLOWED} " in *" $f "*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
git diff --cached -U0 storygame/runtime/draft_request.py > {WORK}/out/code.diff
grep -q '"placed"' {WORK}/out/code.diff || {{ echo 'draft_request.py never adds the "placed" key'; exit 1; }}
if grep -E '^\\+.*(ALWAYS_LINES|CONDITIONAL_LINES)' {WORK}/out/code.diff; then echo "instruction lines must not change"; exit 1; fi
.venv/bin/ruff format --check storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py
.venv/bin/ruff check storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_request.py tests/test_draft_request_limit.py -k "placed" --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
grep -q "skipped" {WORK}/out/new.txt && {{ echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_request.py tests/test_draft_request_limit.py tests/test_draft_wire.py tests/test_door_request.py tests/test_draft_names_plural.py > {WORK}/out/all.txt 2>&1 || {{ cat {WORK}/out/all.txt; exit 1; }}
n=$(cat tests/test_draft_request.py tests/test_draft_wire.py | grep -c "def test_.*placed" || true)
[ "$n" -ge 8 ] || {{ echo "need at least 8 tests with 'placed' in the name, found $n"; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 300 ] || {{ echo "check took $elapsed s, budget 300 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "placed-held",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "placed-held",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 600,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/placed-held.patch"],
            "verified": "Held rows drop `placed`; Patch touches only draft_request.py, draft_wire.py and their tests; THINGS rows carry `placed` from world.place_text, only for things, omitted when none or moved; no instruction line changed; at least 7 new tests pass, and the draft request, wire, door, step 4 and plural-name test files all pass, in under 300 s.",
        }
    ],
}
Path(__file__).with_name("placed-held-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
