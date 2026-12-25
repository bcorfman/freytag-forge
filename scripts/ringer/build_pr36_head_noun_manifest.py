"""Ringer manifest: PR35 engine fix (Walt from the side yard and the seat wording)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr36-names"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/ or .plans/. Do not edit the red test files named below; they define the behaviour."""


S1 = COMMON + """TASK head-noun-names. World.extended_name_match(name, candidate_ids) now exists in packages/worldkeeper/src/worldkeeper/model.py (read it; do not change packages/). Use it so that a shortened or re-worded name of a thing or person that is present or nearby is not answered with the denial 'Kristin finds no X here.' Make three changes, story-agnostic (no story, scene, entity or claim ids in code): (1) In storygame/runtime/draft_names.py add `extended_entity(state, name)` returning one entity id or None: build the candidate ids as the entities visible in `world.scene_view(protagonist_id)` plus the entities whose area is in `reachable_places(state)[0]` (same reachable logic as elsewhere_entity in that file), excluding the protagonist and any entity that is hidden or has a hidden ancestor (copy the hidden test used by elsewhere_entity), then return `world.extended_name_match(name, candidates)`. (2) In storygame/runtime/draft_fallback.py `fallback_line`, missing-name branch: keep `elsewhere_line` first, unchanged. Then call extended_entity; if it returns an id and the entity is not in the protagonist's own area, return the same where-is text elsewhere_line gives (reuse elsewhere_line's pieces: people_elsewhere_line for a character, the 'is where' text for a thing; refactor a small helper rather than copying); if it is in the protagonist's own area return f"{Subject} is right here, {place_text}." or f"{Subject} is right here." when there is no place text, where Subject is the shortest name or alias that starts with 'the ' (as people_elsewhere_line's subject_name does) else bearing_name, with the first letter capitalised. Only after that keep the existing person-not-appeared line and the three denial lines unchanged. (3) In storygame/runtime/draft_judge.py `_dropped_addition_fallback`: when the refused addition's name resolves through extended_entity AND the kinds agree, return None so the model's own prose and its other changes stand instead of the denial. Kinds agree when the reply's addition for that name has kind 'character' and the entity is a character or group, or the addition kind is not 'character' and the entity is neither a character nor a group; find the addition in `parsed` (the parsed reply) by name, case-insensitively; if it cannot be found treat the kind as 'thing'. Red tests: tests/test_head_noun_names.py (five tests, three fail now, two twins already pass and must stay passing). Do NOT edit tests. Also these must keep passing: tests/test_missing_name_line_grammar.py tests/test_1a_staged_room.py tests/test_fallback_says_where_a_thing_is.py tests/test_people_elsewhere_lines.py tests/test_exit_turn_drops_missing_name_line.py tests/test_granted_find_drops_the_fallback.py tests/test_draft_player_named.py tests/test_draft_makes.py tests/test_3a_treatment_wing_door_is_a_thing.py tests/test_3c_executive_guards_are_a_group.py tests/test_1a_five_run_fixes.py. Files you may change: storygame/runtime/draft_names.py, storygame/runtime/draft_fallback.py, storygame/runtime/draft_judge.py only. Do not touch data/ or snapshots. Do not run the whole suite."""
R1 = "tests/test_head_noun_names.py tests/test_missing_name_line_grammar.py tests/test_1a_staged_room.py tests/test_fallback_says_where_a_thing_is.py tests/test_people_elsewhere_lines.py tests/test_exit_turn_drops_missing_name_line.py tests/test_granted_find_drops_the_fallback.py tests/test_draft_player_named.py tests/test_draft_makes.py tests/test_3a_treatment_wing_door_is_a_thing.py tests/test_3c_executive_guards_are_a_group.py tests/test_1a_five_run_fixes.py tests/test_draft_turn.py"
A1 = "storygame/runtime/draft_names.py storygame/runtime/draft_fallback.py storygame/runtime/draft_judge.py"
NEW = "tests/test_head_noun_names.py"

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
    {'|'.join(new.split())}) echo "red test file must not be edited: $f"; exit 1;;
    packages/worldkeeper/tests/*.py) ;;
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
        "timeout_s": 3000,
        "check_timeout_s": 1800,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr36-head-noun-names",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("b-head-noun", S1, A1, NEW, R1, 600),
    ],
}
Path(__file__).with_name("pr36-head-noun-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
