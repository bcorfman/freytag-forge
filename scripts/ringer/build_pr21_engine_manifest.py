"""Ringer manifest: PR21 engine fix (owner-aware commands for the model)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr21-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 5 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + "TASK owner-aware-command. Bug: in the live draft path (storygame/runtime/draft_turn.py, `run_draft_line` / `_prepare_piece`-style code that builds the model request), the model is sent the player's command as typed. When two things in the scene share a head noun (for example the player's own phone and the friend's phone on the kitchen floor), the model often answers with its `clarify` field and the player sees 'Do you mean X or Y?' even though the command said 'my phone' or 'the phone'. storygame/runtime/reference_resolution.py already knows the answer: `resolve_references(state, command)` returns resolutions (noun, entity_id) with no question, applying the rule 'my X prefers things the protagonist owns; the X prefers things she does not own' (see `_noun_matches`, `_replace_matches`, `_NounMatch`, `display_name`). Required: before the model request is built, rewrite the command text SENT TO THE MODEL (the request payload `command` only; keep the stored record command, published text and everything else unchanged) so that each noun phrase that matched SEVERAL scene things and was narrowed to ONE by that rule is replaced by the narrowed thing's display name (for example 'Call Josephine on my phone.' becomes 'Call Josephine on Claire\'s phone.', 'Use my phone.' becomes 'Use Claire\'s phone.', 'Turn on the phone.' becomes 'Turn on Josephine\'s phone.'). Nouns that matched one thing, or a command with no shared name, are sent exactly as written. If the resolver would ask a question (still ambiguous), send the command unchanged. Add a small public helper in reference_resolution.py for the rewrite and call it from draft_turn.py; reuse the existing private helpers, no duplicate matching logic. Story-agnostic: no story ids or words in code.\n\nFiles you may change: storygame/runtime/reference_resolution.py and storygame/runtime/draft_turn.py only. The red test tests/test_draft_owner_aware_command.py is written: do NOT edit it; all its tests must pass. Do not edit any other test unless an existing test pinned the old text sent to the model (then update only that expectation and say which). Do not touch data/ or snapshots. Do not run the whole suite. Do not index the repo.\n"
R1 = "tests/test_draft_owner_aware_command.py tests/test_possessive_reference.py tests/test_reference_resolution.py tests/test_reference_clarification.py tests/test_reference_binding.py tests/test_resolution_cascade.py tests/test_1a_phone_call.py tests/test_1a_five_run_fixes.py tests/test_draft_names_short.py tests/test_draft_player_named.py tests/test_draft_questions.py tests/test_draft_clarify_scenarios.py tests/test_draft_request.py tests/test_draft_lines.py tests/test_draft_line_cases.py tests/test_place_scoped_feed.py"
A1 = "storygame/runtime/reference_resolution.py storygame/runtime/draft_turn.py"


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
    "run_name": "pr21-engine",
    "workdir": WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("a-owner-aware-command", S1, A1, "tests/test_draft_owner_aware_command.py", R1, 900),
    ],
}
Path(__file__).with_name("pr21-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
