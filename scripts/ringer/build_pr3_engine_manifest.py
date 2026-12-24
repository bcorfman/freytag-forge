"""Ringer manifest: PR3 engine fixes E5 (timed line waits for the text slot) and E2 (granted find drops the fallback)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr3-engine-e5"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 6 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

E5_FILES = "tests/test_timed_lines_never_lose_their_text.py"
E5_REG = (
    "tests/test_pacing_replay.py tests/test_trailing_pacing_events.py tests/test_3a_no_dead_end.py "
    "tests/test_3b_no_dead_end.py tests/test_beats_see_this_turns_changes.py tests/test_pacing_handoff.py "
    "tests/test_draft_pacing.py tests/test_1a_pacing_timeline.py tests/test_scene_relative_pacing.py "
    "tests/test_pacing_links.py tests/test_pacing_links_story.py tests/test_canon_journey.py "
    "tests/test_middle_act_heist.py tests/test_recovery_beats_respect_earned_outcomes.py "
    "tests/test_verbatim_complication.py tests/test_complication_text_safety.py"
)
E2_FILES = "tests/test_granted_find_drops_the_fallback.py"
E2_REG = (
    "tests/test_draft_player_named.py tests/test_draft_reply_check.py tests/test_draft_turn.py "
    "tests/test_fallback_says_where_a_thing_is.py tests/test_draft_makes.py"
)

E5_SPEC = (
    COMMON
    + f"""

You may edit ONLY: storygame/runtime/engine.py, storygame/runtime/draft_turn.py, and existing tests under tests/ that pin the old behaviour (see below).

GOAL. A timed beat (a pacing event with text lines, class PacingEvent with realizations) whose text cannot be shown this turn must WAIT for a later turn instead of firing silently, and waiting beats are shown in schedule order (earliest at_turn first), so no beat starves. Today every turn runs several passes of RuntimeEngine._activate_pacing; the pass before the model reply and the realizing pass after it publish at most one beat's text per turn (state.last_turn_delivery.complication_text is a single slot), and the later NON-realizing passes (realize_complications=False) fire any other due beat with its effects applied and its text dropped.

CHANGE, only in storygame/runtime/engine.py (plus the call in draft_turn.py):
1. RuntimeEngine._activate_pacing: add keyword argument hold_text_beats: bool = False. In the event loop, immediately after the existing `if defer_guarded_events and (...): continue` block and before `realization = None`, add:
    if (
        hold_text_beats
        and self._beat_has_text_now(event)
        and (
            not realize_complications
            or self.state.last_turn_delivery.complication_text is not None
            or self._earlier_text_beat_due(event, turns_since_entry)
        )
    ):
        continue
2. Add two private methods on RuntimeEngine:
    def _beat_has_text_now(self, event) -> bool:
        return event.where is None and any(
            all(self._predicate_matches(p) for p in candidate.when) for candidate in event.realizations
        )
    def _earlier_text_beat_due(self, event, turns_since_entry: int) -> bool:
        \"\"\"True when another unfired beat of this scene with text is due and scheduled before this one.\"\"\"
        events = self.state.package.pacing.events
        order = {{item.id: index for index, item in enumerate(events)}}
        rank = (event.at_turn, order[event.id])
        return any(
            other.id != event.id
            and other.scene_id == self.state.current_scene_id
            and other.id not in self.state.fired_event_ids
            and turns_since_entry >= other.at_turn
            and (other.at_turn, order[other.id]) < rank
            and all(self._predicate_matches(p) for p in other.when)
            and self._beat_has_text_now(other)
            for other in events
        )
   The rank is (at_turn, position in package.pacing.events). Do not use the turn count or a stored set, and do not add any GameState field. Ignore trailing/defer status when ranking: a guarded beat that waits for after the reply still outranks a later beat in the pass before the reply. Adapt names to what the real code uses (read the loop and the surrounding variable names first; `turns_since_entry` is computed at the top of the method).
3. Pass hold_text_beats=True at EVERY _activate_pacing call that runs inside a turn: in engine.py the calls near lines 437, 454, 456 (_complete_accepted_turn), 677, 1441, 1456, 1458 (find them with grep -n "_activate_pacing"), and in storygame/runtime/draft_turn.py the setup_engine pre-pass near line 222.

LEAVE ALONE: the `where` branch (beats tied to a place are not ranked and keep today's rules), the defer_guarded_events rule, the storylet activation loop, the sort key, how the realization is chosen after effects, beats with no matching text (effect-only beats still fire at once), carry_matrix.py, tests/scene_harness.py, and every call of `_activate_pacing()` with no arguments (a bare call must still fire a due beat that has text). Do not change any story file.

RED TESTS (already written, do NOT edit): {E5_FILES}. All of them must pass at the end.

OLD TESTS. Some existing tests pin the old behaviour, for example that two beats fired after one turn. Likely files: tests/test_pacing_replay.py, tests/test_trailing_pacing_events.py, tests/test_3a_no_dead_end.py, tests/test_3b_no_dead_end.py, tests/test_beats_see_this_turns_changes.py, tests/test_recovery_beats_respect_earned_outcomes.py, tests/test_verbatim_complication.py. You may update an old test ONLY when the new behaviour is exactly a line moving to a later turn in schedule order (a turn number that moves from N to N+1, or a beat that now fires a turn later). Never loosen a test to hide a different change, and never delete one. In your final message list each old test you changed and why.

Regression files that must pass: {E5_REG}. Run only these; do not run the whole suite."""
)

E2_SPEC = (
    COMMON
    + f"""

You may edit ONLY: storygame/runtime/draft_judge.py and existing tests under tests/ that pin the old behaviour (see below).

GOAL. When a find (a discovery handle the model asked for, e.g. the phone message in the first scene) is GRANTED and has authored delivery text, the published turn must be the authored text alone, with no "missing name" fallback sentence in front of it and without the model's prose. Today a refused invented thing in the reply makes the engine prepend a line like "Kristin looks for the message and comes up empty. Kristin can see the drawer." even though the find succeeded.

CHANGE. In storygame/runtime/draft_judge.py, function `_commit`, replace the block that prepends `context.dropped_addition_fallback` (around line 804-811) so it reads, adapting names to the real code:
    granted_find = (
        context.reveal_id is not None
        and bool(context.delivery_text)
        and bool((context.discovery or {{}}).get("granted"))
    )
    if context.dropped_addition_fallback is not None:
        segments = proposal.segments
        if segments and segments[0].text == context.reply.prose and not segments[0].grounding_ids:
            segments = segments[1:]
        if granted_find:
            proposal = proposal.model_copy(update={{"segments": segments}})
        else:
            fallback = NarrationSegment(kind="narration", text=context.dropped_addition_fallback)
            proposal = proposal.model_copy(update={{"segments": (fallback, *segments)}})
Keep the record's dropped_addition_refusals unchanged. Read the function first: if `context.discovery` is a different shape in the real code, use whatever field the code uses to mean "the find was granted" (the review path sets granted=True before calling _commit; the game-decided path sets context.discovery["granted"] = True). When the judge REFUSES the find, reveal_id is None and the existing fallback stays.

LEAVE ALONE: _build_context (including the exact-handoff clearing near line 272), _dropped_addition_fallback, _commit_without_discovery_context, the review flow, and storygame/runtime/draft_fallback.py.

RED TESTS (already written, do NOT edit): {E2_FILES}. Both must pass at the end.

OLD TESTS. If an existing test pinned the fallback sentence ahead of a granted find, update it only to the new behaviour and say so in your final message. Regression files that must pass: {E2_REG}. Run only these; do not run the whole suite."""
)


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
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 6 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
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
    "run_name": "pr3-engine-e5",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task(
            "e5-timed-line-waits",
            E5_SPEC,
            "storygame/runtime/engine.py|storygame/runtime/draft_turn.py",
            E5_FILES,
            E5_REG,
            1100,
        ),
    ],
}
Path(__file__).with_name("pr3-engine-e5-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
