set -e
export PYTHONPATH=$PWD TMPDIR=/tmp
git add -A
git diff --cached > /tmp/claude-1000/s/515514090142/scratchpad/telemetry.patch
[ "$(git diff --cached --name-only)" = "tests/test_report_telemetry.py" ] || { echo "only tests/test_report_telemetry.py may change"; exit 1; }
/home/bcorfman/dev/freytag-forge/.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider tests/test_report_telemetry.py
