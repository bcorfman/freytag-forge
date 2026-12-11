"""Ringer manifest: T1 of the 1C Watch rebuild, renames, names and new records through story_cli (owner, 2026-12-08)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/watch-ids"
SRC = "data/stories/continuity-initiative/source"
CLI = ".venv/bin/python -m storygame.story_cli --story continuity-initiative"

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Leave changes uncommitted; the check exports the whole diff as a patch. You may change only files under {SRC}/ (catalog.yaml and scenes/*.yaml, scenes/*.match.yaml). Do NOT regenerate entry snapshots, do NOT edit data/stories/continuity-initiative/entry/, do NOT edit any test, and do NOT hand-edit YAML: every edit goes through `{CLI} <command>` (run from the repository root; the story's source tree is {SRC}).

TASK. The continuity story's scene 1C is being rebuilt around a new beat (a transfer van arrives at a dock ramp and the player may slip her watch into a captive's hand). This task does ONLY the identifier work, in this exact order, one command per line. After EVERY command run `{CLI} fmt --check` and fix nothing by hand; if a command is rejected, read the error, correct the command's form (never the intent) and retry, and write what you changed in a comment at the end of your final message.

Renames (each also rewrites every reference across files):
{CLI} rename entity:prisoner_number_record player_watch
{CLI} rename entity:observation_shaft dock_ramp
{CLI} rename entity:processing_line intake_bay
{CLI} rename entity:identification_numbers blanket_stencils
{CLI} rename fact:processing_numbers_copied possible_friend_reached
{CLI} rename fact:evidence_gap_processing_numbers possible_friend_unreached
{CLI} rename claim:k_sl_1c_c_copy_numbers k_sl_1c_c_reach_her
{CLI} rename outcome:i_1c_freight_transfer/copy_numbers reach_her

If a claim rename is refused because the claim is frozen and needs retirement, rerun that same command with `--retire "rebuilt 1C beat"`. Do not use --retire for anything else.

Names:
{CLI} add-name designation_group "C-118"
{CLI} add-name friend_designation "$designation_group-07"
If add-name rejects a `$` reference inside a name, use the literal `C-118-07` as friend_designation and report that.

Catalog fields:
{CLI} set entity:player_watch.name "$player's watch"
{CLI} set entity:player_watch.scoped_aliases '[watch]'
{CLI} set entity:player_watch.hidden false
{CLI} set entity:dock_ramp.name "dock ramp"
{CLI} set entity:dock_ramp.scoped_aliases '[ramp, ramp door]'
{CLI} set entity:intake_bay.name "intake bay"
{CLI} set entity:blanket_stencils.name "stenciled numbers"
{CLI} set entity:blanket_stencils.scoped_aliases '[stencils, blanket numbers, numbers]'
(If `set` refuses a key that does not yet exist, use the nearest documented form from `{CLI} set --help` and `new --help`; do not hand-edit.)

New item and facts:
{CLI} new item transfer_van --name "transfer van" --kind vehicle --fixed --scoped-alias van --scene "1C=loading_docks" --text "1C=backed up to the top of the dock ramp, engine idling"
{CLI} new fact 1C designation_compared --purpose "$player compared the blanket numbers on the ramp with the last line of $friend's sequence."
{CLI} new fact 1C ramp_closing_warned --purpose "The last captives are on the ramp and the ramp door is about to close."
{CLI} new fact 3A watch_with_friend --purpose "$player's watch is on $friend's wrist."
(Use `{CLI} new item --help` and `new fact --help` for the exact flags; the intent is a fixed vehicle item placed in scene 1C at loading_docks with that text, and three new facts with those purposes. Quote shell strings so `$player` and `$friend` stay literal; use single quotes.)

Finish with: `{CLI} fmt --check`, `{CLI} names --check`, and
grep -rIn -E "prisoner_number_record|observation_shaft|processing_line|identification_numbers|processing_numbers_copied|evidence_gap_processing_numbers|k_sl_1c_c_copy_numbers" {SRC}
which must print nothing (the word "observation shaft" or "identification numbers" with spaces inside prose is allowed to remain for now; later tasks rewrite prose). Do not touch prose text in this task."""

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
git diff --cached $base > {WORK}/out/watch-ids.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in {SRC}/*.yaml) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "{SRC}/catalog.yaml" || {{ echo "catalog.yaml was not changed"; exit 1; }}
echo "$changed" | grep -qx "{SRC}/scenes/1C.yaml" || {{ echo "1C.yaml was not changed"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
{CLI} fmt --check
{CLI} names --check
left=$(grep -rIn -E "prisoner_number_record|observation_shaft|processing_line|identification_numbers|processing_numbers_copied|evidence_gap_processing_numbers|k_sl_1c_c_copy_numbers" {SRC} || true)
[ -z "$left" ] || {{ echo "old ids remain:"; echo "$left"; exit 1; }}
grep -q "player_watch:" {SRC}/catalog.yaml || {{ echo "player_watch is not in the catalog"; exit 1; }}
grep -q "dock_ramp:" {SRC}/catalog.yaml || {{ echo "dock_ramp is not in the catalog"; exit 1; }}
grep -q "transfer_van" {SRC}/scenes/1C.yaml || {{ echo "transfer_van is not in 1C"; exit 1; }}
grep -q "designation_compared" {SRC}/scenes/1C.yaml || {{ echo "designation_compared is not in 1C"; exit 1; }}
grep -q "ramp_closing_warned" {SRC}/scenes/1C.yaml || {{ echo "ramp_closing_warned is not in 1C"; exit 1; }}
grep -q "watch_with_friend" {SRC}/scenes/3A.yaml || {{ echo "watch_with_friend is not in 3A"; exit 1; }}
grep -q "possible_friend_reached" {SRC}/scenes/1C.yaml || {{ echo "possible_friend_reached is not in 1C"; exit 1; }}
grep -q "k_sl_1c_c_reach_her" {SRC}/scenes/1C.yaml || {{ echo "claim was not renamed"; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 120 ] || {{ echo "check took $elapsed s, budget 120 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "watch-ids",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "watch-ids",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 300,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/watch-ids.patch"],
            "verified": "Old shaft and number ids are renamed through story_cli, the new names, item and facts exist, and fmt and names checks pass.",
        }
    ],
}
Path(__file__).with_name("watch-ids-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
