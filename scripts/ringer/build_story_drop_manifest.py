"""Ringer manifest: story_cli drop command and match-claim key creation for the 1C rebuild (owner, 2026-12-08)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/story-drop"
T = (
    "tests/story_source/test_cli_drop.py tests/story_source/test_cli_core.py "
    "tests/story_source/test_cli_edit_addresses.py tests/story_source/test_cmd_impact.py "
    "tests/test_regen_shard_durations.py"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only: storygame/story_cmds/cmd_drop.py (new), storygame/story_cmds/cmd_set.py, tests/story_source/test_cli_drop.py (new) and tests/shard_durations.json. Do not edit any story source under data/, and do not weaken or delete any existing test.

BACKGROUND. `python -m storygame.story_cli --story continuity-initiative set <address> <yaml>` edits one authored YAML value (storygame/story_cmds/cmd_set.py; commands are auto-discovered from storygame/story_cmds/cmd_*.py, each with add_parser(commands, add_global_options) and run(args, root)). Every write re-validates the whole tree (`_diagnostics`) and rolls the file back when validation fails. Two things are missing and the next story edits need them.

1. A new command `story_cli drop <address>`. It removes the single mapping key at the address (the same address syntax as `set`, resolved with the same `_locate`, subject to the same `_refusal`). It prints the same unified diff (and honours --json the same way). Rules: unknown address or an address with no existing key exits 2 with the message "unknown address or missing field: <address>"; an address whose parent is a list is refused with exit 1 and a message pointing the caller to `set --drop` for list items; after the write it re-validates the whole tree and restores the original bytes on any diagnostic (print them, exit 1), exactly as `set` does. Reuse cmd_set's helpers rather than copying them (import them; keep behaviour identical). It must work for these three cases, each of which must be tested: (a) dropping a whole fact record from the catalog or scene source, e.g. `fact:<id>`; (b) dropping a delivery's entry from a scene's `.match.yaml` (`delivery:<id>` when its entry lives in the match file); (c) dropping a single key of a delivery such as its `scene` key (`delivery:<id>.scene`). Determine the right address forms by reading how `_locate` and `_find_record` work for these kinds; if one of the three cannot be addressed at all today, make the smallest change to `_locate`/`_find_record` that allows it and say so in a comment.

2. `set` must create a missing match key. A claim's match fields (`aliases`, `action_evidence`, `must_convey`, `leak_terms`) currently route to the scene's `.match.yaml` file only if the key already exists there; if the key is missing but the claim already has an entry in the match file, the value falls through to the scene file, which is wrong. Change `set` so that, for a claim that already has an entry in the match file, setting one of those four fields that does not yet exist creates it in the match file. A claim with no match entry keeps its current behaviour. Setting an existing key keeps working exactly as before.

TESTS (write them first, in tests/story_source/test_cli_drop.py, using a copy of data/stories/continuity-initiative/source in tmp_path like tests/story_source/test_cli_edit_addresses.py does, and calling `storygame.story_cli.main`). IMPORTANT: other tasks will later delete or rename many continuity story records, so these tests must NOT depend on story content that is about to change. Each test must create what it drops itself: first use `set` or `new` on the copy to add a throwaway key or record (for example a new fact via `new fact`, a new key on an existing delivery, a new match entry), then drop it and assert the file no longer holds it and that the rest of the file is byte-identical to before the throwaway was added. Cover: drop a catalog or scene fact; drop a match-file delivery entry; drop a delivery key; unknown address exits 2 and changes nothing; a list-item address is refused; a drop that would leave the tree invalid is rolled back byte-for-byte (create a fact that another record references, drop it, and assert exit 1 and the original bytes); `--json` output; and the missing match-claim key is created in the match file (and a claim with no match entry keeps its old behaviour). Every test must assert on observable file content, never just on the exit code. Time every new test; none should take over 10 seconds; report any that do. Add tests/story_source/test_cli_drop.py to tests/shard_durations.json in the existing format and order (time the file with pytest --durations=0 in a single process).

Run: {T} — all must pass. Also run `.venv/bin/ruff format --check` and `.venv/bin/ruff check` on the .py files you touched."""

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
git diff --cached $base > {WORK}/out/story-drop.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/story_cmds/cmd_drop.py|storygame/story_cmds/cmd_set.py|tests/story_source/test_cli_drop.py|tests/shard_durations.json) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "storygame/story_cmds/cmd_drop.py" || {{ echo "cmd_drop.py was not added"; exit 1; }}
echo "$changed" | grep -qx "tests/story_source/test_cli_drop.py" || {{ echo "test_cli_drop.py was not added"; exit 1; }}
echo "$changed" | grep -qx "tests/shard_durations.json" || {{ echo "shard_durations.json was not changed"; exit 1; }}
removed=$(git diff --cached $base -U0 tests/shard_durations.json | grep -E '^-' | grep -v '^---' || true)
[ -z "$removed" ] || {{ echo "existing shard entries were removed: $removed"; exit 1; }}
grep -q "match" tests/story_source/test_cli_drop.py || {{ echo "no match-claim test"; exit 1; }}
grep -q "rolled\\|rollback\\|original" tests/story_source/test_cli_drop.py || {{ echo "no rollback test"; exit 1; }}
grep -q "read_bytes" tests/story_source/test_cli_drop.py || {{ echo "tests do not compare file bytes"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 --durations=10 {T} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
.venv/bin/python -m storygame.story_cli --story continuity-initiative drop --help > /dev/null
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 600 ] || {{ echo "check took $elapsed s, budget 600 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "story-drop",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "story-drop",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/story-drop.patch"],
            "verified": "story_cli drop removes a mapping key (fact, match-file delivery entry, delivery key) with rollback, set creates a missing match-claim key in the match file, and the new and neighbouring CLI tests pass.",
        }
    ],
}
Path(__file__).with_name("story-drop-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
