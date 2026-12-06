set -e
START=$(date +%s)
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD TMPDIR=/tmp
PY=.venv/bin/python
OWNED=" tests/test_draft_guard_pins.py tests/test_draft_guard_new.py packages/worldkeeper/tests/test_destination_redirect.py tests/shard_durations.json packages/worldkeeper/src/worldkeeper/model.py "
for f in $(git status --porcelain | grep -v '\.venv' | sed 's/^...//'); do
  case "$OWNED" in
    *" $f "*) ;;
    *) echo "WHY: edited outside ownership: $f"; exit 1;;
  esac
done
ADDED=$(git diff HEAD --numstat -- packages/worldkeeper/src/worldkeeper/model.py | awk '{print $1}')
DELETED=$(git diff HEAD --numstat -- packages/worldkeeper/src/worldkeeper/model.py | awk '{print $2}')
[ "${ADDED:-0}" -le 25 ] || { echo "WHY: model.py gained ${ADDED} lines; only the stub is allowed"; exit 1; }
[ "${DELETED:-0}" -eq 0 ] || { echo "WHY: model.py lost lines; only adding the stub is allowed"; exit 1; }
$PY -m ruff format tests/test_draft_guard_pins.py tests/test_draft_guard_new.py packages/worldkeeper/tests/test_destination_redirect.py
$PY -m ruff check tests/test_draft_guard_pins.py tests/test_draft_guard_new.py packages/worldkeeper/tests/test_destination_redirect.py packages/worldkeeper/src/worldkeeper/model.py
REPORT=/tmp/guards-red-$$.xml
$PY -m pytest -n 0 -p no:cacheprovider -q --tb=short --junitxml=$REPORT tests/test_draft_guard_pins.py tests/test_draft_guard_new.py packages/worldkeeper/tests/test_destination_redirect.py > /tmp/guards-red-$$.out 2>&1 || true
[ -s "$REPORT" ] || { echo "WHY: pytest produced no report"; tail -30 /tmp/guards-red-$$.out; exit 1; }
python3 /home/bcorfman/dev/freytag-forge/scripts/ringer/guards/check_red_report.py $REPORT
END=$(date +%s)
[ $((END-START)) -le 600 ] || { echo "WHY: check took $((END-START)) s, over the 600 s budget"; exit 1; }
git add -A -- tests packages
git diff --cached HEAD -- tests packages > /home/bcorfman/dev/ringer-work/guards/tests.patch
[ -s /home/bcorfman/dev/ringer-work/guards/tests.patch ] || { echo "WHY: empty patch"; exit 1; }
echo "tests patch exported"
