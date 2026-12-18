from light import *

# Owner, 2026-12-18: approved the test audit. Family 2 = tests that pin the wording and layout of the current
# authored scenes (spine prompts, richer-scene pins, frozen prompts, lighthouse copy). The context coverage
# report (run 50352991613) shows each file covers no storygame line that other tests do not also cover.
FILES = """tests/test_1a_spine_prompts.py tests/test_1b_spine_prompts.py tests/test_2a_spine_prompts.py tests/test_2b_spine_prompts.py tests/test_2c_spine_prompts.py tests/test_3ab_spine_prompts.py tests/test_early_1a_photo_sentences.py tests/test_frozen_prompts.py tests/test_lighthouse_discovery_copy.py tests/test_richer_1a_fixes.py tests/test_richer_1b.py tests/test_richer_1b_value.py tests/test_richer_1c_voice.py tests/test_richer_2a.py tests/test_richer_2b.py tests/test_richer_2c.py tests/test_richer_3a.py tests/test_richer_overprojection.py""".split()
SPEC = r'''TASK DELETETESTS2 (no model or network call). Delete 18 test files and their duration entries. Nothing else.

These tests pin the exact wording and placement of the current story scenes, which are still being changed, and each one covers no code that other tests do not also cover. Delete exactly these files with git rm:
- tests/test_1a_spine_prompts.py
- tests/test_1b_spine_prompts.py
- tests/test_2a_spine_prompts.py
- tests/test_2b_spine_prompts.py
- tests/test_2c_spine_prompts.py
- tests/test_3ab_spine_prompts.py
- tests/test_early_1a_photo_sentences.py
- tests/test_frozen_prompts.py
- tests/test_lighthouse_discovery_copy.py
- tests/test_richer_1a_fixes.py
- tests/test_richer_1b.py
- tests/test_richer_1b_value.py
- tests/test_richer_1c_voice.py
- tests/test_richer_2a.py
- tests/test_richer_2b.py
- tests/test_richer_2c.py
- tests/test_richer_3a.py
- tests/test_richer_overprojection.py

Then edit tests/shard_durations.json: remove the entry for each deleted file from its "files" object. Keep the rest of the file byte-for-byte (same indent and key order) and keep it valid JSON. Do not touch any other test, any script, or any doc.
'''
CHECK = r'''for f in tests/test_1a_spine_prompts.py tests/test_1b_spine_prompts.py tests/test_2a_spine_prompts.py tests/test_2b_spine_prompts.py tests/test_2c_spine_prompts.py tests/test_3ab_spine_prompts.py tests/test_early_1a_photo_sentences.py tests/test_frozen_prompts.py tests/test_lighthouse_discovery_copy.py tests/test_richer_1a_fixes.py tests/test_richer_1b.py tests/test_richer_1b_value.py tests/test_richer_1c_voice.py tests/test_richer_2a.py tests/test_richer_2b.py tests/test_richer_2c.py tests/test_richer_3a.py tests/test_richer_overprojection.py; do [ ! -e "$f" ] || { echo "still present: $f"; exit 1; }; done
$PY - <<'PYEOF'
import json
files = ['tests/test_1a_spine_prompts.py', 'tests/test_1b_spine_prompts.py', 'tests/test_2a_spine_prompts.py', 'tests/test_2b_spine_prompts.py', 'tests/test_2c_spine_prompts.py', 'tests/test_3ab_spine_prompts.py', 'tests/test_early_1a_photo_sentences.py', 'tests/test_frozen_prompts.py', 'tests/test_lighthouse_discovery_copy.py', 'tests/test_richer_1a_fixes.py', 'tests/test_richer_1b.py', 'tests/test_richer_1b_value.py', 'tests/test_richer_1c_voice.py', 'tests/test_richer_2a.py', 'tests/test_richer_2b.py', 'tests/test_richer_2c.py', 'tests/test_richer_3a.py', 'tests/test_richer_overprojection.py']
d = json.load(open("tests/shard_durations.json"))
left = [f for f in files if f in d["files"]]
assert not left, "still in shard_durations.json: %s" % left
print("durations ok", len(d["files"]))
PYEOF
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov tests/test_entry_points_misc.py tests/test_shard_balance.py tests/test_regen_shard_durations.py tests/test_quick_suite.py > $W/out/sh.log 2>&1 || { tail -25 $W/out/sh.log; exit 1; }
tail -1 $W/out/sh.log
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 4 --no-cov --collect-only tests > $W/out/col.log 2>&1 || { tail -25 $W/out/col.log; exit 1; }
tail -1 $W/out/col.log
'''
light("deletetests2", SPEC, CHECK, r"^tests/(test_[a-z0-9_]+\.py|shard_durations\.json)$", "18 scene-wording test files are deleted", [])
