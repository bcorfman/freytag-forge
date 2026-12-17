from common import *

# Owner, 2026-12-16: Opus's reply-check change, and a subtle KMS clue found only by investigating.
SPEC = r'''TASK REPLY-CHECK-AND-CLUE (no real model or network call). Reproduce first: .venv/bin/python .plans/new-game-plan/review-repro.py.

A. The reply check (the reviewer call) decides ONE thing: whether the claimed discovery was earned. Real data: of 44 refused replies about 32 were wrong, mostly because it was shown past story events as current facts ("The workstation drawer has been opened" refused "Close the drawer").
 - Call the reviewer only when a discovery is claimed (and not already granted by the game, see forced_discovery). Remove every other review trigger.
 - The review request carries the command, the reply, the condition(s) and the scene, and asks only discovery_met. Remove its facts, conflicts, changes_match and answers_command (instructions, reply format, request fields). Extra keys in a review reply are ignored.
 - "no" or "uncertain": commit the FIRST reply without the discovery (the existing _commit_without_discovery path); no repair, never a lost command. An unreadable review reply keeps today's handling unless that loses the command, in which case treat it as "uncertain".
 - Remove the reviewer-caused repair lines and refusal codes that can no longer happen (draft_repair.py, draft_turn.py _repair_problems). Old saved logs must still load: keep their record fields optional.
 - KEEP forced_discovery (plugging in or reading the card at the laptop) and its command verbs exactly as they are; its tests must still pass. Keep the deterministic checks and the missing-move and boarding rules as they are.

B. A drawer clue the player finds only by investigating (story text is fixed; use these sentences exactly, through the story CLI, `$player` variables as written here):
 - scene 1A entry: the drawer is mentioned in passing. Change "A mug sits on the workstation beside a stack of manuscript pages." to "A mug sits on the workstation, above its one shallow drawer, beside a stack of manuscript pages."
 - the workstation discovery (sl_1a_g r1) text gets one more sentence at its end: "Something has been scratched into the drawer front, beside the handle."
 - a NEW discovery in 1A, earned by looking closely at, examining or checking the drawer before its gap has been pointed out and before the card is recovered, with text exactly: "Three letters are scratched beside the handle, small enough to miss: KMS. The cuts are pale and new. They are $player's initials, and $player did not make them." It must not be offered once drawer_gap_pointed_out or key_evidence_recovered is true, and must not collide with the existing examine-the-drawer realization (which applies after the gap is pointed out). Declare whatever fact it commits. No timed beat shows the letters; do not change the officer beat.

''' + REFREEZE_SPEC + r'''
Required tests in the new file tests/test_draft_reply_check.py (add its shard_durations row): test_no_review_call_without_a_claimed_discovery, test_the_review_request_has_no_story_facts, test_a_denied_discovery_still_runs_the_command, test_a_conflict_or_unanswered_verdict_from_the_reviewer_refuses_nothing, test_the_opening_names_the_drawer_without_the_letters, test_looking_at_the_drawer_shows_the_letters, test_the_letters_are_not_offered_after_the_gap_or_the_card. Update or delete old tests that pin the removed review behaviour (tests/test_draft_review.py, tests/test_draft_denied_discovery.py, tests/fixtures/draft_turn/cases.json and others); delete a test only when the behaviour it pins is gone.
Edit only: storygame/runtime/ (not seating.py), data/stories/continuity-initiative (through the CLI and generated files), tests/, .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), docs/retired-code.md (one entry for the removed review fields), scripts/mutation_exemptions/reply-check.json.
'''
CHECK = r'''$PY .plans/new-game-plan/review-repro.py > $W/out/review.log 2>&1 || { grep '^FAIL' $W/out/review.log | cut -c1-200; exit 1; }
[ -z "$(git status --porcelain -- frontend storygame/web_demo.py storygame/runtime/seating.py packages)" ] || { echo "files outside this task changed"; exit 1; }
grep -q 'def test_plugging_the_card_in_reads_it_whatever_the_reviewer_says' tests/test_draft_vehicle_seat.py
timeout 700 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_vehicle_seat.py tests/test_cloudflare_transport.py tests/test_journey_prefix_equivalence.py tests/story_source/test_cli_edit_addresses.py > $W/out/old.log 2>&1 || { tail -30 $W/out/old.log; exit 1; }
''' + DRY_FROZEN
m = manifest("reply-check", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$|^docs/retired-code\.md$",
      "The reply check only decides discoveries and loses no command; the KMS clue is found by looking", [
          "test_no_review_call_without_a_claimed_discovery", "test_the_review_request_has_no_story_facts",
          "test_a_denied_discovery_still_runs_the_command", "test_a_conflict_or_unanswered_verdict_from_the_reviewer_refuses_nothing",
          "test_the_opening_names_the_drawer_without_the_letters", "test_looking_at_the_drawer_shows_the_letters",
          "test_the_letters_are_not_offered_after_the_gap_or_the_card"], timeout=4500, n=16)
m["tasks"][0]["check_timeout_s"] = 1800
write("reply-check", m)
