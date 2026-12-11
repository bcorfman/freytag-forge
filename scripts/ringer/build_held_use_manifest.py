"""Build the Ringer manifest for the draft path's implicit pick-up of a thing that must be held to be used."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/held-use"
TESTS = (
    "tests/test_draft_*.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py tests/test_seating.py tests/test_taking.py tests/test_story_package_cache.py "
    "$(ls tests/test_story_source*.py tests/test_story_cli*.py 2>/dev/null)"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only under storygame/, tests/ and data/stories/continuity-initiative/ (story source ONLY through the story CLI, below). Do not edit .plans/, scripts/, docs/ or packages/. Do not add or reword any model instruction line (ALWAYS_LINES / CONDITIONAL_LINES in storygame/runtime/draft_request.py) or reply-format text.

PROBLEM. In the new draft path (storygame/runtime/draft_turn.py `_prepare_piece`, request built in storygame/runtime/draft_request.py), "Read the text on Michelle's phone." can be narrated with Kristin reading the phone while it is still on the kitchen floor. A phone can only be read if a person holds it. The OLD narrator path already does implicit actions in storygame/runtime/taking.py and storygame/runtime/seating.py (seating uses the item field `use_seated`; read both to see the shape: the engine applies the missing world step, then hands the narrator the step as a sentence). The draft path has none.

DESIGN (owner-approved in outline; follow it).
1. New optional Item field `use_held: bool = False` in storygame/story_package/models.py, mirroring `use_seated`: it means "this thing has to be in the protagonist's hands to be used or read". Accept it wherever `use_seated` is accepted by the story source (storygame/story_source/l1_root.py boolean key list, and anything else that lists item keys, found by grepping `use_seated`). Do not change world-model logic in packages/.
2. Author it on Michelle's phone only: `python -m storygame.story_cli --story continuity-initiative set <the entity path for friend_phone.use_held> true` (find the exact syntax with `python -m storygame.story_cli set --help` and by looking at how `use_seated: true` appears on `player_laptop` in data/stories/continuity-initiative/source/catalog.yaml). Then `python -m storygame.story_cli --story continuity-initiative fmt --check` must pass, and regenerate the entry snapshots with `python -m storygame.runtime.entry_snapshots write`.
3. In the draft path, when the typed command names a `use_held` thing that is visible, can change hands (`world.takeable_items`, as taking.py does) and is NOT already held by the protagonist: before the request is built, move it to the protagonist, so the request shows `Held by: Kristin` and no `placed` text for it, and put the step into the command text the model sees exactly as the old path does: the step sentence first (the item's `take_text` if authored, otherwise "<Protagonist> picked up <article> <name>." as taking.py builds it), then the player's command. The move must really happen in the game state, not only in the request: when the reply is committed, the final state must have the phone held by the protagonist even if the model's reply has no place change. Work out from `_prepare_piece`, the judge/commit code (draft_judge.py `_commit`) and draft_changes.py where the step has to be applied so the committed state is right (setup runs on a deep copy; the real state is changed at commit). If the line is a refused or failed attempt (piece_failure, clarification), the state must be unchanged, as for any other piece. Matching of the thing's name uses `_command_names_thing` from storygame/runtime/seating.py; reuse it. No model question: this step is deterministic. Keep it free of story names: no "phone" in engine code.
4. It must not trigger for: things not named in the command; things already held; things that are fixed or cannot change hands; things not marked `use_held`; other stories (the lighthouse-keeper-discovery fixture has no `use_held` thing, so nothing changes there).

TESTS. New file tests/test_draft_held_use.py, every test name containing `held_use`, each under 10 seconds alone: (1) in the first 1A scene of the real Continuity Initiative story, `Read the text on Michelle's phone.` with a fake model whose reply does NOT move the phone: the request the model received shows the phone held by Kristin, the command text starts with the step sentence, and after the line commits the phone is held by Kristin; (2) the same command when Kristin already holds the phone: no step, no extra sentence; (3) a command that does not name the phone: nothing moves; (4) a failed line (use a fake reply that cannot commit, as other tests do) leaves the phone where it was; (5) a thing that is not marked `use_held` named in a command is not picked up; (6) the story package loads with `use_held` on the phone and the snapshot test passes. If a pinned test (for example the schema hash in tests/test_package_view_scope.py) fails ONLY because the new field exists, update that pinned value and say so in your final message; do not weaken any other assertion.

DO NOT run or edit Step 4 tests (tests/test_step4_*.py) or the files under .plans/: their frozen payloads are re-frozen by the orchestrator afterwards. Run the test files listed below and report the result; all must pass.
{TESTS}"""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s {REPO}/.venv .venv
git apply --check {WORK}/base.patch 2>/dev/null && {{ echo "base.patch was not applied by the worker"; exit 1; }}
git add -A
git diff --cached > {WORK}/out/held-use.patch
changed=$(git diff --cached --name-only)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in storygame/*|tests/*|data/stories/continuity-initiative/*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
if git diff --cached -U0 storygame/runtime/draft_request.py | grep -E '^\\+.*(ALWAYS_LINES|CONDITIONAL_LINES)'; then echo "instruction lines must not change"; exit 1; fi
if git diff --cached -U0 storygame/runtime storygame/story_package | grep -E '^\\+' | grep -v '^+++' | grep -i -E "phone"; then echo "engine code must not name the phone"; exit 1; fi
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
.venv/bin/ruff format --check storygame tests/test_draft_held_use.py
.venv/bin/ruff check storygame tests/test_draft_held_use.py
.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check
.venv/bin/python -m storygame.runtime.entry_snapshots check > {WORK}/out/snap.txt 2>&1 || {{ cat {WORK}/out/snap.txt; echo "entry snapshots are stale; run entry_snapshots write"; exit 1; }}
grep -q "use_held: true" data/stories/continuity-initiative/source/catalog.yaml || {{ echo "friend_phone is not marked use_held"; exit 1; }}
n=$(grep -c "def test_.*held_use" tests/test_draft_held_use.py || true)
[ "$n" -ge 6 ] || {{ echo "need at least 6 held_use tests, found $n"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_held_use.py --durations=3 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
grep -q "skipped" {WORK}/out/new.txt && {{ echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "held-use",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "held-use",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3600,
            "check_timeout_s": 1200,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/held-use.patch"],
            "verified": "use_held field mirrors use_seated; the phone is marked through the story CLI and snapshots are fresh; the draft path moves a named, unheld use_held thing into the protagonist's hands before the request, with the step sentence, and the committed state holds it; failed lines change nothing; engine code names no phone; 6 new tests and the draft, snapshot, loader, seating and taking tests pass.",
        }
    ],
}
Path(__file__).with_name("held-use-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
