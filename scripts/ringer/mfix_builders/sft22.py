from common import *

# SFT22: authoring not_yet_known lines for the other scenes' hidden-value claims (the owner's NOT KNOWN YET, every
# scene) broke three SFT16 tests that pinned which real claims carry a line. Make them independent of the real story.
SPEC = r'''TASK SFT22 (tests only; free, no model or network call). Only this one Ringer run is going; use `-n 0` for targeted runs.

PROBLEM. tests/test_not_yet_known.py pins which REAL story claims carry a `not_yet_known` line. The story now has lines on more claims (1A: k_sl_1a_a_r1, k_sl_1a_b_r0, k_sl_1a_b_r0w, k_sl_1a_b_r1, k_sl_1a_c_r2; 1B: k_sl_1b_d_r1; 1C: k_sl_1c_b_r1, k_sl_1c_b_r2, k_sl_1c_c_reach_her, k_sl_1c_h_r1, k_bridge_1c_infiltration; 2B: k_sl_2b_b_r4, k_sl_2b_b_r5, k_bridge_2b_archive_crisis; 3C: k_resolution_player_rescue), so three tests fail:
- test_a_claim_without_the_field_adds_no_list (asserts the exact real 1C list)
- test_the_list_holds_this_scenes_unknown_claims_in_scene_order (asserts the real list after its two edited lines)
- test_the_field_survives_source_compile_and_the_package_round_trip (asserts claim k_sl_1a_a_r1 has no field; it has one now)

FIX (edit only tests/test_not_yet_known.py; production code and story data do not change).
1. Add a helper `_bare_package()` that returns PACKAGE with every claim's `not_yet_known` set to None (same claims, same order), built with `_package_with_claims`.
2. test_a_claim_without_the_field_adds_no_list: use the bare package (via _use_package with monkeypatch as the other tests do): the request payload has NO `not_known_yet` key at all (restore the original `"not_known_yet" not in payload` meaning). Add the `monkeypatch` argument.
3. test_the_list_holds_this_scenes_unknown_claims_in_scene_order: start from the bare package, give k_sl_1c_b_r1 and k_sl_1c_b_r2 their two lines as now; the expected list is exactly those two lines in scene order (no real lines).
4. test_a_known_claim_leaves_the_list (and any other test that starts from the real PACKAGE and asserts the list) must also pass; where one asserts the absence of a line it already works, leave it; where its result depends on real lines, start it from the bare package.
5. test_the_field_survives_source_compile_and_the_package_round_trip: the `absent` claim is chosen dynamically as the first compiled claim whose `not_yet_known` is None AFTER the test has removed the field from k_sl_1a_a_r1 in the copied source ... simplest: pick `absent = next(item for item in compiled.knowledge.knowledge if item.not_yet_known is None)` (a claim with no line; one exists, e.g. in scenes 2A, 2C, 3A, 3B) and keep every other assertion.
Keep every test name. Any new helper is fine. Each test under 10 s.
'''
names = []
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "tests/test_not_yet_known\.py|tests/shard_durations\.json" || true)
[ -z "$bad" ] || { echo "only tests/test_not_yet_known.py may change: $bad"; exit 1; }
grep -q "_bare_package" tests/test_not_yet_known.py || { echo "the _bare_package helper is missing"; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_not_yet_known.py tests/test_request_lists.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; echo "the not_yet_known and request-list tests must pass"; exit 1; }
'''
allowed = "^tests/test_not_yet_known\\.py$|^tests/shard_durations\\.json$"
m = manifest("sft22", SPEC, CHECK, allowed, "The not_yet_known tests no longer depend on which real claims carry a line.", names, 1500, 4)
write("sft22", m)
