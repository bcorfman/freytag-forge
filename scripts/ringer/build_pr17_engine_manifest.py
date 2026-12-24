"""Ringer manifest: PR17 engine fixes (repeat grant, exit-turn refusal, people lines)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr17-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK repeatable-claim-regrant. A repeatable find must be grantable again after its storylet already fired. Today a second claim of scene 1A's repeatable hold (knowledge k_sl_1a_k_r1, storylet SL-1A-K, realization SL-1A-K-R1) is refused with code inactive_storylet_event, because a fired storylet is only accepted again for follow-up realizations. Make a realization whose claim is `repeatable` (and still eligible: the storylet must stay active) accepted again the same way follow-ups are.\n\nFiles you may change: storygame/runtime/validation.py (`_validate_events`), storygame/runtime/state.py (the matching check where a proposal's events are applied, around line 250), storygame/runtime/engine.py (`_activate_pacing`, where fired storylets are dropped from active_event_ids and follow-ups are kept), storygame/story_package/models.py (you may add a computed frozenset of repeatable realization ids next to `follow_up_realization_ids`), storygame/runtime/reveal_eligibility.py and storygame/runtime/knowledge.py only if the same fired-storylet exposure rule must change there. Keep the change small and consistent across these places.\n\nRules: a NON-repeatable realization of a fired storylet must still be refused exactly as today. Do not change any story file, snapshot or test. The red test file tests/test_repeatable_claim_regrant.py is written: do NOT edit it; both its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
S2 = COMMON + "TASK exit-turn-drops-missing-name-line. On the turn that leaves a scene (a scene transition fires on this turn: 'earned' or 'timer'), the engine must NOT print its missing-name refusal line in front of the transition text. Repro: in scene 1A the model replies with an addition named 'park' (code player_named_creation), the engine replaces the prose with a fallback line such as 'Claire finds no park here. Claire can see Claire's laptop.' and then the scene-exit text follows, so the player reads the refusal glued to the bridge into the next scene. Make the published text of a turn that applies a scene transition omit that missing-name fallback, keeping everything else (the bridge and entry text).\n\nFiles you may change: storygame/runtime/draft_turn.py, storygame/runtime/draft_judge.py, storygame/runtime/draft_records.py, storygame/runtime/draft_repair.py (wherever the fallback text is chosen or the transition text is appended). A turn that does NOT leave the scene must still print the missing-name line, exactly as today.\n\nDo not change any story file, snapshot or other test. The red test file tests/test_exit_turn_drops_missing_name_line.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
S3 = COMMON + "TASK people-elsewhere-lines. Two defects in the engine's refusal wording about people in other places.\n(a) fallback_line(state, [], missing_name='Frank') in storygame/runtime/draft_fallback.py says 'Claire finds no Frank here.' / 'looks for the Frank and comes up empty.' although Frank (the neighbor, entity id 'neighbor', aliases 'Frank', 'the neighbor', 'Frank Tillman', 'Mr. Tillman') stands in a reachable place (outside the house) while the player is in the back hall. `elsewhere_entity` in storygame/runtime/draft_names.py returns None for him, probably because the name lookup does not reach people through scoped aliases or the place filter. Make a missing name that is a PERSON in another reachable place be answered with `people_elsewhere_line` (which says where they are and that Claire would have to go over). A name that matches nobody (e.g. 'unicorn') must keep today's missing-name lines.\n(b) `people_elsewhere_line` prints 'The officer is Josephine's kitchen, at Josephine's workstation.' because the area name has no preposition. Add 'in ' before the area name when it does not already start with a preposition (outside, at, in, on, by, near, inside, behind, beside, under, over). 'Frank is outside the house' must stay unchanged.\n\nFiles you may change: storygame/runtime/draft_fallback.py and storygame/runtime/draft_names.py only. Do not change any story file, snapshot or other test. The red test file tests/test_people_elsewhere_lines.py is written: do NOT edit it; all its tests must pass at the end. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_repeatable_claim_regrant.py tests/test_storylet_followups.py tests/test_1a_departure_hold.py tests/test_1a_five_run_fixes.py tests/test_knowledge_projection.py tests/test_storylet_expiry.py tests/test_required_storylet_closure.py tests/test_runtime_state_copy.py tests/test_package_validation_refusals.py tests/test_deadline_fallback_license.py"
R2 = "tests/test_exit_turn_drops_missing_name_line.py tests/test_draft_turn.py tests/test_draft_fallback.py tests/test_draft_refusal_lines.py tests/test_granted_find_drops_the_fallback.py tests/test_draft_player_named.py tests/test_draft_repair.py tests/test_draft_additions.py tests/test_draft_missing_move.py tests/test_1a_five_run_fixes.py"
R3 = "tests/test_people_elsewhere_lines.py tests/test_draft_fallback.py tests/test_draft_names.py tests/test_draft_names_short.py tests/test_draft_refusal_lines.py tests/test_absent_person_is_stated.py tests/test_fallback_says_where_a_thing_is.py tests/test_refusal_lines.py tests/test_refusal_modes.py tests/test_3c_executive_guards_are_a_group.py"
A1 = "storygame/runtime/validation.py|storygame/runtime/state.py|storygame/runtime/engine.py|storygame/story_package/models.py|storygame/runtime/reveal_eligibility.py|storygame/runtime/knowledge.py"
A2 = "storygame/runtime/draft_turn.py|storygame/runtime/draft_judge.py|storygame/runtime/draft_records.py|storygame/runtime/draft_repair.py"
A3 = "storygame/runtime/draft_fallback.py|storygame/runtime/draft_names.py"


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
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr17-engine",
    "workdir": WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-repeatable-regrant", S1, A1, "tests/test_repeatable_claim_regrant.py", R1, 900),
        task("b-exit-turn-refusal", S2, A2, "tests/test_exit_turn_drops_missing_name_line.py", R2, 900),
        task("c-people-elsewhere", S3, A3, "tests/test_people_elsewhere_lines.py", R3, 900),
    ],
}
Path(__file__).with_name("pr17-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
