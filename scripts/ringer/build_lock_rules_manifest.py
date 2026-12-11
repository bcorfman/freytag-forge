"""Ringer manifest: offer `opens` to the model, and refuse lock changes without a held tied key (owner yes, 2026-12-06)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/lock-rules"

COMMON = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 6 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. Engine code names no story things (no phone, no key_evidence, no Josephine). Do not run or edit Step 4 tests (tests/test_step4_*.py) or anything under .plans/: the orchestrator checks the frozen payloads. Another worker edits other files at the same time; touch only the files you own.

BACKGROUND. Earlier tasks gave the world model `opens` (what a thing opens), a `locked`/`unlocked` axis (a lockable thing declares an axis with exactly those two poles) and `World.opens`, `keys_for`, `is_lockable`, `lock_state`, `unlock`, `lock`, `set_opens` (packages/worldkeeper/src/worldkeeper/model.py; tests in packages/worldkeeper/tests/test_locks.py and test_set_opens.py). The draft path accepts an optional `opens` on a reply addition and refuses `bad_opens` (storygame/runtime/draft_additions.py, tests/test_draft_opens.py shows how to build a state with a lockable thing; reuse its helper or fixture)."""

SPEC_A = f"""{COMMON}

YOUR TASK (task A): a reply that sets a lock may do so only through a held, tied key.

FILES YOU OWN: packages/worldkeeper/src/worldkeeper/model.py, packages/worldkeeper/tests/test_held_key.py (new), storygame/runtime/draft_changes.py, storygame/runtime/draft_repair.py, tests/test_draft_lock_change.py (new), tests/shard_durations.json. Touch nothing else.

DESIGN (owner-approved).
1. worldkeeper: `World.key_held_for(target_id, by) -> str | None`: the id of the first key (by sorted id) in `keys_for(target_id)` that `by` holds (use `World.holds`, so a key inside a bag the person holds counts), else None; None for unknown ids or when `by` is None.
2. storygame/runtime/draft_changes.py, the `state` op branch of the apply function: when the value the model names matches the lock axis of the thing (the axis whose poles are exactly locked and unlocked, found through `world.axis_for_value`; check with `world.is_lockable(thing)` and the axis name/poles, no name lists), then BEFORE changing anything: the change must name a person (`by`) who holds a key tied to the thing, `world.key_held_for(thing, by_id)`; if there is none, refuse with the new code `lock_needs_key` at step 7 on field `changes.<index>` (same `_refusal(7, code, [field])` shape as `undeclared_state`), changing nothing. When there is one, perform the change through `world.unlock(key, thing, by=by_id)` / `world.lock(...)` (so the axis machinery and its own refusals are used; map a refusal to `change_refused` as the branch does now) and keep the applied record's shape exactly as the branch builds it today (op, thing, by, value, axis, previous). A reply that sets the lock to the state it is already in keeps today's behaviour for any axis (no new refusal): only a real change needs the key. Read how `by` is turned into an entity id elsewhere in the same function and reuse it. Every other state change, open/closed and others, is untouched.
3. storygame/runtime/draft_repair.py: add `lock_needs_key` to `_REASONS` with exactly this text: "A lock changes only when the person holds a key that goes with it."
4. Do NOT change the request text (draft_request.py, draft_wire.py): another worker owns them.

TESTS. packages/worldkeeper/tests/test_held_key.py, test names containing `held_key`, at least 5 (held key found; key in a held bag found; key lying in the room not found; key held by someone else not found; untied key not found; unknown ids give None). tests/test_draft_lock_change.py, names containing `lock_change`, at least 7, built like tests/test_draft_opens.py and the state-change tests in tests/test_draft_changes*.py: unlock with a held tied key lands and the record has the usual shape; refused `lock_needs_key` with no key; refused with a key lying on the floor; refused with an untied key held; lock back with the key lands; a lock change to the state it already has is not refused; an open/closed change on a container needs no key (unchanged); a refusal changes nothing in the facts. Each test under 10 s; add the new test files to tests/shard_durations.json like existing entries.
Run: packages/worldkeeper/tests tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py tests/test_loader_*.py — all must pass."""

SPEC_B = f"""{COMMON}

YOUR TASK (task B): tell the model about `opens`, only when a lockable thing is in scope.

FILES YOU OWN: storygame/runtime/draft_request.py, storygame/runtime/draft_wire.py, tests/test_draft_opens_offer.py (new), tests/shard_durations.json, and the existing tests under tests/ that pin the additions format text if one must change (it must not, see below). Touch nothing else.

DESIGN (owner-approved wording).
1. `additions_format(*, people, opportunities, places=False)` in draft_request.py gets a new keyword `locks: bool = False`. When True, "opens" is added to the end of the `optional` list and a new key `"opens"` is added to the dict, with exactly this text: "For a key or similar thing: the name of the locked thing here that it opens." When False the dict must be byte-for-byte what it is today.
2. `_reply_format` gets `has_lock: bool = False` and passes `locks=has_lock`; where the request is built (the flags / `has_state` area near the call to `_reply_format`), compute `has_lock = any(world.is_lockable(entity_id) for entity_id in pool)` the same way the neighbouring `hold` and `seat` flags use `pool`, and pass it.
3. draft_wire.py: allow `opens` in the additions-format key check (the allowed-key set near `"made_from"`) so the wire renderer accepts and renders it like the other fields (read how made_from is rendered).
4. The frozen Step 4 payloads must stay identical: the current story has no lockable thing, so nothing may change for it. Do NOT edit ALWAYS_LINES / CONDITIONAL_LINES or any other instruction text.

TESTS. tests/test_draft_opens_offer.py, names containing `opens_offer`, at least 5, built like tests/test_draft_opens.py and tests/test_draft_request.py: with a lockable thing in scope the additions format lists `opens` as optional with the exact text and the rendered request shows it; without a lockable thing the additions format has no `opens` and equals today's output (compare with `additions_format(people=True, opportunities=False)` rebuilt by hand or an existing test's expectation); a lockable thing outside the narrowed pool does not offer it; the rendered request still passes the wire checker; the real Continuity Initiative first-scene request has no `opens`. Each under 10 s; add the new test file to tests/shard_durations.json.
Run: tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py tests/test_loader_*.py — all must pass."""


def check(spec_files: str, new_tests: str, marker: str, minimum: int, out: str, forbid: str) -> str:
    return f"""set -eo pipefail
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
git diff --cached $base > {WORK}/out/{out}.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case " {spec_files} " in *" $f "*) ;; *) echo "file not owned by this task: $f"; exit 1;; esac
done
if git diff --cached $base -U0 packages/worldkeeper/src storygame | grep -E '^\\+' | grep -v '^+++' | grep -i -E "phone|key_evidence|josephine"; then echo "engine code must not name story things"; exit 1; fi
if git diff --cached $base -U0 -- {forbid} | grep -E '^\\+.*(ALWAYS_LINES|CONDITIONAL_LINES)'; then echo "instruction lines must not change"; exit 1; fi
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
m=$(grep -c "def test_.*{marker}" {new_tests} | awk -F: '{{s+=$NF}} END {{print s}}')
[ "$m" -ge {minimum} ] || {{ echo "need at least {minimum} {marker} tests, found $m"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 {new_tests} --durations=5 -rs > {WORK}/out/{out}-new.txt 2>&1 || {{ cat {WORK}/out/{out}-new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/{out}-new.txt; then echo "a new test was skipped"; cat {WORK}/out/{out}-new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 packages/worldkeeper/tests tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py tests/test_loader_*.py > {WORK}/out/{out}-all.txt 2>&1 || {{ tail -60 {WORK}/out/{out}-all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""


def task(key, spec, check_text, out, verified):
    return {
        "key": key,
        "task_type": "code-feature",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": 3600,
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check_text,
        "expect_files": [f"{WORK}/out/{out}.patch"],
        "verified": verified,
    }


A_FILES = (
    "packages/worldkeeper/src/worldkeeper/model.py packages/worldkeeper/tests/test_held_key.py "
    "storygame/runtime/draft_changes.py storygame/runtime/draft_repair.py tests/test_draft_lock_change.py "
    "tests/shard_durations.json"
)
B_FILES = (
    "storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_opens_offer.py "
    "tests/shard_durations.json"
)
manifest = {
    "run_name": "lock-rules",
    "workdir": WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task(
            "lock-change-needs-key",
            SPEC_A,
            check(
                A_FILES,
                "packages/worldkeeper/tests/test_held_key.py tests/test_draft_lock_change.py",
                "\\(held_key\\|lock_change\\)",
                12,
                "lock-change",
                "storygame/runtime/draft_request.py",
            ),
            "lock-change",
            "World.key_held_for finds a held tied key (held bag counts); a reply that really changes a lock axis without one is refused lock_needs_key and changes nothing; with one it lands through World.unlock/lock with the usual record; other state changes and same-state sets are untouched; 12 new tests plus the worldkeeper, draft, loader and snapshot tests pass.",
        ),
        task(
            "offer-opens",
            SPEC_B,
            check(
                B_FILES,
                "tests/test_draft_opens_offer.py",
                "opens_offer",
                5,
                "offer-opens",
                "storygame/runtime/draft_request.py",
            ),
            "offer-opens",
            "additions_format(locks=True) adds `opens` with the approved text and False is unchanged; the request offers it only when a lockable thing is in the pool; the wire renderer accepts it; the real first scene request has no `opens`; 5 new tests plus the draft, loader and snapshot tests pass.",
        ),
    ],
}
Path(__file__).with_name("lock-rules-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
