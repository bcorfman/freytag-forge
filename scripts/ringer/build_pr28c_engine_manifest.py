"""Ringer manifest: PR28c engine fix (the engine route walk)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr28c-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK engine-route-walk. Background: a plain go-command such as 'Go into the back yard.' (kitchen to side yard, reached through the back hall and the outside) is flaky when only the model moves the player. The world now has `World.route(origin, target, reached_through)` and `World.walk_stop(origin, hops, closed=, blockers=)` in packages/worldkeeper (read their tests), the helpers `reached_through_map`, `passage_blockers` and `closed_place_ids` in storygame/runtime/world_model.py, and the story data already marks side_yard reached_through back_hall and the officer and guards as blockers. Implement the engine walk. (1) `RuntimeEngine.text_beat_due(self) -> bool` in storygame/runtime/engine.py: true when some pacing event of the current scene is not fired, `turns_since_entry >= event.at_turn`, all its `when` predicates match, and `self._beat_has_text_now(event)` is true; reuse the same conditions `_activate_pacing` uses (extract a tiny shared helper if that is cleaner). Called on the setup engine after `_activate_pacing(... hold_text_beats=True)` it tells whether a beat is being held for this turn. (2) A typed scene field `route_walk` (StrictBool, default True) on the scene metadata, plumbed exactly like another optional scene boolean (find one with grep in storygame/story_package/models.py, storygame/story_source/l1_scene.py and c_scene.py; emit it from any converter only when false). No story data changes in this task: scenes keep the default. (3) In storygame/runtime/draft_turn.py add `_prepare_route_walk(setup_state, command, setup_engine)` called in `_prepare_piece` right after `_prepare_seated_use`, before the projection is built. It returns the command the model will see and an optional sentence to append to the published text. It does nothing (returns the command unchanged and no sentence) unless ALL hold: the current scene's `route_walk` is true; the command is a plain go-command; its whole noun phrase binds to exactly one reachable, non-current area. For the go-command test reuse the rule from the reverted helper `go_command_target`: see `git show 3cceb939:storygame/runtime/draft_repair.py` and copy only that helper (casefolded command, trailing punctuation and a leading 'please' removed, starting with one of 'go to ', 'go into ', 'go in ', 'go out to ', 'go through to ', 'walk to ', 'walk into ', 'head to ', 'head into ', 'head for ', 'step into ', 'enter '; the rest minus leading articles binds with `_bind_place_name` to one area that is in `reachable_places(state)[0]` and is not the protagonist's current place); put it in storygame/runtime/draft_repair.py. Then: hops = world.route(origin, target, reached_through_map(package)); stop = world.walk_stop(origin, hops, closed=closed_place_ids(package, facts), blockers=passage_blockers(package)); if the stop reached the end of the hops, len(hops) > 1 and `setup_engine.text_beat_due()` is true, the walk ends after the first hop with reason 'event'. Move the protagonist to the last place reached (when it is not the origin) through the SAME code path a `place` change for the protagonist uses (find it in storygame/runtime/draft_changes.py), so followers, vehicles and facts behave identically; never move her anywhere else. Command the model sees: when she moved, 'Go to {place phrase}.' where the phrase is the place name with its article exactly as `people_elsewhere_line` in storygame/runtime/draft_fallback.py writes places (so 'Go to the back hall.'); when a person or a closed place stopped her at the origin, 'Stay in {place phrase}.'; otherwise the command unchanged. Sentence appended after the model's prose, using the same way the automatic boarding sentence is appended: person stop at the origin: '{Person} is in the way, so {Protagonist} stays in {origin phrase}.'; person stop later: '{Protagonist} gets as far as {last phrase}, where {Person} is in the way.'; closed stop: '{Protagonist} gets as far as {last phrase}. {closed_text of the shut place}' (use 'That way is closed.' when it has none); an event stop adds no sentence (the beat's own text prints). {Person} is the name the game uses for that person now (unnamed people read 'the officer'; capitalise the first letter at the start of a sentence). Story-agnostic: no story or place ids in code. Keep the diff focused.\n\nFiles you may change: storygame/runtime/engine.py, storygame/runtime/draft_turn.py, storygame/runtime/draft_repair.py, storygame/runtime/draft_fallback.py, storygame/story_package/models.py, storygame/story_source/l1_scene.py, storygame/story_source/c_scene.py, storygame/story_source/convert_scene.py. The red test tests/test_route_walk.py is written: do NOT edit it; all its tests must pass. Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_route_walk.py tests/test_draft_short_move_repair.py tests/test_draft_place_move_repair.py tests/test_draft_missing_move.py tests/test_draft_travel.py tests/test_draft_travel_repair.py tests/test_draft_route_return.py tests/test_draft_group_move.py tests/test_draft_vehicle_seat.py tests/test_boarding_already_seated.py tests/test_closed_place_travel.py tests/test_reply_move_then_act.py tests/test_1a_movement.py tests/test_1a_complete_fixes.py tests/test_1a_staged_room.py tests/test_1a_five_run_fixes.py tests/test_people_in_other_places.py tests/test_draft_finale_places.py tests/test_draft_clarify_scenarios.py tests/test_reference_clarification.py tests/test_3c_finale_journey.py tests/test_3b_no_dead_end.py tests/test_3a_no_dead_end.py tests/test_draft_repair.py tests/test_draft_additions.py tests/test_markdown_story_package.py tests/test_story_golden.py tests/test_pacing_handoff.py"
A1 = "storygame/runtime/engine.py storygame/runtime/draft_turn.py storygame/runtime/draft_repair.py storygame/runtime/draft_fallback.py storygame/story_package/models.py storygame/story_source/l1_scene.py storygame/story_source/c_scene.py storygame/story_source/convert_scene.py"
NEW = "tests/test_route_walk.py"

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
    "run_name": "pr28c-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-engine-walk", S1, A1, NEW, R1, 1500),
    ],
}
Path(__file__).with_name("pr28c-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
