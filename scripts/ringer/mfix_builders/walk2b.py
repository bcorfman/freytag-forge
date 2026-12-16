from common import *

SPEC = r'''TASK WALK-INSERT-B (no real model or network call). Finish an earlier attempt. FIRST apply it: git apply /home/bcorfman/dev/ringer-work/walk-insert-b/base.patch
The patch (1) drops a place change into a thing that cannot hold anything instead of failing the turn, and (2) also asks the one missing-move repair when attempt.about names a reachable place. It passed its tests but the mutation gate left 16 lines uncaught, listed in /home/bcorfman/dev/ringer-work/walk-insert-b/survivors.txt. Kill each with a behaviour test (tests/test_draft_insert_and_go.py), or SIMPLIFY the code so the line is not needed (preferred when a condition cannot change behaviour, and for the place-name matching in draft_repair.py: use the existing place-name binding plus one small helper for the possessive, not four compared strings). An exemption only with a true reason. Do not change any text the first draft request sends. Keep the rules: a dropped or repaired move never fails a turn.
Edit only: storygame/runtime/draft_*.py, tests/, scripts/mutation_exemptions/walk-insert-b.json.
'''
CHECK = r'''[ -z "$(git status --porcelain -- data/stories .plans storygame/web_demo.py frontend)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_SAME
write("walk-insert-b", manifest("walk-insert-b", SPEC, CHECK, r"^storygame/runtime/draft_[a-z_]+\.py$|^tests/",
      "Every new line of the insert and destination fix is tested", [
          "test_putting_the_card_in_the_laptop_still_reveals_the_files", "test_a_dropped_insert_leaves_the_card_where_it_was",
          "test_an_out_of_reach_place_change_is_still_refused", "test_going_to_a_named_place_without_a_move_is_repaired",
          "test_looking_about_the_current_place_needs_no_repair"], timeout=3000, n=16))
