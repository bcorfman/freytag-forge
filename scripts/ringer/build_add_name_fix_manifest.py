"""Ringer manifest: fix story_cli add-name dispatch and add the two designation names (owner, 2026-12-09)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/add-name-fix"
SRC = "data/stories/continuity-initiative/source"
CLI = ".venv/bin/python -m storygame.story_cli --story continuity-initiative"
T = "tests/story_source/test_cli_add_name.py tests/story_source/test_cli_core.py tests/story_source/test_cli_edit_addresses.py tests/story_source/test_cli_drop.py tests/test_regen_shard_durations.py"

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Leave changes uncommitted; the check exports the whole diff as a patch. You may change only: storygame/story_cli.py, tests/story_source/test_cli_add_name.py (new), tests/shard_durations.json, and {SRC}/catalog.yaml (only through the story CLI, never by hand).

BUG. `{CLI} add-name <identifier> <name>` always exits 2 and prints nothing. Cause: storygame/story_cli.py `main()` looks the command up in `command_modules` with `args.command`, which is `add-name` (hyphen, from the argparse subcommand), but `discover()` keys the module as `add_name` (underscore, from the file name storygame/story_cmds/cmd_add_name.py). The lookup misses and `main()` falls through to a bare `return 2`. Fix: in `main()`, look the module up under the underscore form of the command name (replace "-" with "_") wherever `command_modules` is indexed or tested, keeping the special case for `rename-many`. Do not rename the argparse subcommand and do not change cmd_add_name.py. A bare silent `return 2` for an unknown command is also wrong: make it print `unknown command: <name>` to stderr and still return 2.

TESTS (write first, in tests/story_source/test_cli_add_name.py; copy the pattern at the top of tests/story_source/test_cli_edit_addresses.py: copy data/stories/continuity-initiative/source into tmp_path and point the CLI at the copy the same way that file does). Every test calls `main([...])` with the real command words, never `run()` directly:
1. `main(["add-name", "sample_group", "C-999"])` returns 0 and the copy's catalog.yaml `names` mapping holds `sample_group: {{name: C-999}}`.
2. A second `add-name sample_group ...` returns 2 and writes `already exists` to stderr (use capsys).
3. An invalid identifier such as `Bad-Id` returns 2 and writes `invalid name identifier` to stderr.
4. After a successful add-name, `main(["names", "--check"])` and `main(["fmt", "--check"])` return 0 on the copy.
5. `main(["no-such-command"])` returns 2 (argparse may exit; match how test_cli_core.py tests an unknown command, and keep the test only if the current behavior is deterministic).
Add `tests/story_source/test_cli_add_name.py` to tests/shard_durations.json with a plausible float (time it with `.venv/bin/python -m pytest -n 0 tests/story_source/test_cli_add_name.py --durations=5` and use the measured total). Report any test over 10 seconds.

THEN, with the fix in place, add the two names to the real story with exactly these commands, one per line:
{CLI} add-name designation_group "C-118"
{CLI} add-name friend_designation "C-118-07"
Use the literal "C-118-07" for the second name (do not nest a `$` reference inside a name). Then run `{CLI} fmt --check` and `{CLI} names --check`; both must pass. Do not hand-edit the catalog. Report any command that was rejected.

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
git diff --cached $base > {WORK}/out/add-name-fix.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/story_cli.py|tests/story_source/test_cli_add_name.py|tests/shard_durations.json|{SRC}/catalog.yaml) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "storygame/story_cli.py" || {{ echo "story_cli.py was not changed"; exit 1; }}
echo "$changed" | grep -qx "tests/story_source/test_cli_add_name.py" || {{ echo "test_cli_add_name.py is missing"; exit 1; }}
echo "$changed" | grep -qx "{SRC}/catalog.yaml" || {{ echo "catalog.yaml was not changed"; exit 1; }}
grep -q "test_cli_add_name.py" tests/shard_durations.json || {{ echo "shard_durations.json has no entry for test_cli_add_name.py"; exit 1; }}
grep -q "main(\\[" tests/story_source/test_cli_add_name.py || {{ echo "tests must call main([...])"; exit 1; }}
! grep -n "cmd_add_name\\|import run\\|\\.run(" tests/story_source/test_cli_add_name.py || {{ echo "tests must not call run() directly"; exit 1; }}
grep -q "designation_group:" {SRC}/catalog.yaml || {{ echo "designation_group is not in the catalog"; exit 1; }}
grep -q "friend_designation:" {SRC}/catalog.yaml || {{ echo "friend_designation is not in the catalog"; exit 1; }}
grep -q "C-118" {SRC}/catalog.yaml || {{ echo "C-118 is not in the catalog"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
{CLI} fmt --check
{CLI} names --check
.venv/bin/python -m pytest -n 4 -q {T}
.venv/bin/ruff format --check storygame/story_cli.py tests/story_source/test_cli_add_name.py
.venv/bin/ruff check storygame/story_cli.py tests/story_source/test_cli_add_name.py
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 240 ] || {{ echo "check took $elapsed s, budget 240 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "add-name-fix",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "add-name-fix",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 420,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/add-name-fix.patch"],
            "verified": "story_cli add-name dispatches through main(), tests call main(), and the two designation names exist in the catalog with fmt and names checks passing.",
        }
    ],
}
Path(__file__).with_name("add-name-fix-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
