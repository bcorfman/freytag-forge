"""Ringer manifest: PR25 engine fixes (exit leaves when ready, possessive whole-command match, group located-line grammar)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr25-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK exit-leaves-when-ready. Add an opt-in, typed scene-exit field `leaves_when_ready` (strict bool, default false). When true, the scene may leave on the turn its exit is ready, skipping the scene's `min_turns` floor; every other rule stays (exit triggers, `required_dependencies`, `has_pending_break`). Wire it end to end: (1) `Transition` in storygame/story_package/models.py gets `leaves_when_ready: StrictBool = False` (the model forbids extra fields, so this is required); (2) storygame/story_source/l1_scene.py `_check_exit` accepts an optional `leaves_when_ready` bool in the exit record (use the same `_rule` helper the other optional fields use, for example `_rule(\"bool\")` if that kind exists, else follow how another optional boolean is declared in that file); (3) storygame/story_source/c_scene.py `build_transition` passes `record.get(\"leaves_when_ready\", False)` to `Transition`; (4) storygame/story_source/convert_scene.py `_exit_record` emits `\"leaves_when_ready\": True` only when the transition has it on (omit the key when false so existing scene documents and snapshots do not change); (5) storygame/runtime/engine.py `_apply_authored_transition`: `completes_now` also becomes true when `transition.leaves_when_ready` is true. No other scene sets the flag, so no other behaviour changes. If the story identity/fingerprint code lists exit fields, include the new field only when set. Story-agnostic: no story ids in code.\n\nFiles you may change: storygame/story_package/models.py, storygame/story_source/l1_scene.py, storygame/story_source/c_scene.py, storygame/story_source/convert_scene.py, storygame/runtime/engine.py. The red test tests/test_exit_leaves_when_ready.py is written: do NOT edit it; all its tests must pass. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
S2 = COMMON + "TASK whole-command-possessive. In storygame/runtime/candidate_matcher.py, `_matches_whole_command` drops only the articles a, an, the from the player's command before matching the authored evidence phrases in group order. Players write 'my data case' for their own things, so 'Keep my case.' never matches the phrase groups ('keep'), ('case'). Required: also drop the word 'my' from the command words AND from the words of every authored phrase before comparing, so 'Keep my case.' and 'Keep the case.' both match [[keep],[case]], an authored phrase such as 'reach my hand' still matches 'Reach my hand ...' (both sides lose 'my'), and 'Keep his case.', 'Keep her data case.' and 'Keep my case safe.' still do not match. Do not change `_matches_all` or any other matching path. Keep the change to a few lines; make the dropped-word set a named module constant if it is used in more than one place.\n\nFiles you may change: storygame/runtime/candidate_matcher.py only. The red test tests/test_whole_command_possessive.py is written: do NOT edit it; all its tests must pass. If an existing test pinned the old behaviour, update only that expectation and say which. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
S3 = COMMON + "TASK located-line-grammar. `people_elsewhere_line` in storygame/runtime/draft_fallback.py builds 'X is in PLACE. Claire would have to go there to do that.' Two faults. (1) A group subject takes the wrong verb: 'The guards is in executive office.' and 'The detention captives is in detention level.' Use 'are' when the clause has more than one name OR any named entity is a group (`world.is_a(entity_id, \"group\")`). (2) A place name with no determiner reads wrongly: 'in executive office', 'in detention level'. Put 'the' before such a name ('in the executive office', 'in the detention level'). Leave a name alone when it already starts with a determiner or possessive, such as 'the', 'a', 'an', 'her', 'his', 'their', or a possessive word ending in 's (for example \"Josephine's kitchen\" stays 'in Josephine's kitchen'), and keep the existing rule that a name starting with a preposition-like word ('outside the house', 'at ...', 'on ...') gets no extra 'in'. Keep the rest of the line unchanged.\n\nFiles you may change: storygame/runtime/draft_fallback.py only. The red test tests/test_people_elsewhere_group_grammar.py is written: do NOT edit it; all its tests must pass. If an existing test pinned the old wording, update only that expectation and say which. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_exit_leaves_when_ready.py tests/test_story_golden.py tests/test_exit_backstop_invariant.py tests/test_incident_handoff_guard.py tests/test_scene_relative_pacing.py tests/test_pacing_handoff.py tests/test_markdown_story_package.py tests/test_1b_gate_escape.py tests/test_exit_audit.py"
R2 = "tests/test_whole_command_possessive.py tests/test_exact_handoff_heist.py tests/test_1b_forced_finds.py tests/test_3c_pumps_are_forced.py tests/test_forced_finds_have_costs.py tests/test_hidden_clues_cannot_be_missed.py tests/test_2b_note_dead_end.py tests/test_run2_review_items.py tests/test_2c_assess_verbs.py"
R3 = "tests/test_people_elsewhere_group_grammar.py tests/test_people_elsewhere_lines.py tests/test_people_elsewhere_endings.py tests/test_people_elsewhere_scoped_names.py tests/test_people_in_other_places.py tests/test_draft_refusal_lines.py tests/test_missing_name_line_grammar.py tests/test_1a_five_run_fixes.py"
A1 = "storygame/story_package/models.py storygame/story_source/l1_scene.py storygame/story_source/c_scene.py storygame/story_source/convert_scene.py storygame/runtime/engine.py"
A2 = "storygame/runtime/candidate_matcher.py"
A3 = "storygame/runtime/draft_fallback.py"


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
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr25-engine",
    "workdir": WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-exit-leaves-when-ready", S1, A1, "tests/test_exit_leaves_when_ready.py", R1, 900),
        task("b-whole-command-possessive", S2, A2, "tests/test_whole_command_possessive.py", R2, 900),
        task("c-located-line-grammar", S3, A3, "tests/test_people_elsewhere_group_grammar.py", R3, 900),
    ],
}
Path(__file__).with_name("pr25-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
