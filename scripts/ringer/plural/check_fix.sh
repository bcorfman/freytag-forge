set -e
START=$(date +%s)
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
OWNED=" storygame/runtime/draft_names.py tests/test_draft_names_plural.py "
for f in $(git status --porcelain | grep -v -e '\.venv' -e 'notes.md' | sed 's/^...//'); do
  case "$OWNED" in
    *" $f "*) ;;
    *) echo "WHY: edited outside ownership: $f"; exit 1;;
  esac
done
$PY -m ruff format $(git diff HEAD --name-only -- '*.py')
$PY -m ruff check $(git diff HEAD --name-only -- '*.py')
$PY -m pytest -n 0 -p no:cacheprovider -q --tb=short tests/test_draft_names_plural.py packages/worldkeeper/tests/test_name_plural.py
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short packages/worldkeeper/tests
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short tests/test_draft_names.py tests/test_draft_names_short.py tests/test_draft_additions.py tests/test_draft_turn.py tests/test_draft_player_named.py tests/test_step4_live.py tests/test_step4_proofs.py tests/test_step4_scoring.py tests/test_step4_replay.py
$PY -m pytest -n 4 -p no:cacheprovider -q --tb=short $(ls tests/test_draft_*.py | grep -v -e test_draft_names -e test_draft_additions.py -e test_draft_turn.py -e test_draft_player_named.py)
$PY - <<'PYEOF'
import json
from storygame.runtime import step4_proofs as sp
from storygame.runtime.draft_names import bind_name
g=json.load(open('.plans/new-game-plan/step4-run/cases.json'))['m8']
s=sp._prepare_group(g,[])
bad=[n for n in ('stapler','staplers') if bind_name(s,n).status!='unavailable']
good=bind_name(s,'manuscript page').status
assert not bad, f"WHY: unknown thing binds: {bad}"
assert good=='bound', f"WHY: singular of a known thing no longer binds: {good}"
print('leak check ok')
PYEOF
rm -rf /tmp/plural-dry-$$
$PY -m storygame.runtime.step4_proofs dry-run --cases .plans/new-game-plan/step4-run/cases.json --out /tmp/plural-dry-$$ > /tmp/plural-dry-$$.out 2>&1
H1=$(sha256sum /tmp/plural-dry-$$/payloads.jsonl | cut -c1-64)
H2=$(sha256sum .plans/new-game-plan/step4-run/dry/payloads.jsonl | cut -c1-64)
[ "$H1" = "$H2" ] || { echo "WHY: the model's first requests changed (rebuilt $H1, frozen $H2); the change must not alter any request text"; exit 1; }
END=$(date +%s)
[ $((END-START)) -le 1500 ] || { echo "WHY: check took $((END-START)) s, over the 1500 s budget"; exit 1; }
git add -A -- storygame tests
git diff --cached HEAD -- storygame tests > /home/bcorfman/dev/ringer-work/plural/fix.patch
[ -s /home/bcorfman/dev/ringer-work/plural/fix.patch ] || { echo "WHY: empty patch"; exit 1; }
echo "fix.patch exported"
