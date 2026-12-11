"""Ringer manifest: the conditional ownership line (owner, 2026-12-06)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/owned-line"
TESTS = (
    "tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py packages/worldkeeper/tests"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only storygame/runtime/draft_request.py and files under tests/ (including tests/shard_durations.json). Do not edit .plans/, scripts/, docs/ or data/. Do not run or edit Step 4 tests (tests/test_step4_*.py): the orchestrator re-freezes their payloads afterwards.

PROBLEM. Two things in a scene can share a name apart from their owner (Claire's phone and Josephine's phone). The old narrator told its model "Say who owns a thing the first time you name it". The owner has approved that sentence as a new CONDITIONAL instruction line for the draft path (sentence only; the old path's second sentence "<item> stores only <owner>'s things." is NOT part of it).

DESIGN (owner-approved wording; do not change the sentence).
1. Add to CONDITIONAL_LINES (draft_request.py) the entry ("owned", "Say who owns a thing the first time you name it."), right after the ("placed", ...) entry, and add "owned" to TRIGGERS (tests assert TRIGGERS equals the set of CONDITIONAL_LINES triggers).
2. Set the flag where `flags["placed"]` is set: `flags["owned"]` is true when at least one thing LISTED in the request's THINGS rows has a typed owner (`world.owner(entity_id)`, a character id) who is not the protagonist. Use the same rows the request lists (the `_scene` filtering: pool, narrowing, excluded ids, held rows): do not look at things the request does not list. The cleanest way is to have `_scene` also collect the ids of the thing rows it emits (for example return them alongside, or compute from the same entries loop) without adding any key to the rows themselves, because the rendered request text must not change except for the new line. No name parsing, no regex on possessives.
3. The line is sent only when the flag is true, so a request listing no such thing sends exactly today's instructions.
4. Do NOT touch ALWAYS_LINES or any other line or reply-format text. The review and repair instruction code is unchanged.

TESTS (each under 10 s). New file tests/test_draft_owned_line.py, every test name containing `owned_line`, at least 5: a scene listing a thing owned by another character sends the line exactly once, after the placed line; a request listing only things with no owner, or owned by the protagonist, does not send it (build such requests the way tests/test_draft_request.py does; the lighthouse fixture may have no owners); the line is not sent when the owned thing is left out of a narrowed pool; the line is sent on a repair request when the flag is set; the real Continuity Initiative first-scene request sends it (Josephine's phone is owned by the friend) and the flags contain it; the THINGS rows rendered are byte-identical to before for the same request. Fix any existing test that pins the exact instruction list of a scene that now has placement text, updating the expectation to include the new line, and say which ones in your final message; do not weaken any assertion otherwise. Add the new test file to tests/shard_durations.json like existing entries.
Run: {TESTS} — all must pass."""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s {REPO}/.venv .venv
if git apply --check {WORK}/base.patch 2>/dev/null; then echo "base.patch was not applied by the worker"; exit 1; fi
tmpidx=$(mktemp -u)
GIT_INDEX_FILE=$tmpidx git read-tree HEAD
GIT_INDEX_FILE=$tmpidx git apply --cached {WORK}/base.patch
base=$(GIT_INDEX_FILE=$tmpidx git write-tree)
rm -f $tmpidx
git add -A
git diff --cached $base > {WORK}/out/owned-line.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/runtime/draft_request.py|tests/*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "storygame/runtime/draft_request.py" || {{ echo "draft_request.py was not changed"; exit 1; }}
added=$(git diff --cached $base -U0 storygame/runtime/draft_request.py | grep -E '^\\+' | grep -v '^+++')
echo "$added" | grep -q 'Say who owns a thing the first time you name it\\.' || {{ echo "the approved sentence is missing"; exit 1; }}
removed=$(git diff --cached $base -U0 storygame/runtime/draft_request.py | grep -E '^-' | grep -v '^---' | grep -E '"[A-Z][^"]*[.]"' || true)
[ -z "$removed" ] || {{ echo "an existing instruction line was removed or changed: $removed"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
m=$(grep -c "def test_.*owned_line" tests/test_draft_owned_line.py || true)
[ "$m" -ge 5 ] || {{ echo "need at least 5 owned_line tests, found $m"; exit 1; }}
grep -q "tests/test_draft_owned_line.py" tests/shard_durations.json || {{ echo "tests/test_draft_owned_line.py is missing from tests/shard_durations.json"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 tests/test_draft_owned_line.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 600 ] || {{ echo "check took $elapsed s, budget 600 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "owned-line",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "owned-line",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/owned-line.patch"],
            "verified": "CONDITIONAL_LINES has (owned, 'Say who owns a thing the first time you name it.') after placed, TRIGGERS matches, the flag is true only when a listed thing has a typed owner other than the protagonist, requests without one send today's instructions, no existing line changed, 5 new tests and the draft, loader, snapshot and worldkeeper tests pass.",
        }
    ],
}
Path(__file__).with_name("owned-line-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
