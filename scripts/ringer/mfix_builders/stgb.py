from common import *

# Follow-up to stg-web: the code is committed; its tests let 27 of 60 breakages through.
SPEC = r'''TASK STG-WEB-B (tests only; no model or network call): commit HEAD~ added the staging web path (storygame/runtime/draft_live.py, draft_web.py, the draft_mode parts of storygame/web_demo.py, and step4_runner using draft_live.render_request). Its tests are too thin. Add hermetic tests (fake model, fake urlopen, TestClient) to tests/test_draft_live.py and tests/test_draft_web.py so that every breakage below makes a test fail:
  draft_live: the "\n" joining review instructions; an empty url raises before any request; a non-200 status; a model other than the pinned one; a narration that is not a string; each must raise DraftTransportError.
  draft_web: the "\n\n" joining published pieces; the infrastructure / warning / composed_rejected branches; the "noun" fallback.
  step4_runner: a review request sends payload None, a draft request sends the payload without instructions.
  web_demo: draft mode is OFF when FREYTAG_TURN_PROVIDER is "scripted" or a provider_factory is given on staging, ON for plain staging (no factory: worker_draft_model is used with the two CLOUDFLARE env values); FREYTAG_EXPOSE_PROMPT in both modes; ending_marker present only when the story is complete and has an ending, on /turn and /game-break; a composed rejection is 409, an unexpected ValueError or other exception is 500, a RuntimeStateError is 409; a wrong warning_id on /game-break is 409 and changes nothing while the right one works.
You may patch run_draft_line / draft_web functions in a test to reach a branch. Do not add tests for logging calls: exempt those (logger.warning / logger.exception lines) in scripts/mutation_exemptions/stg-web-b.json (same format as the other files there) with a reason. If a test shows a real bug, fix it in the source and say so.
Edit only: tests/test_draft_web.py, tests/test_draft_live.py, tests/shard_durations.json, scripts/mutation_exemptions/stg-web-b.json, and those four source files only for a real bug.
'''
CHECK = r'''set -eu
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
W=/home/bcorfman/dev/ringer-work/stg-web-b
rm -rf $W/out && mkdir -p $W/out
.venv/bin/ruff check . || exit 1
changed=$(git status --porcelain | awk '{print $NF}' | grep '\.py$' || true)
[ -z "$changed" ] || .venv/bin/ruff format $changed
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_web.py tests/test_draft_live.py tests/test_web_demo.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
exempt=""; [ ! -f scripts/mutation_exemptions/stg-web-b.json ] || exempt="--exempt scripts/mutation_exemptions/stg-web-b.json"
timeout 1400 $PY scripts/mutation_gate.py --base 681ef312 --paths storygame/runtime/draft_live.py storygame/runtime/draft_web.py storygame/runtime/step4_runner.py storygame/web_demo.py --tests tests/test_draft_web.py tests/test_draft_live.py tests/test_web_demo.py tests/test_step4_runner.py --max-mutants 60 $exempt > $W/out/gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate|^baseline" $W/out/gate.log | head -30; exit 1; }
tail -1 $W/out/gate.log
rm .venv
git add -A
git diff --cached > $W/stg-web-b.patch
extra=$(git diff --cached --name-only | grep -v -E '^tests/|^scripts/mutation_exemptions/stg-web-b\.json$|^storygame/(web_demo|runtime/(draft_live|draft_web|step4_runner))\.py$' || true)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
'''
m = manifest("stg-web-b", SPEC, "", "", "The staging web path's tests catch the listed breakages", [], timeout=3000)
m["tasks"][0]["check"] = CHECK
m["tasks"][0]["check_timeout_s"] = 1800
m["tasks"][0]["spec"] = PREAMBLE + SPEC + "Check your work with `sh /home/bcorfman/dev/ringer-work/stg-web-b/stg-web-b.fast.sh`; the mutation gate takes about 15 minutes and is run for you afterwards, so do not run it yourself.\n"
write("stg-web-b", m)
