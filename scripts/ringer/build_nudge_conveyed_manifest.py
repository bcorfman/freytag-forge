"""Ringer manifest: no nudge when the reply already conveys the delivery (owner design 2026-12-07, follow-up fix)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/nudge-conveyed"
TESTS = (
    "tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py tests/test_pacing_handoff.py tests/test_handoff_typed_tiebreak.py "
    "tests/test_incident_handoff_guard.py packages/worldkeeper/tests"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only storygame/runtime/draft_nudge.py, storygame/runtime/draft_judge.py and tests/test_draft_nudge.py (and tests/shard_durations.json only if a test file is added). Do not edit anything else.

PROBLEM. The new turn's nudge (storygame/runtime/draft_nudge.py, used by draft_judge._commit) appends a delivery's authored `nudge_text` and commits nothing whenever every eligible staged delivery has a nudge_text. That is wrong when the model's reply already conveys the delivery. Example: lighthouse delivery brass_key_found, must_convey [[brass key], [Ada finds]]; a reply "Ada finds the brass key." currently publishes "Ada finds the brass key. <nudge>" and leaves brass_key_found uncommitted, so the prose says the key was found while the world says it was not. The existing test `test_nudge_text_conveying_reply_is_pinned_to_nudge_path` pins this wrong result.

DESIGN (owner-approved intent: the nudge replaces only the forced REPLACEMENT).
1. Today's Engine._prepare_handoff replaces the reply with fallback text only when `Engine._missing_handoff_terms(deliveries.values(), proposal.narration)` is non-empty. The nudge path must be taken only in that same situation: every eligible staged delivery has a nudge_text AND the reply lacks the must_convey words of at least one eligible staged delivery (use the same `unconveyed_terms` helper, on the same narration text `_prepare_handoff` checks, i.e. `proposal.narration`). When the reply does convey every eligible staged delivery, call `engine._prepare_handoff` exactly as before the nudge existed: the model's reply is kept, the delivery's facts are committed and the scene moves on by its normal bridge. No nudge line, no handoff_nudged fact in that case.
2. Keep everything else about the nudge path as built (once per delivery, handoff_nudged fact, no transition). Do not change any other file or behaviour.

TESTS (each under 10 s). Edit tests/test_draft_nudge.py. Write the changed tests FIRST and see them fail on the assertion before you change the code; say in your final message what the first failure was. Replace `test_nudge_text_conveying_reply_is_pinned_to_nudge_path` with tests whose names contain `nudge_conveyed`, at least 3: (a) a reply that conveys both must_convey groups with a nudge_text present is NOT nudged: the published text has no nudge line, brass_key_found is committed, no handoff_nudged fact; pin from the real run whether the scene moves (say what you pinned); (b) a reply that conveys only one of the two groups (for example mentions the brass key but not "Ada finds") IS nudged and commits nothing; (c) a reply that lacks both is nudged as before. All earlier nudge_text tests must still pass unchanged.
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
git diff --cached $base > {WORK}/out/nudge-conveyed.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/runtime/draft_nudge.py|storygame/runtime/draft_judge.py|tests/test_draft_nudge.py|tests/shard_durations.json) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
git diff --cached $base -U0 storygame/runtime/draft_nudge.py storygame/runtime/draft_judge.py | grep -q 'unconveyed_terms\\|_missing_handoff_terms' || {{ echo "the reply is not checked against the must_convey words"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
m=$(grep -c "def test_.*nudge_conveyed" tests/test_draft_nudge.py || true)
[ "$m" -ge 3 ] || {{ echo "need at least 3 nudge_conveyed tests, found $m"; exit 1; }}
if grep -q "conveying_reply_is_pinned_to_nudge_path" tests/test_draft_nudge.py; then echo "the wrong pinned test is still there"; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 tests/test_draft_nudge.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "nudge-conveyed",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "nudge-conveyed",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 1200,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/nudge-conveyed.patch"],
            "verified": "A due handoff whose reply already conveys every eligible staged delivery is handled as before the nudge (reply kept, facts committed, normal bridge); only a reply that lacks must_convey words gets the nudge; the draft, loader, snapshot and worldkeeper tests pass.",
        }
    ],
}
Path(__file__).with_name("nudge-conveyed-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
