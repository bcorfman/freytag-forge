from common import *
SPEC = r'''TASK (retire the stale environment screen). The nightly run has failed every night since 2026-12-05 because five tests in tests/test_environment_screen.py fail: the script scripts/ringer/environment_narration/screen.py (the old six-start environment screen) now builds a capture provider from the environment in its dry run and dies with "CLOUDFLARE_WORKER_URL is not configured". It is a finished experiment, superseded by observation mode, and nothing else imports it (verify with rg before you delete: only tests/test_environment_screen.py imports `screen`; old Ringer builder scripts and manifests under scripts/ringer/ only mention it as history and stay untouched).
1. Delete scripts/ringer/environment_narration/screen.py and tests/test_environment_screen.py.
2. Delete any other file that exists ONLY for them (a fixture or data file nothing else reads: check with rg; if unsure, leave it and say so in your final message).
3. Add one row to docs/retired-code.md in its existing table format: purpose "The old six-start environment screen (dry matrix, fake transport, smoke) of the environment narration experiment, replaced by observation mode", the deleted paths, and the same last column the neighbouring rows use.
4. Remove the "tests/test_environment_screen.py" row from tests/shard_durations.json (keep formatting and order).
Do not edit anything else. No new tests are needed (this is a pure deletion; the existing suite is the proof).
'''
CHECK = r'''[ ! -e scripts/ringer/environment_narration/screen.py ] || { echo "screen.py still exists"; exit 1; }
[ ! -e tests/test_environment_screen.py ] || { echo "test_environment_screen.py still exists"; exit 1; }
grep -q "environment_screen\|environment screen" docs/retired-code.md || { echo "no retired-code row for the environment screen"; exit 1; }
if grep -q "test_environment_screen" tests/shard_durations.json; then echo "stale shard row remains"; exit 1; fi
if grep -rn --include="*.py" "environment_narration import screen\|environment_narration.screen" tests storygame scripts/quick_suite.py scripts/regen_shard_durations.py; then echo "something still imports the screen"; exit 1; fi
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 8 --run-nightly tests/test_environment_smoke_direct.py tests/test_environment_classifier_smoke.py tests/test_regen_shard_durations.py > $W/out/rel.log 2>&1 || { tail -30 $W/out/rel.log; exit 1; }
tail -2 $W/out/rel.log
''' 
allowed="^scripts/ringer/environment_narration/|^tests/test_environment_screen\\.py$|^tests/shard_durations\\.json$|^docs/retired-code\\.md$"
check=(CHECK_HEAD % {"key":"t7"}) + CHECK + (CHECK_TAIL % {"key":"t7","allowed":allowed})
m = manifest("t7", SPEC, "", allowed, "The stale environment screen and its five failing nightly tests are deleted, bookmarked in retired-code.md, and the quick tier passes.", [], 1800)
m["tasks"][0]["check"]=check
write("t7", m)
