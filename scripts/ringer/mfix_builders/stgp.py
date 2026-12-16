from common import *

# Breakage from the first real-model playthrough (.plans/new-game-plan/stg-playthrough-1*): a mis-filled
# new person or thing threw away the whole turn with "That did not work".
SPEC = r'''TASK STG-PLAY (no real model or network call). Another Ringer run is adding tests to tests/test_draft_web.py and tests/test_draft_live.py: do not edit those two files.

A real-model playthrough (.plans/new-game-plan/stg-playthrough-1.md, requests and raw replies in stg-playthrough-1-ledger.jsonl, one JSON row per call with "user" ending in the player's command and "reply") ended ordinary commands in "That did not work." because the draft's `additions` list was wrong while the prose was fine:
 - "Ask Officer Delgado to wait outside.": addition for a person who is already there, with a person key literally named "who they are here".
 - "Go out to the truck.": addition for Frank with person key "who".
 - "Search Josephine's files on my laptop.": addition for "laptop", which the player named (player_named_creation), while the prose says she does not have it.

CHANGE:
1. The request's explanation of `person` (draft_request.py) is ambiguous: the model uses "who they are here" as a field name. Replace it with exactly: Required for a character only: an object with two fields, "part" (who they are here) and "motivation" (what they want). At most 200 characters each.
2. The parser ignores unknown keys inside an addition and inside its person object, and ignores a person object on a non-character (it still refuses a character with no person part and motivation).
3. A bad addition never fails a turn. When, after the one repair (or when no repair is available), every remaining refusal of a piece is about additions (any code whose field starts with "additions"), drop those additions, together with any change or commitment that refers to a dropped ref, and judge the rest again with no further draft call: the draft's prose and its other changes are published. A thing the player only named is still never created. Refusals about anything else behave as today. Record which additions were dropped and why on the piece record.
RESULT, proven by tests in the new file tests/test_draft_bad_additions.py that feed the three recorded raw replies (both draft and repair) through run_draft_line from the matching story state (a 1A start is enough) with a fake model: each publishes the prose, not a fallback line; no laptop entity is created; Officer Delgado and Frank are not duplicated. Required test names: test_extra_person_keys_are_ignored, test_a_bad_addition_is_dropped_and_the_turn_is_published, test_a_player_named_thing_is_still_not_created, test_a_non_addition_refusal_still_fails_the_piece. Add its shard_durations row. Also update old tests that pin "a bad addition fails the piece"; do not weaken tests of anything else.

''' + REFREEZE_SPEC + r'''
Edit only: storygame/runtime/draft_*.py (not draft_web.py or draft_live.py), tests/ (except the two named above), .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/stg-play.json.
'''
CHECK = r'''grep -q 'an object with two fields' storygame/runtime/draft_request.py || { echo "the person explanation was not replaced"; exit 1; }
[ -z "$(git status --porcelain -- storygame/web_demo.py frontend data/stories tests/test_draft_web.py tests/test_draft_live.py)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN
write("stg-play", manifest("stg-play", SPEC, CHECK,
      r"^storygame/runtime/draft_[a-z_]+\.py$|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "A mis-filled addition no longer fails the turn", [
          "test_extra_person_keys_are_ignored", "test_a_bad_addition_is_dropped_and_the_turn_is_published",
          "test_a_player_named_thing_is_still_not_created", "test_a_non_addition_refusal_still_fails_the_piece"], timeout=3600))
