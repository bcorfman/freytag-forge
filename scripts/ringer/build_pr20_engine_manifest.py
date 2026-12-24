"""Ringer manifest: PR20 engine fix (authored find turns)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr20-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK authored-find-only. Bug: when the model's draft reply CLAIMS a discovery (the `discovery` handle) whose knowledge item is `draft_exact_handoff` and eligible, the turn publishes the authored find text AND the model's own prose, and the reply's additions/changes are applied. The model uses that prose to invent clues the story does not have (for example 'a small piece of paper stuck behind the drawer') and the invented thing is created as a persistent entity. The owner wants this stopped for chosen finds only: other forced finds (for example the scene-3C evacuation find) must keep letting the model enrich with additions, changes and prose exactly as today (tests/test_forced_find_drops_a_denying_lead.py pins that; do not change it). So add a new optional boolean claim field `authored_only` (default false, serialized only when true, like `draft_exact_handoff`): plumb it through storygame/story_package/models.py (the claim/knowledge model; validate that authored_only requires draft_exact_handoff, same style as the existing validation), storygame/story_source/l1_scene.py (both places `draft_exact_handoff` is listed: the rule table and the allowed-keys set) and storygame/story_source/c_knowledge.py (where `draft_exact_handoff=claim.get(...)` is built; read the key from the same place). Then in storygame/runtime/draft_judge.py: on a turn whose eligible discovery (forced by the engine OR claimed by the model) is an item with `authored_only`, publish ONLY the authored delivery text: do not include the model's prose, do not create the reply's additions, drop commitments, and drop changes that do not move or alter the find's own things (the item's entity_ids/reach_entity_ids and the things its established facts move; see `_find_covers_reply`). Changes the find owns still apply. Every other turn keeps today's behaviour exactly, including finds that are exact handoffs but not authored_only. Finally, in the story source file data/stories/continuity-initiative/source/scenes/1A.yaml set `authored_only: true` next to `draft_exact_handoff: true` on the two variants whose claim_id is k_sl_1a_b_r0 and k_sl_1a_b_r0w (edit only those two places, plain text edit keeping the file's formatting). If the story-source compiler also needs the key listed anywhere else (a schema or a fingerprint test will tell you), add it there. Story-agnostic: no story ids or story words in engine code.\n\nFiles you may change: storygame/story_package/models.py, storygame/story_source/l1_scene.py, storygame/story_source/c_knowledge.py, storygame/runtime/draft_judge.py, storygame/runtime/draft_changes.py, storygame/runtime/draft_turn.py and data/stories/continuity-initiative/source/scenes/1A.yaml (only those two keys). Do not touch data/stories/**/entry or any snapshot or fingerprint file (the owner regenerates them). The red test file tests/test_authored_find_turns.py is written: do NOT edit it; all its tests must pass. Do not edit any other existing test except to add a new `authored_only` case to a test file that already tests the same plumbing if one exists. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_authored_find_turns.py tests/test_draft_discovery.py tests/test_draft_denied_discovery.py tests/test_draft_additions.py tests/test_draft_bad_additions.py tests/test_draft_commitments.py tests/test_draft_review.py tests/test_draft_lines.py tests/test_draft_line_cases.py tests/test_draft_dropped_state.py tests/test_draft_missing_move.py tests/test_granted_find_drops_the_fallback.py tests/test_exact_handoff_heist.py tests/test_handoff_covers_required_things.py tests/test_handoff_typed_tiebreak.py tests/test_incident_handoff_guard.py tests/test_1a_drawer_close_gap.py tests/test_1a_back_door_gap.py tests/test_1a_witnessed_recovery.py tests/test_forced_find_drops_a_denying_lead.py tests/test_hidden_clues_cannot_be_missed.py tests/test_draft_reply_check.py tests/test_draft_commitments.py tests/test_markdown_story_package.py tests/story_source tests/test_1a_five_run_fixes.py tests/test_1a_phone_call.py tests/test_repeatable_claim_regrant.py tests/test_1a_drawer_words.py"
A1 = "storygame/runtime/draft_judge.py storygame/runtime/draft_changes.py storygame/runtime/draft_turn.py storygame/story_package/models.py storygame/story_source/l1_scene.py storygame/story_source/c_knowledge.py data/stories/continuity-initiative/source/scenes/1A.yaml"


def check(key: str, allowed_src: str, new: str, reg: str, budget: int) -> str:
    allowed_src_case = "|".join(allowed_src.split())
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
    {allowed_src_case}) ;;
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
.venv/bin/python -m pytest -q -p no:cacheprovider -n 5 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 5 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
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
        "check_timeout_s": 2000,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr20-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-authored-find-only", S1, A1, "tests/test_authored_find_turns.py", R1, 1700),
    ],
}
Path(__file__).with_name("pr20-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
