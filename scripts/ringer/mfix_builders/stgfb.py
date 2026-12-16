from common import *

SPEC = r'''TASK STG-MOVE-B (no real model or network call). Finish an earlier attempt. FIRST apply it: git apply /home/bcorfman/dev/ringer-work/stg-move-b/base.patch   Another Ringer run edits data/stories and the frozen step4 request files: do not touch data/stories or .plans, and do not change any text the first draft request sends.

The patch adds one repair when a draft lists the player character in attempt.relocates but no change moves them. Its rule: IT NEVER FAILS A TURN. Do two things.
1. Prove and, if needed, fix that rule for a repair that goes wrong: when the only reason for the repair was the missing move and the repaired reply is not usable (bad JSON, refused by the engine, rejected by the reviewer) or the repair call raises a transport error, the FIRST draft is published exactly as it would have been without this feature (its prose, records and changes), never the "That did not work" fallback. Required tests: test_an_unusable_repair_of_a_missing_move_publishes_the_first_draft, test_a_failed_repair_call_publishes_the_first_draft, test_a_rejected_repair_of_a_missing_move_publishes_the_first_draft.
2. The mutation gate reported these uncaught breakages; kill each with a behaviour test in tests/test_draft_missing_move.py, or simplify the code so the line is not needed (preferred when a condition cannot change behaviour); an exemption only with a true reason:
  draft_repair.py:166 drop-operand isinstance(name, str)
  draft_turn.py:370 condition-false / drop-operand / negate-condition of `repair_used and missing_player_move` (think of a compound command whose earlier piece already used the line's repair)
  draft_turn.py:371 return-none
  draft_turn.py:373 condition-true of missing_player_move (the call-limit path)
Edit only: storygame/runtime/draft_*.py, tests/, scripts/mutation_exemptions/stg-move-b.json.
'''
CHECK = r'''[ -z "$(git status --porcelain -- data/stories .plans storygame/web_demo.py frontend)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_SAME
write("stg-move-b", manifest("stg-move-b", SPEC, CHECK, r"^storygame/runtime/draft_[a-z_]+\.py$|^tests/",
      "The missing-move repair never fails a turn and every new line is tested", [
          "test_a_listed_but_missing_move_is_repaired", "test_an_unrepaired_missing_move_still_publishes",
          "test_relocating_only_a_thing_needs_no_repair", "test_the_laptop_can_be_fetched_from_the_truck",
          "test_an_unusable_repair_of_a_missing_move_publishes_the_first_draft",
          "test_a_failed_repair_call_publishes_the_first_draft",
          "test_a_rejected_repair_of_a_missing_move_publishes_the_first_draft"], timeout=3000))
