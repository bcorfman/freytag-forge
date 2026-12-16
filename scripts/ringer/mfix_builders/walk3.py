from common import *

# Blockers from the replay's 2B and 3B (.plans/new-game-plan/walk-2-from-opening.md).
SPEC = r'''TASK WALK-EARN (no real model or network call). Recorded drafts and reviews are in .plans/new-game-plan/walk-1-ledger.jsonl.

FIX 1 (story): three discovery conditions (`earn_when`) ask for something the reply cannot show, so the reviewer says "not met" for the right command and a key choice never lands. In scene 2B, the two conditions ending "after reading $player's own file": remove that ending (the storylet's `when: player_file_read: true` already enforces it; confirm it does). In scene 3B, the condition ending "and learns he abandons $executive": remove that ending. Change nothing else in the story. Edit through the story CLI, then `.venv/bin/python -m storygame.runtime.entry_snapshots write`.

FIX 2 (engine): a reply whose ONLY remaining fault is an unearned discovery must be shown to the player, without the discovery, never answered "That did not work". Real case, 2B: the player types "Tell Brandon to leave his name in the record."; the first draft is refused name_not_available; the one repair is used; the repaired draft is fine except the reviewer denies the discovery; the turn fails. New rule: the one repair is still asked for as today (it gives the draft a chance to earn the discovery); when no further repair can be asked (repair already used on this line, the repaired reply is judged, the repeated-claim shortcut `_repeated_denied_discovery`, or the line's model-call limit) and the only refusals left on the reply being judged are discovery_denied / discovery_denied_before, commit that reply exactly as if it had claimed no discovery (no extra model call; nothing of the discovery is granted or delivered; the record still shows the denial). Any other refusal (a counted reviewer conflict, changes mismatch, not answered, a bad name, a refused move) keeps today's behaviour.

''' + REFREEZE_SPEC + r'''
Required tests in the new file tests/test_draft_denied_discovery.py: test_a_denied_discovery_after_a_repair_publishes_without_it, test_a_repeated_denied_claim_publishes_without_it, test_a_denied_discovery_still_gets_its_one_repair, test_a_denied_discovery_with_a_counted_conflict_is_still_refused, test_no_condition_asks_for_what_the_reply_cannot_show. Add its shard_durations row. Update old tests that pin the replaced behaviour.
Edit only: data/stories/continuity-initiative (through the CLI and generated files), storygame/runtime/draft_*.py, tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/walk-earn.json.
'''
CHECK = r'''if grep -rn --include='*.yaml' -E "earn_when:.*(after reading|and learns he abandons)" data/stories/continuity-initiative/source; then echo "a condition above still carries the clause"; exit 1; fi
[ -z "$(git status --porcelain -- frontend storygame/web_demo.py)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN
write("walk-earn", manifest("walk-earn", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/draft_[a-z_]+\.py$|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "An unearned discovery never fails a turn; two scene choices can be made", [
          "test_a_denied_discovery_after_a_repair_publishes_without_it", "test_a_repeated_denied_claim_publishes_without_it",
          "test_a_denied_discovery_still_gets_its_one_repair", "test_a_denied_discovery_with_a_counted_conflict_is_still_refused",
          "test_no_condition_asks_for_what_the_reply_cannot_show"], timeout=3600, n=16))
