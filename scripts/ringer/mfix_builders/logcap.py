from light import *

SPEC = r'''TASK LOGCAP (no model or network call). One change: the saved draft log keeps only the newest records.

Edit only storygame/runtime/draft_history.py and a NEW test file tests/test_draft_history.py (plus its row in tests/shard_durations.json).

BACKGROUND: `append_records` in storygame/runtime/draft_history.py adds each turn's record to `state.draft_log` with no limit; the log grows about 2 KB a turn and is saved with the player's game. Every reader of the log looks only at the current scene's records (cues, pacing, remembered detail) or at the last record (`line_index`, `replace_last_record`, pressure moment), so dropping the oldest records is safe as long as the recent ones stay.

CHANGE: add a module constant `MAX_LOG_RECORDS = 400` in draft_history.py and make `append_records` return only the newest MAX_LOG_RECORDS entries (the existing entries followed by the new ones, then the tail slice). Keep the return type (a tuple of dicts), keep copying entries, and do not mutate the inputs. Change nothing else: `replace_last_record`, `record_to_log` and `records_from_log` stay as they are.

TESTS, written first, in the new file tests/test_draft_history.py. Build records the way tests/test_draft_cues.py does with its `rec(**changes)` helper (copy that small helper; do not import from another test file). Each test below must fail today on an assertion (not an import or name error):
1. test_the_log_keeps_only_the_newest_records: append 450 records whose `line_index` runs 1 to 450, one call at a time through `append_records`; the log has exactly MAX_LOG_RECORDS entries, the first has line_index 51 and the last has line_index 450.
2. test_a_log_under_the_cap_keeps_every_record: append 10 records; the log has 10 entries in order.
3. test_one_call_with_more_than_the_cap_keeps_the_newest: one call appending 450 records at once keeps the last 400 (first line_index 51).
4. test_the_next_line_index_still_follows_the_newest_record: after 450 appends, `max(record.line_index for record in records_from_log(log)) + 1` is 451.
5. test_replace_last_record_still_replaces_only_the_final_entry on a capped log: the length stays 400 and only the final entry changes.
Time the new tests (--durations=10); report any over 10 s. Do not run the whole test suite. Run `tests/test_draft_*.py tests/test_door_request.py` once at the end with `-n 6` as the broad check.
'''
CHECK = r'''grep -q "MAX_LOG_RECORDS" storygame/runtime/draft_history.py || { echo "MAX_LOG_RECORDS missing in draft_history.py"; exit 1; }
grep -rn "400" storygame/runtime/draft_history.py | grep -q "MAX_LOG_RECORDS" || { echo "MAX_LOG_RECORDS must be 400"; exit 1; }
git diff --quiet HEAD -- packages || { echo "packages must not change"; exit 1; }
cp storygame/runtime/draft_history.py $W/out/new_history.py
git show HEAD:storygame/runtime/draft_history.py > storygame/runtime/draft_history.py
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_history.py > $W/out/red.log 2>&1 && red_rc=0 || red_rc=$?
cp $W/out/new_history.py storygame/runtime/draft_history.py
[ "$red_rc" -ne 0 ] || { echo "the new tests pass on the ORIGINAL code"; exit 1; }
grep -E "^E +(Assertion|assert)" $W/out/red.log > /dev/null || { tail -30 $W/out/red.log; echo "the red run did not fail on an assertion"; exit 1; }
! grep -E "^E +(ImportError|ModuleNotFoundError|NameError|SchemaError|SyntaxError|KeyError)" $W/out/red.log || { tail -30 $W/out/red.log; echo "red run failed for another reason"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_*.py tests/test_door_request.py --durations=3 > $W/out/draft.log 2>&1 || { tail -40 $W/out/draft.log; exit 1; }
tail -3 $W/out/draft.log
'''
light("logcap", SPEC, CHECK, r"^(storygame/runtime/draft_history\.py|tests/test_draft_history\.py|tests/shard_durations\.json)$",
      "The draft log keeps only the newest 400 records",
      ["test_the_log_keeps_only_the_newest_records", "test_a_log_under_the_cap_keeps_every_record",
       "test_one_call_with_more_than_the_cap_keeps_the_newest", "test_the_next_line_index_still_follows_the_newest_record",
       "test_replace_last_record_still_replaces_only_the_final_entry"])
