"""Shared pieces for the middle-act redesign Ringer manifests (owner, 2026-12-21)."""

WORK = "/home/bcorfman/dev/ringer-work/middle-act"
REPO = "/home/bcorfman/dev/freytag-middle"

PREAMBLE = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here; never edit anything outside it. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (that link is only the shared virtualenv; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing, run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files. Never edit data/, storygame/, packages/, docs/, scripts/ or .plans/. Read story source with `.venv/bin/python -m storygame.story_cli show <address>` or by reading data/stories/continuity-initiative/source/ (read only)."""

RED_RULES = """RED-TEST RULES (this is the test-first step). You write ONE new test file. The story source has NOT been changed yet, so the new tests must FAIL now and must fail on an `assert`, never on an import error, a missing fixture, a typo, a KeyError, or a bad path. Test structure and ids (facts, items, beats, placements, text that must be absent or present), not exact new prose wording: the prose will be written afterwards, so assert only on the stated structure. Load the story the way neighbouring tests do (read tests/test_scene_wants.py and one more nearby test for the helper to use). Each test must finish in under 1 s. Give every test a docstring that states the rule in plain words. Do not edit any existing test file; a later task updates those. Add the new file's name to tests/shard_durations.json the way neighbouring entries are written (look at the file; add one entry with a small plausible duration)."""


def red_check(test_file: str, min_failing: int, key: str) -> str:
    return f"""set -eo pipefail
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/{key}.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in {test_file}|tests/shard_durations.json) ;; *) echo "file not allowed (only {test_file} and tests/shard_durations.json): $f"; exit 1;; esac
done
grep -q "{test_file.split('/')[-1]}" tests/shard_durations.json || {{ echo "tests/shard_durations.json has no entry for {test_file}"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
.venv/bin/python -m ruff format --check {test_file}
.venv/bin/python -m ruff check {test_file}
set +e
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 --tb=line {test_file} > {WORK}/out/{key}.txt 2>&1
rc=$?
set -e
[ "$rc" -eq 1 ] || {{ echo "expected pytest exit 1 (some tests fail on assertions), got $rc"; tail -60 {WORK}/out/{key}.txt; exit 1; }}
if grep -qiE "[0-9]+ errors?" {WORK}/out/{key}.txt; then echo "pytest reported errors (collection or fixture), tests must fail on asserts only"; tail -60 {WORK}/out/{key}.txt; exit 1; fi
bad=$(grep -E "(Error|Exception)" {WORK}/out/{key}.txt | grep -v "AssertionError" | grep -vE "^(=|-)" || true)
[ -z "$bad" ] || {{ echo "a test failed for a reason other than an assert:"; echo "$bad"; exit 1; }}
failed=$(grep -oE "[0-9]+ failed" {WORK}/out/{key}.txt | head -1 | grep -oE "[0-9]+" || echo 0)
[ "$failed" -ge {min_failing} ] || {{ echo "only $failed tests fail; need at least {min_failing} red tests"; tail -40 {WORK}/out/{key}.txt; exit 1; }}
if grep -qE "skipped|xfailed" {WORK}/out/{key}.txt; then echo "skip or xfail is not allowed"; exit 1; fi
echo "ok: $failed red tests, all failing on asserts"
"""


def red_task(key: str, test_file: str, min_failing: int, spec_body: str) -> dict:
    return {
        "key": key,
        "task_type": "code-feature",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": 1800,
        "check_timeout_s": 300,
        "spec": f"{PREAMBLE}\n\nYOUR TASK: write the red (failing) tests for one story change.\nYou own exactly one new file: {test_file} (plus one new entry in tests/shard_durations.json).\n\n{RED_RULES}\n\n{spec_body}\n\nTIME BUDGET: the file must run in under 10 s in total. Run it when done: PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 --tb=line {test_file}   (it must exit 1 with at least {min_failing} failures, all on asserts).",
        "check": red_check(test_file, min_failing, key),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": f"{test_file} has at least {min_failing} tests that fail on assertions only, only that file and the shard durations entry changed, ruff clean.",
    }


def green_check(files: list[str], key: str, extra_run: str = "", flags: str = "", workers: int = 0) -> str:
    listed = " ".join(files)
    pylisted = " ".join(f for f in files if f.endswith(".py"))
    allowed = "|".join(files)
    return f"""set -eo pipefail
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/{key}.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in {allowed}|tests/shard_durations.json) ;; *) echo "file not allowed: $f (only {listed} and tests/shard_durations.json)"; exit 1;; esac
done
for f in $changed; do
  case "$f" in *.py)
    before=$(git show HEAD:"$f" 2>/dev/null | grep -c "^ *def test_" || true)
    after=$(grep -c "^ *def test_" "$f" || true)
    [ "$after" -ge "$before" ] || {{ echo "$f lost tests: $before -> $after"; exit 1; }}
    skips=$(git diff --cached HEAD -U0 -- "$f" | grep -E '^\\+' | grep -E 'pytest\\.(mark\\.)?(skip|xfail)' || true)
    [ -z "$skips" ] || {{ echo "$f adds skip/xfail: $skips"; exit 1; }}
  ;; esac
done
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$' || true)
[ -z "$pyfiles" ] || .venv/bin/python -m ruff format --check $pyfiles
[ -z "$pyfiles" ] || .venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n {workers} {flags} --tb=short {pylisted} --durations=5 -rs > {WORK}/out/{key}.txt 2>&1 || {{ tail -80 {WORK}/out/{key}.txt; exit 1; }}
if grep -qE "skipped|xfailed" {WORK}/out/{key}.txt; then echo "a test was skipped or xfailed"; tail -40 {WORK}/out/{key}.txt; exit 1; fi
{extra_run}
echo ok
"""


def green_task(key: str, files: list[str], spec_body: str, timeout_s: int = 2400, flags: str = "", workers: int = 0) -> dict:
    owned = ", ".join(files)
    return {
        "key": key,
        "task_type": "code-fix",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": timeout_s,
        "check_timeout_s": 600,
        "spec": f"{PREAMBLE}\n\nYOUR TASK: update tests to follow an intended story change.\nYou own exactly these test files: {owned}.\n\nRULES FOR EDITING TESTS. Update each failing or outdated test to describe the NEW behaviour; keep its purpose and the strength of its assertions. Never delete a test, never weaken an assertion (no dropping `assert`, no widening an equality into a membership or truthiness check, no skip or xfail), never hide a failure behind a broad try/except. Story text in compiled data has `$name` variables already resolved (for example the theorist's name appears as a real first name), so do not assert on a literal `$theorist` prefix of compiled text; compare against values read the same way neighbouring tests do. Every test must finish in under 10 s.\n\n{spec_body}\n\nRun the owned files when done: PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 {' '.join(files)}",
        "check": green_check(files, key, flags=flags, workers=workers),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": f"Every test in {owned} passes, only those files changed, no test lost, no skip or xfail, ruff clean.",
    }
