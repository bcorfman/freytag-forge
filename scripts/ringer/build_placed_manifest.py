"""Build the Ringer manifest that puts authored placement text on the draft request's THINGS rows."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/placed-text"
ALLOWED = "storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py"

SPEC = f"""Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself, never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 4 <test ids>`. Leave changes uncommitted; the check exports them as a patch. Keep Python ruff-formatted (`.venv/bin/ruff format <file>`, `.venv/bin/ruff check <file>`). You may edit ONLY these files: {ALLOWED}. Do not edit story files, frozen payload files (.plans/), docs or plans.

GOAL. The new-turn request (storygame/runtime/draft_request.py, function `_scene`) lists each thing in view as a row with `name` and `place` (the name of its container, e.g. "Josephine's kitchen"). The story also authors a placement text for some things (for Josephine's phone: "on the kitchen floor"), and the world model already returns it: `world.place_text(entity_id)` in packages/worldkeeper returns that text while the thing's holder has not moved, otherwise None. The old narrator prompt (storygame/runtime/cloudflare.py, `_placement_rules`) tells the model "<name> is <text>."; the new request drops the text, so the model guesses ("on the counter"). Fix it by sending the data.

CHANGE. In `_scene`, for rows that go into `rows["things"]` only (never people or groups), add the key `"placed"` with the text from `world.place_text(entry.entity_id)` when it is a non-empty string, and OMIT the key otherwise. Skip it when the thing's own name already ends with the text (case-insensitive), as `_placement_rules` does. This is world-model logic that already exists; do NOT add logic to packages/worldkeeper and do NOT add or reword any instruction line, any ALWAYS_LINES/CONDITIONAL_LINES entry, or any reply-format text. Do not change any other row key or their order; put `placed` right after `place`/`held_by`/`under`.

WIRE. The request is turned into the text the model reads by `_row` in storygame/runtime/draft_wire.py, which REJECTS unknown row keys ("unknown key 'placed' in row"). Add `placed` to its allowed keys and render it as a separate sentence right after the Place sentence (and after Held by when there is no Place): ` It is {{placed}}.` so the phone row reads `- Josephine's phone. Place: Josephine's kitchen. It is on the kitchen floor.` A row without `placed` must render byte-for-byte as before. Do not add any other wording to the request.

TESTS (add to tests/test_draft_request.py, using the existing helpers in that file for building a request from the real story package; read how its existing tests do it first). Add exactly these, each passing alone in under 10 seconds: (1) in the first scene of the real Continuity Initiative story, the row for Josephine's phone has `placed == "on the kitchen floor"`; (2) rows of things with no authored placement text have no `placed` key; (3) after the phone has been moved (use the same world/fact route the engine uses to mark a thing moved: facts `wk_moved`), its row has no `placed` key; (4) no row in `people` has a `placed` key. In tests/test_draft_wire.py add two tests whose names contain `placed`: a row with `placed` renders exactly `It is on the kitchen floor.` after the Place sentence, and a row without it renders unchanged. Also add one test in tests/test_draft_request.py, name containing `placed`, that builds the real story's first request all the way to its rendered text (the same path the Step 4 runner uses) and asserts the text contains `It is on the kitchen floor.` without raising. If an existing test asserts exact row key sets and now fails only because of the new key, update that assertion; do not weaken any other assertion.

NOTE the real story's phone text must be read from the story, not hard-coded in the code. Run tests/test_draft_request.py, tests/test_draft_request_limit.py, tests/test_draft_wire.py, tests/test_door_request.py, tests/test_step4_cues.py, tests/test_step4_live_cues.py, tests/test_step4_live.py, tests/test_step4_m4.py, tests/test_step4_proofs.py and tests/test_draft_names_plural.py and report their result; all must pass. If a test elsewhere fails because of frozen Step 4 payload files, do NOT edit those files; just report which test and why."""

CHECK = f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s {REPO}/.venv .venv
git add -A
git diff --cached > {WORK}/out/placed-text.patch
changed=$(git diff --cached --name-only)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case " {ALLOWED} " in *" $f "*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
git diff --cached -U0 storygame/runtime/draft_request.py > {WORK}/out/code.diff
grep -q '"placed"' {WORK}/out/code.diff || {{ echo 'draft_request.py never adds the "placed" key'; exit 1; }}
if grep -E '^\\+.*(ALWAYS_LINES|CONDITIONAL_LINES)' {WORK}/out/code.diff; then echo "instruction lines must not change"; exit 1; fi
.venv/bin/ruff format --check storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py
.venv/bin/ruff check storygame/runtime/draft_request.py storygame/runtime/draft_wire.py tests/test_draft_request.py tests/test_draft_wire.py
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_request.py tests/test_draft_request_limit.py -k "placed" --durations=5 -rs > {WORK}/out/new.txt 2>&1 || {{ cat {WORK}/out/new.txt; exit 1; }}
grep -q "skipped" {WORK}/out/new.txt && {{ echo "a new test was skipped"; cat {WORK}/out/new.txt; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_request.py tests/test_draft_request_limit.py tests/test_draft_wire.py tests/test_door_request.py tests/test_step4_cues.py tests/test_step4_live_cues.py tests/test_step4_live.py tests/test_step4_m4.py tests/test_step4_proofs.py tests/test_draft_names_plural.py > {WORK}/out/all.txt 2>&1 || {{ cat {WORK}/out/all.txt; exit 1; }}
n=$(cat tests/test_draft_request.py tests/test_draft_wire.py | grep -c "def test_.*placed" || true)
[ "$n" -ge 7 ] || {{ echo "need at least 7 tests with 'placed' in the name, found $n"; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 300 ] || {{ echo "check took $elapsed s, budget 300 s"; exit 1; }}
echo "ok in $elapsed s"
"""

manifest = {
    "run_name": "placed-text",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        {
            "key": "placed-text",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 2400,
            "check_timeout_s": 600,
            "spec": SPEC,
            "check": CHECK,
            "expect_files": [f"{WORK}/out/placed-text.patch"],
            "verified": "Patch touches only draft_request.py, draft_wire.py and their tests; THINGS rows carry `placed` from world.place_text, only for things, omitted when none or moved; no instruction line changed; at least 7 new tests pass, and the draft request, wire, door, step 4 and plural-name test files all pass, in under 300 s.",
        }
    ],
}
Path(__file__).with_name("placed-text-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
