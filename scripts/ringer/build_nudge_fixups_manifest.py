"""Ringer manifest: four test and fixture fixups after the nudge and the continuity nudge lines (owner, 2026-12-07)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/nudge-fixups"
T = (
    "tests/test_draft_turn.py tests/test_lighthouse_discovery_copy.py tests/test_regen_shard_durations.py "
    "tests/test_draft_nudge.py tests/test_story_names.py"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only: tests/test_draft_turn.py, tests/test_lighthouse_discovery_copy.py and tests/shard_durations.json. Do not edit anything else; do not weaken any assertion.

BACKGROUND. In the new turn (draft turn), a due handoff whose eligible staged deliveries all carry `nudge_text` no longer forces the handoff: the model's reply is kept, the authored nudge line is appended once, nothing is committed and the scene does not move (storygame/runtime/draft_nudge.py). The continuity story's scene 1A delivery federal_program_known now has a nudge_text, and the lighthouse fixture's brass_key_found delivery has one (tests/fixtures/stories/lighthouse-keeper-discovery/handoffs.yaml). Three tests now fail for that reason or for stale bookkeeping. Fix exactly these:

1. tests/test_draft_turn.py::test_opens_line_stays_first_through_a_handoff_fallback currently expects a forced handoff in the continuity story's scene 1A at line 15 (scene becomes 1B, "Draft prose." is replaced). The test's purpose is that the engine-added "<player> opens the drawer." segment stays FIRST in the published text when a handoff is due. Rewrite the expectations for the nudge: the scene stays 1A, the published text starts with the opens-the-drawer sentence (exactly once), the model's "Draft prose." is kept after it, and the 1A nudge line follows (take the exact expected text from the compiled package's delivery federal_program_known .nudge_text rather than hard-coding words; look at how the test reads other story text). Rename the test to `test_opens_line_stays_first_through_a_handoff_nudge` and keep it in the same place. Keep every other assertion in the file as is.
2. tests/test_lighthouse_discovery_copy.py::test_copy_differs_from_original_only_by_earn_when_line compares tests/fixtures/stories/lighthouse-keeper-discovery (COPY) with its ORIGINAL fixture and requires every file to be byte-identical except knowledge.yaml, which may gain exactly one earn_when line. COPY's handoffs.yaml now also has one extra line, `nudge_text: Tom's bench looks like it deserves a closer search.` under the delivery, added on purpose for the nudge tests. Edit the test (tests/test_lighthouse_discovery_copy.py only; do NOT touch either fixture) so that handoffs.yaml is treated the way knowledge.yaml is: its only allowed difference is exactly one added line, that nudge_text line, present once in the copy and absent from the original; everything else byte-identical. Rename the test to `test_copy_differs_from_original_only_by_earn_when_and_nudge_lines`. Keep the other assertions.
3. tests/test_regen_shard_durations.py::test_real_manifest_covers_test_files fails because tests/shard_durations.json has no entries for packages/worldkeeper/tests/test_held_key.py, packages/worldkeeper/tests/test_locks.py, packages/worldkeeper/tests/test_set_opens.py and tests/test_draft_held_use.py. Time each of the four files with pytest (`--durations=0`, single process) and add an entry for each in the same format and order as the existing entries (look at how existing entries for packages/worldkeeper/tests files appear). Do not touch other entries.

Run: {T} — all must pass."""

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
git diff --cached $base > {WORK}/out/nudge-fixups.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in tests/test_draft_turn.py|tests/test_lighthouse_discovery_copy.py|tests/shard_durations.json) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "tests/test_draft_turn.py" || {{ echo "test_draft_turn.py was not changed"; exit 1; }}
echo "$changed" | grep -qx "tests/shard_durations.json" || {{ echo "shard_durations.json was not changed"; exit 1; }}
removed=$(git diff --cached $base -U0 tests/shard_durations.json | grep -E '^-' | grep -v '^---' || true)
[ -z "$removed" ] || [ "$(echo "$removed" | wc -l)" -le 2 ] || {{ echo "existing shard entries were removed: $removed"; exit 1; }}
grep -q "test_copy_differs_from_original_only_by_earn_when_and_nudge_lines" tests/test_lighthouse_discovery_copy.py || {{ echo "copy test was not renamed"; exit 1; }}
grep -q "test_opens_line_stays_first_through_a_handoff_nudge" tests/test_draft_turn.py || {{ echo "test was not renamed"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 {T} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 600 ] || {{ echo "check took $elapsed s, budget 600 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "nudge-fixups",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "nudge-fixups",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/nudge-fixups.patch"],
            "verified": "The opens-line handoff test expects the nudge, the lighthouse copy test allows exactly the earn_when line and the nudge line, the shard duration manifest covers the four missing files, and the named tests pass.",
        }
    ],
}
Path(__file__).with_name("nudge-fixups-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
