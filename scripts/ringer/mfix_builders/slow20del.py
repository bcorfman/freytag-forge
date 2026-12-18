from light import *

# Owner, 2026-12-18: "do the 20 slowest files first". Of the 20 slowest line-redundant files, six test finished
# experiment harnesses (live baseline, 3C variation arms) and are deleted.
SPEC = r'''TASK SLOW20DEL (no model or network call). Delete six finished experiment test files and their duration entries. Nothing else.

They test the finished live-baseline harness and the 3C variation experiments; each covers no storygame line that other tests do not also cover, and nothing imports them. Delete exactly these files with git rm:
- tests/test_live_baseline_evidence.py
- tests/test_live_baseline_enforce.py
- tests/test_live_baseline_feedback_routes.py
- tests/test_3c_recall_live.py
- tests/test_3c_families_offer.py
- tests/test_3c_surface_binding.py

Then edit tests/shard_durations.json: remove the entry for each deleted file from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON. Do not touch any other file. If a surviving test fails to collect or import, STOP and report which deleted file it needs; do not add helpers or edit other tests.
'''
CHECK = r'''for f in tests/test_live_baseline_evidence.py tests/test_live_baseline_enforce.py tests/test_live_baseline_feedback_routes.py tests/test_3c_recall_live.py tests/test_3c_families_offer.py tests/test_3c_surface_binding.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json
files = ['tests/test_live_baseline_evidence.py', 'tests/test_live_baseline_enforce.py', 'tests/test_live_baseline_feedback_routes.py', 'tests/test_3c_recall_live.py', 'tests/test_3c_families_offer.py', 'tests/test_3c_surface_binding.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 0 --no-cov tests/test_shard_balance.py > $W/out/sh0.log 2>&1 || {{ tail -25 $W/out/sh0.log; exit 1; }}
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_regen_shard_durations.py tests/test_quick_suite.py > $W/out/sh.log 2>&1 || { tail -25 $W/out/sh.log; exit 1; }
tail -1 $W/out/sh.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("slow20del", SPEC, CHECK, r"^tests/(test_[a-z0-9_]+\.py|shard_durations\.json)$", "Six finished experiment test files are deleted", [])
