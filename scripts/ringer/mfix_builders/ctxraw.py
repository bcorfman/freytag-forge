from light import *

# Owner, 2026-12-18: the test audit needs the raw per-test coverage data, including the nightly tests, to compute
# which test files can go without losing any covered line. The context report only keeps counts.
SPEC = r'''TASK CTXRAW (no model or network call). Edit ONLY .github/workflows/coverage-context-report.yml (a GitHub Actions workflow; no other file). Two changes, nothing else:
1. In the step named "Run context coverage report", add `--run-nightly` to the pytest command so the nightly-marked tests are covered too. The command becomes: TMPDIR=/tmp uv run pytest -q --cov --cov-context=test --run-nightly --tier-report=artifacts/test-suite-context-health.json
2. Add a new step directly after "Build per-test redundancy report" (before the upload step), with `if: always()`, named "Keep the raw context coverage data", whose run is: `cp .coverage artifacts/coverage-contexts.data || true`.
Keep the file's indentation and every other line byte-for-byte. Validate with: .venv/bin/python -c "import yaml;yaml.safe_load(open('.github/workflows/coverage-context-report.yml'))" . Do not change any Python file.
'''
CHECK = r'''$PY -c "import yaml;d=yaml.safe_load(open('.github/workflows/coverage-context-report.yml'));print('yaml ok')" || { echo "workflow is not valid YAML"; exit 1; }
grep -q -- "--cov-context=test --run-nightly --tier-report=artifacts/test-suite-context-health.json" .github/workflows/coverage-context-report.yml || { echo "pytest command not updated"; exit 1; }
grep -q "cp .coverage artifacts/coverage-contexts.data" .github/workflows/coverage-context-report.yml || { echo "copy step missing"; exit 1; }
[ "$(git diff --stat -- . ':!.venv' | grep -c '|')" -le 1 ] || { echo "more than one file changed"; git diff --stat; exit 1; }
'''
light("ctxraw", SPEC, CHECK, r"^\.github/workflows/coverage-context-report\.yml$", "The context coverage workflow keeps the raw per-test data and runs the nightly tests", [])
