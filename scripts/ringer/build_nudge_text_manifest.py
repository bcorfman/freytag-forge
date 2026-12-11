"""Ringer manifest: nudge_text, a one-time pointer line instead of the forced handoff in the new turn (owner, 2026-12-07)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/nudge-text"
TESTS = (
    "tests/test_draft_*.py tests/test_story_opens.py tests/test_entry_snapshot*.py tests/test_package_view_scope.py "
    "tests/test_loader_*.py tests/test_pacing_handoff.py tests/test_handoff_typed_tiebreak.py "
    "tests/test_incident_handoff_guard.py packages/worldkeeper/tests"
)
ALLOWED = (
    "storygame/story_package/models.py|storygame/story_package/loader.py|storygame/story_source/*|"
    "storygame/runtime/draft_judge.py|storygame/runtime/draft_nudge.py|storygame/runtime/narration_safety.py|"
    "storygame/runtime/engine.py|tests/*"
)

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the earlier uncommitted work: `git apply {WORK}/base.patch`. Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <test ids>`. Leave changes uncommitted; the check exports the whole diff as a patch. Keep Python ruff-formatted. You may edit only: storygame/story_package/models.py, storygame/story_package/loader.py, files under storygame/story_source/, storygame/runtime/draft_judge.py, storygame/runtime/narration_safety.py, storygame/runtime/engine.py (only to include the new field in a check that already lists a delivery's texts; do not change any handoff behaviour there), a NEW module storygame/runtime/draft_nudge.py, and files under tests/ (including tests/fixtures and tests/shard_durations.json). Do not edit .plans/, scripts/, docs/ or data/. Do not run or edit Step 4 tests (tests/test_step4_*.py).

PROBLEM. When a scene's timer is due, the new turn (the "draft" turn) calls Engine._prepare_handoff from storygame/runtime/draft_judge.py `_commit` (`if starting.staged_handoff_fact_ids: proposal, canonical_event_id = engine._prepare_handoff(proposal)`). If the model's reply lacks the delivery's must_convey words, _prepare_handoff throws the reply away, writes the delivery's fallback_text, commits the delivery's facts and moves the scene on. After a failed try that gives the player an unearned fact. The owner has decided (2026-12-07): in the new turn, instead of the forced jump, KEEP the model's reply, append ONE authored pointer line that tells the player what to try, do NOT commit the delivery's facts and do NOT move the scene. The player then earns the fact the normal way.

DESIGN (owner-approved).
1. New optional delivery field `nudge_text: str | None = None` on the delivery model (storygame/story_package/models.py, next to `escalation_text`), blank string refused with the same kind of validator. Handle it everywhere `escalation_text` is handled so authoring and loading work: run `grep -rn escalation_text storygame` and mirror each site that is about loading, schema, story-source validation or conversion (story_source/l1_root.py, l1_scene.py, convert_facts.py, loader). Where a check lists a delivery's texts for leak or safety scanning (engine.py around the line that lists cue_text, escalation_text, fallback_text; narration_safety.py), include nudge_text too, without changing what those checks do. Do NOT make the old engine use nudge_text anywhere else: the old game path (Engine's own turn, engine.py around `if self.state.staged_handoff_fact_ids and not provider_proposal.selected_knowledge_ids`) must behave exactly as today.
2. New module storygame/runtime/draft_nudge.py holds the decision. In draft_judge._commit, when starting.staged_handoff_fact_ids is non-empty: take the staged deliveries that are still eligible using the SAME eligibility filter Engine._prepare_handoff uses (`staged_cue_is_eligible(..., check_stage=False)` etc.; factor the filter into a small shared helper that both call, with no change to what _prepare_handoff does). If at least one eligible staged delivery exists and EVERY eligible staged delivery has a nudge_text, take the NUDGE path and do not call _prepare_handoff at all. Otherwise (no nudge_text on some eligible delivery, or none eligible) behave exactly as today and call _prepare_handoff.
3. The nudge path: keep the model's segments; if this delivery has not been nudged yet, append one NarrationSegment(kind="narration", text=<nudge_text>) after them, and record it with a story fact so it persists, is saved and restored with the state, and is rolled back with a rejected turn: predicate `handoff_nudged`, subject = the delivery's fact_id, value "true", added as a FactOperation in the proposal's operations the way other draft code adds facts (look at how _prepare_handoff builds FactOperation). If it has already been nudged, append nothing. Never append the same delivery's line twice. No transition, no delivery operations, no bridge events, no canonical_event_id (None), transition_cause stays "none". The staged handoff ids stay staged as they are today.
4. The line is authored text appended verbatim; no model call, no change to any model request or instruction line.

TESTS (each under 10 s). Write the tests FIRST and run them to see them fail for the right reason (an assertion, not an import typo) before you implement; say in your final message what each first failure was. New file tests/test_draft_nudge.py, every test name containing `nudge_text`, at least 8, using the lighthouse fixture (tests/fixtures/stories/lighthouse-keeper-discovery) whose scene 1A has handoff_after_turns 2 and whose delivery is brass_key_found; add `nudge_text: Tom's bench looks like it deserves a closer search.` to that delivery in the fixture's handoffs.yaml (keep the fixture otherwise unchanged; if existing tests that run the lighthouse fixture's forced handoff in the NEW turn then fail, fix them by giving them a fixture copy without nudge_text, say which, and do not weaken any assertion). Cover: (a) timer due and the model reply lacks the key words: the player-visible text is the model's reply followed by the nudge line, brass_key_found is NOT asserted, the scene is still 1A, transition_cause is none; (b) the next due turn appends no second nudge and still does not force; (c) a delivery with no nudge_text still forces exactly as today (fallback text, fact committed, scene moves) in the new turn; (d) a reply that already conveys the key words with a nudge_text present is not forced and is not nudged twice (decide from the existing behaviour what happens and pin it; say what you pinned); (e) the handoff_nudged fact is saved and restored (state snapshot round trip) and rolled back when the turn is rejected or warned; (f) the old engine path still forces the handoff for a delivery that has nudge_text (use the existing pacing handoff test setup); (g) the loader and the story-source validator accept nudge_text and refuse a blank one, and a convert round trip keeps it; (h) after the nudge, a player turn that earns the fact (search the bench) commits brass_key_found and moves to 1B by the normal path with no forced text, if the fixture supports it with fake replies, otherwise say why not. Add the new test file to tests/shard_durations.json like existing entries.
Run: {TESTS} — all must pass."""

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
git diff --cached $base > {WORK}/out/nudge-text.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in {ALLOWED}) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
echo "$changed" | grep -qx "storygame/runtime/draft_nudge.py" || {{ echo "draft_nudge.py was not created"; exit 1; }}
echo "$changed" | grep -qx "storygame/story_package/models.py" || {{ echo "models.py was not changed"; exit 1; }}
git diff --cached $base -U0 storygame/story_package/models.py | grep -q 'nudge_text' || {{ echo "nudge_text is missing from the delivery model"; exit 1; }}
git diff --cached $base -U0 storygame/runtime/draft_judge.py | grep -q 'nudge' || {{ echo "draft_judge.py does not use the nudge"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=AM $base | grep '\\.py$' || true)
.venv/bin/ruff format --check $pyfiles
.venv/bin/ruff check $pyfiles
m=$(grep -c "def test_.*nudge_text" tests/test_draft_nudge.py || true)
[ "$m" -ge 8 ] || {{ echo "need at least 8 nudge_text tests, found $m"; exit 1; }}
grep -q "tests/test_draft_nudge.py" tests/shard_durations.json || {{ echo "tests/test_draft_nudge.py is missing from tests/shard_durations.json"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 tests/test_draft_nudge.py --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
if grep -q "skipped" {WORK}/out/new.txt; then echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 {TESTS} > {WORK}/out/all.txt 2>&1 || {{ tail -60 {WORK}/out/all.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "nudge-text",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "nudge-text",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3600,
            "check_timeout_s": 1200,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/nudge-text.patch"],
            "verified": "Deliveries accept an optional non-blank nudge_text; in the new turn a due handoff whose eligible deliveries all have nudge_text keeps the model's reply, appends the line once, records handoff_nudged, commits nothing and does not move the scene; deliveries without it and the old engine path force the handoff as before; the draft, loader, snapshot and worldkeeper tests pass.",
        }
    ],
}
Path(__file__).with_name("nudge-text-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
