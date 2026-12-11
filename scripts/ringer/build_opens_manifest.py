"""Build the Ringer manifest for the world model's `opens` field and lock state (owner-approved order, 2026-12-06)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/opens-lock"
WK_TESTS = "packages/worldkeeper/tests"
STORY_TESTS = (
    "tests/test_story_opens.py tests/test_draft_*.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py tests/test_story_package_cache.py $(ls tests/test_story_source*.py tests/test_story_cli*.py 2>/dev/null)"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only under packages/worldkeeper/, storygame/, tests/ (including tests/shard_durations.json) and data/stories/*/entry/ (only by running `python -m storygame.runtime.entry_snapshots write`, and only if the snapshot check says they are stale). Do not edit .plans/, scripts/, docs/ or any story source file under data/stories/*/source/. Do not touch ALWAYS_LINES / CONDITIONAL_LINES in storygame/runtime/draft_request.py.

PROBLEM. The narrator sometimes invents a key-type thing the story never declared. We want every key to say which authored things it opens, so a key can never open something it is not tied to. This task builds ONLY the world-model piece; a later task uses it to refuse invented keys. Do not touch the draft path or the narrator.

DESIGN (owner-approved in outline; follow it).
1. A lock is an ordinary declared two-pole state axis whose poles are `locked` and `unlocked` (the story-package `axes` field on an item already allows this: `- locked: []` then `- unlocked: []`; the first pole is the starting state). Do NOT add a special lock concept to the axis code. A thing is LOCKABLE when it declares an axis with exactly those two poles.
2. New optional entity field `opens`: a list of entity ids that this thing opens and locks. Add it to packages/worldkeeper (`_Entity`, the schema reader in WorldSchema, next to `seat_for`) and to the story package: `Item.opens: list[str] = []` in storygame/story_package/models.py (ids use the same id pattern as other id fields), accepted by the story source (storygame/story_source/l1_root.py key lists, and anywhere else `seat_for` is plumbed: grep it), passed on by storygame/story_package/world_schema.py (emit the key ONLY when the list is non-empty, so existing snapshots do not change).
3. Validation, in worldkeeper's schema reader (raise SchemaError) and mirrored where the story loader validates item references like seat_for (storygame/story_package/loader.py, StoryPackageError): every id in `opens` must name a declared entity other than the key itself, and that entity must be lockable. Messages say which thing and which id.
4. New World methods in packages/worldkeeper/src/worldkeeper/model.py (world-state-only logic belongs there, with its tests there):
   - `opens(entity_id) -> tuple[str, ...]`: the ids a thing opens (empty if none or unknown).
   - `keys_for(target_id) -> tuple[str, ...]`: ids of things whose `opens` contains the target, sorted.
   - `is_lockable(entity_id) -> bool`.
   - `lock_state(entity_id) -> str | None`: "locked" or "unlocked", None if not lockable.
   - `unlock(key_id, target_id, *, by) -> OpResult` and `lock(key_id, target_id, *, by) -> OpResult`: succeed only when the key's `opens` contains the target, the target is lockable, the key is held by `by` (use the existing holder logic, `World.holder`, so a key inside a bag the person holds counts exactly as the engine already counts it; read how `holder` and `takeable_items` treat that and follow it), and the target is currently in the opposite state; they set the axis through the existing axis machinery. On refusal return OpResult(False) with a short reason like the other methods (`self._bad(...)`): "key does not open that", "target is not lockable", "key is not held", "already unlocked" / "already locked". Unknown ids refuse, never raise.
   Do NOT change what `open`, `move`, reach, view or any existing method does: a locked thing is not made un-openable in this task.
5. Keep engine code free of story names and of the words phone, key_evidence, Josephine.

TESTS (each under 10 seconds alone). New file packages/worldkeeper/tests/test_locks.py, every test name containing `lock`: at least 10 tests covering: schema accepts a key with `opens` a lockable thing; rejects an unknown id; rejects a non-lockable target; rejects a key opening itself; `opens`/`keys_for`/`is_lockable`/`lock_state` answers; `unlock` works when held, then `lock` works back; refused when not held; refused when the key does not open that target; refused when already in the state; two keys, only the tied one works; a key carried inside a held container counts as held; unknown ids refuse without raising; state survives a world rebuilt from the same facts (look at how other tests in that folder do this). New file tests/test_story_opens.py, every test name containing `opens`: at least 4 tests: the Item accepts `opens`; the loader rejects an `opens` id that names no item; rejects a target without the lock axis; a small story package built the way other loader tests do (reuse their helper) yields a world where `World.opens` answers. If a pinned test (for example the schema hash in tests/test_package_view_scope.py) fails ONLY because the new field exists, update that pinned value and say so in your final message; do not weaken any other assertion. Add `tests/test_story_opens.py` and the worldkeeper test file to tests/shard_durations.json the way existing entries look (measure with --durations).

DO NOT run or edit Step 4 tests (tests/test_step4_*.py) or the files under .plans/: their frozen payloads are checked by the orchestrator afterwards. Run the test files below and report the result; all must pass.
{WK_TESTS} {STORY_TESTS}"""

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
git diff --cached $base > {WORK}/out/opens-lock.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in packages/worldkeeper/*|storygame/*|tests/*|data/stories/*/entry/*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
if git diff --cached $base -U0 storygame/runtime/draft_request.py | grep -E '^\\+.*(ALWAYS_LINES|CONDITIONAL_LINES)'; then echo "instruction lines must not change"; exit 1; fi
if git diff --cached $base -U0 packages/worldkeeper/src storygame | grep -E '^\\+' | grep -v '^+++' | grep -i -E "phone|key_evidence|josephine"; then echo "engine code must not name story things"; exit 1; fi
if git diff --cached --name-only $base | grep -E '^storygame/runtime/draft_'; then echo "the draft path must not change"; exit 1; fi
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
.venv/bin/python -m storygame.runtime.entry_snapshots check > {WORK}/out/snap.txt 2>&1 || {{ cat {WORK}/out/snap.txt; echo "entry snapshots are stale; run entry_snapshots write"; exit 1; }}
n=$(grep -c "def test_.*lock" packages/worldkeeper/tests/test_locks.py || true)
[ "$n" -ge 10 ] || {{ echo "need at least 10 lock tests in packages/worldkeeper/tests/test_locks.py, found $n"; exit 1; }}
m=$(grep -c "def test_.*opens" tests/test_story_opens.py || true)
[ "$m" -ge 4 ] || {{ echo "need at least 4 opens tests in tests/test_story_opens.py, found $m"; exit 1; }}
grep -q "tests/test_story_opens.py" tests/shard_durations.json || {{ echo "tests/test_story_opens.py is missing from tests/shard_durations.json"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 packages/worldkeeper/tests/test_locks.py tests/test_story_opens.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 {WK_TESTS} {STORY_TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "opens-lock",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "opens-lock",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3600,
            "check_timeout_s": 1200,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/opens-lock.patch"],
            "verified": "Item and worldkeeper entities accept `opens`; ids must name lockable things (a locked/unlocked axis), else the schema and loader refuse; World.opens, keys_for, is_lockable, lock_state, unlock and lock follow the key-held and tied-target rules and refuse with reasons; no existing behaviour, snapshot or draft-path file changes; 10 lock tests and 4 opens tests plus the worldkeeper, loader, snapshot and draft tests pass.",
        }
    ],
}
Path(__file__).with_name("opens-lock-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
