set -e
START=$(date +%s)
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
OWNED=" packages/worldkeeper/src/worldkeeper/model.py storygame/runtime/draft_changes.py storygame/runtime/draft_additions.py storygame/runtime/draft_repair.py storygame/runtime/draft_records.py storygame/runtime/draft_record.py "
for f in $(git status --porcelain | grep -v '\.venv' | sed 's/^...//'); do
  case "$OWNED" in
    *" $f "*) ;;
    *) echo "WHY: edited outside ownership: $f"; exit 1;;
  esac
done
CHANGED=$(git diff HEAD --stat -- tests packages/worldkeeper/tests | wc -l)
[ "$CHANGED" -eq 0 ] || { echo "WHY: a test file was edited; tests are frozen"; git diff HEAD --stat -- tests packages/worldkeeper/tests; exit 1; }
$PY -m ruff format $(git diff HEAD --name-only -- '*.py')
$PY -m ruff check $(git diff HEAD --name-only -- '*.py')
$PY -m pytest -n 0 -p no:cacheprovider -q --tb=short tests/test_draft_guard_pins.py tests/test_draft_guard_new.py packages/worldkeeper/tests/test_destination_redirect.py
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short packages/worldkeeper/tests
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short tests/test_draft_additions.py tests/test_draft_turn.py tests/test_step4_live.py tests/test_step4_proofs.py tests/test_step4_scoring.py tests/test_step4_replay.py
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short $(ls tests/test_draft_*.py | grep -v -e test_draft_additions.py -e test_draft_turn.py -e test_draft_guard)
rm -rf /tmp/guards-dry-$$
$PY -m storygame.runtime.step4_proofs dry-run --cases .plans/new-game-plan/step4-run/cases.json --out /tmp/guards-dry-$$ > /tmp/guards-dry-$$.out 2>&1
H1=$(sha256sum /tmp/guards-dry-$$/payloads.jsonl | cut -c1-64)
H2=$(sha256sum .plans/new-game-plan/step4-run/dry/payloads.jsonl | cut -c1-64)
[ "$H1" = "$H2" ] || { echo "WHY: the model's first requests changed (rebuilt $H1, frozen $H2); the redirect must not change any request text"; exit 1; }
END=$(date +%s)
[ $((END-START)) -le 1500 ] || { echo "WHY: check took $((END-START)) s, over the 1500 s budget"; exit 1; }
git add -A -- storygame packages
git diff --cached HEAD -- storygame packages > /home/bcorfman/dev/ringer-work/guards/build.patch
[ -s /home/bcorfman/dev/ringer-work/guards/build.patch ] || { echo "WHY: empty patch"; exit 1; }
echo "build patch exported"
