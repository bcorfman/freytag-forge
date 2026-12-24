"""Ringer manifest: PR11 engine change A (waits_for_quiet_turn beats)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr11-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + 'TASK quiet-turn-beats. Add a typed pacing-beat flag `waits_for_quiet_turn` that holds a where beat, unfired, on any turn whose committed proposal delivered a find. The beat then fires on the next eligible quiet turn. Work only in your current directory.\n\nFiles you may change:\n- storygame/story_package/models.py (PacingEvent field after `trailing`)\n- storygame/story_package/loader.py (refuse the flag without `where`, message contains "needs a where place")\n- storygame/story_source/l1_scene.py (`_check_beats` rule)\n- storygame/story_source/c_scene.py\n- storygame/story_source/convert_scene.py\n- storygame/runtime/engine.py:\n  - `_activate_pacing` keyword `quiet_turn: bool = True`;\n  - inside the `event.where is not None` block, after the realize/defer guard: `if event.waits_for_quiet_turn and not quiet_turn: continue`;\n  - `_complete_accepted_turn` and `resolve_break` pass `quiet_turn=not <proposal>.selected_knowledge_ids`.\n- docs/story-authoring/pacing-and-incidents.md: one bullet after `trailing`. Plain words: "`waits_for_quiet_turn: true` (where beats only) holds the beat on a turn that delivered a find; it fires on the next turn that did not, if its conditions still hold."\n- tests/test_quiet_turn_beats.py is ALREADY WRITTEN; do not edit it\n- (do NOT touch tests/shard_durations.json; the orchestrator updates it)\n\nDo not change:\n- any story file under data/;\n- any entry snapshot;\n- `_beat_has_text_now`, `_earlier_text_beat_due` or the event sort key;\n- the pre-pass in draft_turn.py.\n\nEach test must fail on an assert or on the fixture\'s explicit `pytest.fail` naming waits_for_quiet_turn, never on an import or collection error.\n\n\nThe red test file tests/test_quiet_turn_beats.py is already written: do NOT edit it and do NOT add other test files; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n'
R1 = "tests/test_quiet_turn_beats.py tests/test_3a_idle_lines.py tests/test_narrowed_idle_lines.py tests/test_beat_where_format.py tests/test_trailing_pacing_events.py tests/test_complication_text_safety.py tests/test_patrol_and_window_lines.py tests/test_beats_see_this_turns_changes.py tests/test_1a_pacing_timeline.py tests/test_draft_reply.py tests/story_source/test_convert_scene.py tests/test_entry_snapshots.py tests/test_markdown_story_package.py tests/test_package_validation_refusals.py"
ALLOWED = "storygame/story_package/models.py|storygame/story_package/loader.py|storygame/story_source/l1_scene.py|storygame/story_source/c_scene.py|storygame/story_source/convert_scene.py|storygame/runtime/engine.py|docs/story-authoring/pacing-and-incidents.md"


def check(key: str, allowed_src: str, new: str, reg: str, budget: int) -> str:
    return f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/{key}.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in
    {allowed_src}) ;;
    tests/{new.split('/')[-1]}) echo "red test file must not be edited: $f"; exit 1;;
    tests/*.py) ;;
    *) echo "file not allowed: $f"; exit 1;;
  esac
done
git diff --cached HEAD --stat -- {new} | grep . && {{ echo "red tests were edited"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$')
.venv/bin/python -m ruff format --check $pyfiles
.venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le {budget} ] || {{ echo "check took $elapsed s, budget {budget} s"; exit 1; }}
echo "ok in $elapsed s"
"""


def task(key: str, spec: str, allowed_src: str, new: str, reg: str, budget: int) -> dict:
    return {
        "key": key,
        "task_type": "code-fix",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": 2400,
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr11-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-quiet-turn-beats", S1, ALLOWED, "tests/test_quiet_turn_beats.py", R1, 600),
    ],
}
Path(__file__).with_name("pr11-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
