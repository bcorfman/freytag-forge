"""Ringer manifest: tests for the officer drawer slam heard from another room and the return narration (owner, 2026-12-20).

One task, tests only. The story edits (data/stories/continuity-initiative, story CLI) are already made and committed in the throwaway
base clone below; the worker must not touch data/.
"""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/ram-return"
BASE = "/home/bcorfman/dev/ringer-work/ram-base"
NEW_TEST = "tests/test_1a_drawer_ram_return.py"

SPEC = f"""Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here; never edit anything outside it. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (that link is only the shared virtualenv; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 <files>`. Leave changes uncommitted. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files. Edit ONLY files under tests/ (never data/, docs/, scripts/, storygame/ or packages/). The new test file must be listed in tests/shard_durations.json: run `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src .venv/bin/python scripts/regen_shard_durations.py --missing-only` (the one allowed use of scripts/).

BACKGROUND. Story scene 1A (data/stories/continuity-initiative/source/scenes/1A.yaml, already edited, read it but do not change it). At scene turn 8 with the patrol in the house, the pacing beat `officer_rams_drawer_1a` fires: Officer Reyes rams the workstation drawer shut, creating a gap. It sets facts `drawer_gap_pointed_out` and (new) `officer_rammed_drawer`. It is declared `where: kitchen`. It now also has an `elsewhere` text, delivered when Kristin is not in the kitchen (the beat still fires and sets both facts). Two new beats were added: `officer_witness_check_1a` (turn 8, where kitchen, no text, sets new fact `drawer_ram_witnessed` when Kristin is in the kitchen at the slam) and `drawer_gap_found_on_return_1a` (turn 8, where kitchen, trailing; when `officer_rammed_drawer` true, `drawer_ram_witnessed` false, `key_evidence_recovered` false; so it fires once, the first turn Kristin is in the kitchen after an unseen slam). It has two say entries: [0] used while `patrol_in_house` is true (Reyes at the workstation says he looked through the desk), [1] plain text otherwise. Both verbatim.

YOUR TASK: tests only.
1. tests/test_markdown_story_package.py `test_loader_rejects_incomplete_knowledge_catalog`: the "facts" case pops the scene's last fact (`scene["facts"].popitem()`), which now is a new fact, so the expected message no longer matches. Change it to pop the fact named `drawer_initials_found` by name (keep the other case as is; keep the parametrization and expected messages).
2. tests/story_source/test_cmd_new.py `test_new_beat_at_turn_inserts_in_the_middle`: the beat before the inserted one is now `drawer_gap_found_on_return_1a` (the two new beats follow the slam beat). Update that one expectation.
3. tests/test_1a_drawer_close_gap.py `test_reyes_rams_the_drawer_event_is_declared`: the effects are now the set {{(drawer_gap_pointed_out, True), (officer_rammed_drawer, True)}}; update that assertion (compare as a set, keep the GAP_FACT constant usage) and nothing else.
4. Create {NEW_TEST}. Reuse the style and helpers of tests/test_1a_drawer_close_gap.py (`_Response`, `_run_scene_1a`-like engine setup with a stubbed `storygame.runtime.cloudflare.urlopen`, `story_text(...)` for authored text such as `beat:officer_rams_drawer_1a.say[0].text`; check how `story_text` resolves addresses and use it, or read the text from PACKAGE.pacing.events realizations, whichever works). Write your own loop (do not call the existing helper that runs all turns in a list comprehension) so you can move the protagonist between turns: before a chosen turn, `world_for(PACKAGE, state.facts).place(PACKAGE.world.protagonist_id, "back_hall")` puts Kristin outside the kitchen and `.place(..., "kitchen")` puts her back (assert each returned `.ok`). Commands: the same COMMANDS sequence the existing file uses, then "Wait and observe." repeated; pacing events are time-driven, the commands themselves do not matter. Required tests:
 a. Kristin in the back_hall for turn 8: the turn-8 proposal's last segment text equals the beat's `elsewhere` text, the slam's in-kitchen text is NOT delivered, `drawer_gap_pointed_out` and `officer_rammed_drawer` are asserted true, `drawer_ram_witnessed` is not.
 b. As (a), then Kristin back in the kitchen for turn 10: exactly one segment equals say[0] text of `drawer_gap_found_on_return_1a` if the `patrol_in_house` fact is true at that moment, else say[1] text (compute which from the state's facts, do not hardcode); and on the next turn it is not delivered again.
 c. Kristin away for turns 8 through 11, back in the kitchen for turn 12 (the patrol has left by then, `patrol_in_house` false): the plain say[1] text is delivered once.
 d. Kristin in the kitchen the whole time: the in-kitchen slam text is delivered on turn 8, `drawer_ram_witnessed` is true, and neither return text is ever delivered through turn 12.
 e. The gap already found by the player (assert fact `drawer_gap_pointed_out` true before turn 8, as the existing control test does with `gap_found=True`) and Kristin in the kitchen: neither return text and not the slam text is ever delivered through turn 12.
Each test asserts on delivered text and on facts, never on the narrator stub text. Keep each test under 10 seconds.
"""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/ram-return.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in
    tests/*) ;;
    *) echo "file not allowed: $f"; exit 1;;
  esac
done
[ -f {NEW_TEST} ] || {{ echo "missing {NEW_TEST}"; exit 1; }}
grep -q "test_1a_drawer_ram_return.py" tests/shard_durations.json || {{ echo "new test file not in tests/shard_durations.json"; exit 1; }}
n=$(grep -c "^def test_" {NEW_TEST} || true)
[ "$n" -ge 5 ] || {{ echo "need at least 5 test functions in {NEW_TEST}, found $n"; exit 1; }}
for f in $changed; do
  case "$f" in tests/*.py)
    before=$(git show HEAD:"$f" 2>/dev/null | grep -c "^ *def test_" || true)
    after=$(grep -c "^ *def test_" "$f" || true)
    [ "$after" -ge "$before" ] || {{ echo "$f lost tests: $before -> $after"; exit 1; }}
    skips=$(git diff --cached HEAD -U0 -- "$f" | grep -E '^\\+' | grep -E 'pytest\\.(mark\\.)?(skip|xfail)' || true)
    [ -z "$skips" ] || {{ echo "$f adds skip/xfail: $skips"; exit 1; }}
  ;; esac
done
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$' || true)
.venv/bin/python -m ruff format --check $pyfiles
.venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 {NEW_TEST} --durations=5 -rs > {WORK}/out/green.txt 2>&1 || {{ tail -60 {WORK}/out/green.txt; exit 1; }}
if grep -qE "skipped|xfailed" {WORK}/out/green.txt; then echo "a new test was skipped or xfailed"; tail -30 {WORK}/out/green.txt; exit 1; fi
slow=$(grep -E "^[0-9.]+s (call|setup|teardown)" {WORK}/out/green.txt | awk '{{ sub("s","",$1); if ($1+0 > 10) print }}' || true)
[ -z "$slow" ] || {{ echo "a new test took over 10 s:"; echo "$slow"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 tests/test_1a_drawer_close_gap.py tests/test_1a_officer_press.py tests/test_markdown_story_package.py tests/story_source/test_cmd_new.py tests/test_regen_shard_durations.py -rs > {WORK}/out/neighbours.txt 2>&1 || {{ tail -60 {WORK}/out/neighbours.txt; exit 1; }}
if grep -qE " skipped| xfailed" {WORK}/out/neighbours.txt; then echo "a neighbouring test was skipped or xfailed"; tail -30 {WORK}/out/neighbours.txt; exit 1; fi
echo "ok in $(( $(date +%s) - start )) s"
"""

manifest = {
    "run_name": "ram-return-tests",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": BASE,
    "tasks": [
        {
            "key": "ram-return",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 900,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/ram-return.patch"],
            "verified": "Three stale tests fixed; five new tests pass; only tests/ changed; ruff clean; neighbours pass.",
        }
    ],
}
Path(__file__).with_name("ram-return-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
