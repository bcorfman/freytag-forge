set -e
START=$(date +%s)
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
OWNED=" storygame/runtime/step4_cue_move.py tests/test_step4_cue_move.py storygame/runtime/step4_live_cues.py scripts/step4_cue_move_run.py tests/shard_durations.json "
for f in $(git status --porcelain | grep -v -e '\.venv' -e 'notes.md' | sed 's/^...//'); do
  case "$OWNED" in
    *" $f "*) ;;
    *) echo "WHY: edited outside ownership: $f"; exit 1;;
  esac
done
for f in storygame/runtime/step4_cue_move.py tests/test_step4_cue_move.py scripts/step4_cue_move_run.py; do
  [ -s "$f" ] || { echo "WHY: missing deliverable $f"; exit 1; }
done
PYF=$(git status --porcelain | grep -v '\.venv' | sed 's/^...//' | grep '\.py$' | grep -v '^scripts/')
$PY -m ruff format $PYF
$PY -m ruff check $PYF
$PY -m pytest -n 0 -p no:cacheprovider -q --tb=short tests/test_step4_cue_move.py
$PY -m pytest -n 2 -p no:cacheprovider -q --tb=short tests/test_step4_live_cues.py tests/test_step4_cues.py
$PY -m py_compile scripts/step4_cue_move_run.py
# independent check of the move on the six real frozen first requests
$PY - <<'PYEOF'
import json
from storygame.runtime.step4_cue_move import move_cue_lines
CUE=("Make one person or the clock act now.","This time use ","What ","If this action concerns ")
want={"M6-pressure-ci-1C","M6-pressure-ci-2B","M6-pressure-ci-2C","M6-closing-ci-3B","M6-closing-ci-2B","M6-closing-ci-2A"}
seen=set()
for l in open(".plans/new-game-plan/step4-run/dry/m6/payloads.jsonl"):
    r=json.loads(l)
    if r["case"] not in want: continue
    seen.add(r["case"])
    s,u=move_cue_lines(r["system"],r["user"])
    assert s!=r["system"], f"WHY: nothing moved for {r['case']}"
    removed=[x for x in r["system"].split("\n") if x not in s.split("\n")]
    assert removed and all(x.startswith(CUE) for x in removed), f"WHY: removed a non-cue line in {r['case']}: {removed}"
    assert s=="\n".join(x for x in r["system"].split("\n") if x not in removed), f"WHY: system changed beyond removed cue lines in {r['case']}"
    assert u.count("THIS TURN:")==1, f"WHY: THIS TURN section count in {r['case']}"
    head,tail=u.split("THIS TURN:")
    assert head.endswith("\n\n") and tail.split("\n\nPLAYER:")[0] and "\n\nPLAYER:" in tail, f"WHY: section not directly before PLAYER in {r['case']}"
    assert u.replace(u[u.index("THIS TURN:"):u.index("PLAYER:")],"")==r["user"], f"WHY: user changed beyond the inserted section in {r['case']}"
    block=u[u.index("THIS TURN:"):u.index("PLAYER:")]
    assert " wants: " not in block, f"WHY: wants text moved in {r['case']}"
    if "pressure" in r["case"]:
        assert "does what the player said" in block and "Kristin" in block, f"WHY: roles not named in {r['case']}"
    else:
        assert "settle it now" in block, f"WHY: closing not moved in {r['case']}"
    assert move_cue_lines(s,u)==(s,u), f"WHY: not idempotent for {r['case']}"
assert seen==want, f"WHY: missing frozen cases {want-seen}"
print("six real requests ok")
PYEOF
grep -n "proof" storygame/runtime/step4_live_cues.py | grep -n "cuemove\|split\|startswith" >/dev/null || { echo "WHY: driver does not accept the m6-cuemove proof name"; exit 1; }
git diff HEAD --stat -- storygame/runtime/step4_live_cues.py | tail -1
END=$(date +%s)
[ $((END-START)) -le 600 ] || { echo "WHY: check took $((END-START)) s, over the 600 s budget"; exit 1; }
git add -A -- storygame tests scripts
git diff --cached HEAD -- storygame tests scripts > /home/bcorfman/dev/ringer-work/cuemove/build.patch
[ -s /home/bcorfman/dev/ringer-work/cuemove/build.patch ] || { echo "WHY: empty patch"; exit 1; }
echo "build patch exported"
