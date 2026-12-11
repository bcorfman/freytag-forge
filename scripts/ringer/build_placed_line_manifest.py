"""Ringer manifest: the conditional instruction line "Keep each object where the scene puts it." (owner, 2026-12-06)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/placed-line"
TESTS = (
    "tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py packages/worldkeeper/tests"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only storygame/runtime/draft_request.py and files under tests/ (including tests/shard_durations.json). Do not edit .plans/, scripts/, docs/ or data/. Do not run or edit Step 4 tests (tests/test_step4_*.py): the orchestrator re-freezes their payloads afterwards.

PROBLEM. The request lists each thing with its authored placement text (a THINGS row key `placed`, rendered as "It is on the kitchen floor."; see `_scene` in storygame/runtime/draft_request.py and `_row` in draft_wire.py). The model still moves things to a more natural place in its prose. The old narrator told its model "Keep each object where the scene puts it." The owner has approved that exact sentence as a new CONDITIONAL instruction line.

DESIGN (owner-approved wording; do not change the sentence).
1. Add to CONDITIONAL_LINES (draft_request.py) the entry ("placed", "Keep each object where the scene puts it."), put right after the ("seat", ...) entry, and add "placed" to TRIGGERS (the tests assert TRIGGERS equals the set of CONDITIONAL_LINES triggers).
2. Set the flag: in the request builder where `scene = _scene(...)` is computed and the other flags are set, set `flags["placed"] = any("placed" in row for row in scene["things"])` BEFORE `instruction_lines(...)` is called to build the payload (the payload dict is built after `scene`, but check the order, and move the flag assignment so the line sees it). The line is sent only when at least one THINGS row carries placement text, so a scene or story without placement text sends exactly today's instructions.
3. instruction_lines already emits conditional lines whose trigger is not discovery/people_full/place_room/no_place_room in one group in CONDITIONAL_LINES order, so no ordering code should need to change; confirm with a test that the line appears after the "seat"/"hold" lines and before "Write in the present tense.".
4. Do NOT touch ALWAYS_LINES or any other line or reply-format text. The review and repair instruction code is unchanged.

TESTS (each under 10 s). New file tests/test_draft_placed_line.py, every test name containing `placed_line`, at least 5: a scene whose THINGS have placement text sends the line, exactly once, in the right place; a request whose scene has no placement text does not send it (build one the way tests/test_draft_request.py builds such a request; the lighthouse fixture's items may have none); the line is not sent for a narrowed pool that leaves out every placed thing; the repair request path (`repair` flag) still sends it when the flag is set; the real Continuity Initiative first-scene request sends it (the phone has placement text) and the flags dict contains it. Fix any existing test that pins the exact instruction list of a scene that now has placement text, updating the expectation to include the new line, and say which ones in your final message; do not weaken any assertion otherwise. Add the new test file to tests/shard_durations.json like existing entries.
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
git diff --cached $base > {WORK}/out/placed-line.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/runtime/draft_request.py|tests/*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
case " $changed " in *" storygame/runtime/draft_request.py "*) ;; *) echo "draft_request.py was not changed"; exit 1;; esac
added=$(git diff --cached $base -U0 storygame/runtime/draft_request.py | grep -E '^\\+' | grep -v '^+++')
echo "$added" | grep -q 'Keep each object where the scene puts it\\.' || {{ echo "the approved sentence is missing"; exit 1; }}
removed=$(git diff --cached $base -U0 storygame/runtime/draft_request.py | grep -E '^-' | grep -v '^---' | grep -E '"[A-Z][^"]*[.]"' || true)
[ -z "$removed" ] || {{ echo "an existing instruction line was removed or changed: $removed"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
m=$(grep -c "def test_.*placed_line" tests/test_draft_placed_line.py || true)
[ "$m" -ge 5 ] || {{ echo "need at least 5 placed_line tests, found $m"; exit 1; }}
grep -q "tests/test_draft_placed_line.py" tests/shard_durations.json || {{ echo "tests/test_draft_placed_line.py is missing from tests/shard_durations.json"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 tests/test_draft_placed_line.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 600 ] || {{ echo "check took $elapsed s, budget 600 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "placed-line",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "placed-line",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/placed-line.patch"],
            "verified": "CONDITIONAL_LINES has (placed, 'Keep each object where the scene puts it.') after seat, TRIGGERS matches, the flag is set from the THINGS rows before instruction_lines, scenes with no placement text send today's instructions, no existing line changed, 5 new tests and the draft, loader, snapshot and worldkeeper tests pass.",
        }
    ],
}
Path(__file__).with_name("placed-line-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
