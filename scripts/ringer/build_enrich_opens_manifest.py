"""Ringer manifest: the draft path checks an invented thing's `opens` (owner-approved order, 2026-12-06, step 3)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/enrich-opens"
TESTS = (
    "packages/worldkeeper/tests tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py "
    "tests/test_package_view_scope.py tests/test_loader_*.py tests/test_story_package_cache.py"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only under packages/worldkeeper/, storygame/runtime/ and tests/ (including tests/shard_durations.json). Do not edit .plans/, scripts/, docs/ or data/. Do NOT edit storygame/runtime/draft_request.py, draft_wire.py or any ALWAYS_LINES / CONDITIONAL_LINES: the text the model sees must not change in this task, so the frozen Step 4 payloads stay identical.

PROBLEM. The narrator sometimes invents a key-type thing. An invented thing must never open or lock something it is not tied to. The previous task gave the world model `opens` (what a thing opens), a `locked`/`unlocked` axis, and `World.opens`, `keys_for`, `is_lockable`, `lock_state`, `unlock`, `lock` (read packages/worldkeeper/src/worldkeeper/model.py and its tests/test_locks.py). This task teaches the draft path to accept an optional `opens` on an addition and to refuse it unless it is valid. Nothing offers the field to the model yet (the owner will approve that wording later), so every behaviour here is reached only through parsed replies in tests.

DESIGN (owner-approved in outline; follow it).
1. worldkeeper: `World.set_opens(key_id, target_id) -> OpResult`. Refuses (OpResult(False) via `self._bad`) when the key is unknown, the target is unknown or not lockable, or key == target. It stores the tie as a fact (like other dynamic facts in model.py, so it survives a world rebuilt from facts and copies with the facts), and `opens(key_id)` / `keys_for(target_id)` then include these fact-backed ties as well as the schema ones, sorted and without duplicates. Tests in packages/worldkeeper/tests/test_locks.py style, new file packages/worldkeeper/tests/test_set_opens.py, every test name containing `set_opens`, at least 6 tests (works; refuses unknown key, unknown target, non-lockable target, itself; survives rebuild from the same facts; keys_for includes it; unlock then works for the tied key held by the actor and refuses an untied one).
2. storygame/runtime/draft_reply.py: `Addition` gets `opens: str | None = None` (last field, default None so every existing constructor call still works). `_addition` accepts an optional `opens` key: a non-empty string of at most 80 characters (same helper as made_from names), allowed only when the kind is thing, container or supporter; for a character, group or area refuse with `_refuse("bad_value", f"{{field}}.opens")`. Add "opens" to the allowed key set.
3. storygame/runtime/draft_additions.py: in `apply_additions`, after the existing validations and before anything is created (put it with the other per-addition validation steps, so nothing is staged on refusal), every addition with `opens` must satisfy: its text binds (`bind_name`) to exactly one entity (status "bound"); that entity is lockable (`world.is_lockable`); and it is in reach of the scene, using the same rule the parent check uses (`reachable_places`; the target's area must be in the reachable set). Otherwise refuse with the new code `bad_opens` on field `additions.<i>.opens` (same `_refusal` shape as the others; step 7). Also refuse `bad_opens` when the reply gives `opens` naming the addition itself or another addition of the same reply (a key may only open something that already existed). After the batch is created and described, call `world.set_opens(created key id, target id)`; if that refuses, restore the snapshot and refuse `bad_opens`. Add the target id to the addition's record in `records` as `"opens": <target id>` only when set (leave the record unchanged otherwise, so existing record shape tests do not change).
4. storygame/runtime/draft_repair.py: `reason_for` raises KeyError for an unknown code, so add `bad_opens` to `_REASONS`: "A thing may open only a locked or unlocked thing that is here." Keep it that exact text.
5. An addition WITHOUT `opens` behaves exactly as before. Do not add any rule that guesses from a thing's name that it is a key; no word lists, no name parsing. Engine code names no story things (no phone, no key_evidence, no Josephine).

TESTS (each under 10 seconds alone). New file tests/test_draft_opens.py, every test name containing `draft_opens`, at least 8 tests, built the way tests/test_draft_additions*.py and tests/test_draft_reply*.py build states and replies (look at them first; reuse their helpers). Use a small story package or fixture that has a lockable thing (a thing declaring `- locked: []` then `- unlocked: []` under axes) in the starting place; if an existing fixture has none, build one in the test the way tests/test_story_opens.py does. Cases: parser accepts `opens` on a thing and keeps it; parser refuses it on a character and on an area; an addition opening a lockable thing in reach is created and `world.opens(new_id)` answers the target and the applied record carries it; a key in the same reply with the target also created in that reply refuses; unknown target name refuses `bad_opens`; a non-lockable target refuses; a lockable target in an unreachable place refuses; refusal creates nothing (no new entity, facts unchanged); an addition without `opens` is unchanged; `reason_for(7, "bad_opens")` returns the exact text. Add the new test files to tests/shard_durations.json the way existing entries look (measure with --durations), including packages/worldkeeper/tests/test_set_opens.py only if that folder is listed there (check how test_locks.py was handled by the previous task: it was not listed if the file has no worldkeeper entries; match that).

DO NOT run or edit Step 4 tests (tests/test_step4_*.py) or the files under .plans/: the orchestrator checks the frozen payloads afterwards. Run the test files below and report the result; all must pass.
{TESTS}"""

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
git diff --cached $base > {WORK}/out/enrich-opens.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in packages/worldkeeper/*|storygame/runtime/*|tests/*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
for f in storygame/runtime/draft_request.py storygame/runtime/draft_wire.py; do
  if echo "$changed" | grep -qx "$f"; then echo "$f must not change: the model's text stays frozen"; exit 1; fi
done
if git diff --cached $base -U0 packages/worldkeeper/src storygame | grep -E '^\\+' | grep -v '^+++' | grep -i -E "phone|key_evidence|josephine"; then echo "engine code must not name story things"; exit 1; fi
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
n=$(grep -c "def test_.*set_opens" packages/worldkeeper/tests/test_set_opens.py || true)
[ "$n" -ge 6 ] || {{ echo "need at least 6 set_opens tests, found $n"; exit 1; }}
m=$(grep -c "def test_.*draft_opens" tests/test_draft_opens.py || true)
[ "$m" -ge 8 ] || {{ echo "need at least 8 draft_opens tests, found $m"; exit 1; }}
grep -q "tests/test_draft_opens.py" tests/shard_durations.json || {{ echo "tests/test_draft_opens.py is missing from tests/shard_durations.json"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 packages/worldkeeper/tests/test_set_opens.py tests/test_draft_opens.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "enrich-opens",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "enrich-opens",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3600,
            "check_timeout_s": 1200,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/enrich-opens.patch"],
            "verified": "World.set_opens stores a fact-backed tie; Addition.opens parses on things only; the draft path refuses bad_opens (unknown, non-lockable, unreachable, same-reply target) without staging anything and records the tie when valid; repair text for bad_opens exists; the model's request text files are untouched; 6 set_opens and 8 draft_opens tests plus the worldkeeper, draft, loader and snapshot tests pass.",
        }
    ],
}
Path(__file__).with_name("enrich-opens-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
