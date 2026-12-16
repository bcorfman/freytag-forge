from common import *

# Follow-up: the reply-check work passed its tests but the mutation gate found untested and dead lines.
START = "/home/bcorfman/dev/ringer-work/reply-check-fix/start.patch"
SPEC = r'''TASK REPLY-CHECK-FIX (no real model or network call). Earlier work on the reply check is saved as a patch. FIRST apply it, leaving it uncommitted:
  git apply --whitespace=nowarn ''' + START + r'''
It passes its tests but failed the mutation gate: new lines that no test would catch if broken. Fix exactly the following; change no other behaviour.

A. Delete duplicate and dead code:
 1. storygame/runtime/draft_judge.py judge_draft: the `if prepared.forced_discovery is not None:` block after _build_context repeats what _build_context already does (and overwrites it). Delete the block.
 2. draft_judge.py: _commit_without_discovery parses the same review reply a second time, so its `isinstance(outcome, DraftLineResult)` branch cannot happen. Simplify so the already-parsed context is committed without a second parse.
 3. storygame/runtime/draft_turn.py: the branch `if record.outcome == "committed" and any(item.code == "discovery_denied" ...)` is covered by _no_repair and would skip the missing-move repair. Delete it.
 4. draft_judge.py game_owned_discovery: drop the `command == verb or` operand (a bare "Read." is not a command); keep the five verbs and `startswith(f"{verb} ")`.
 5. draft_reply.py parse_review_reply: remove the unused fact_handles parameter and its `del` (update callers).

B. Add these tests to tests/test_draft_reply_check.py. Each asserts the real result, not only that nothing raised:
 - test_a_reviewer_no_or_uncertain_commits_without_the_discovery: for both verdicts, a claimed discovery that was not forced: the line is committed, the story text is published, no discovery is granted, and there are exactly 2 model calls (draft, review; no repair).
 - test_an_unreadable_review_still_runs_the_command: the same four results for a review reply that cannot be parsed; also assert the recorded review and discovery fields.
 - test_the_review_reply_parser_reads_old_and_new_forms: parse_review_reply on JSON and on bullet form; an old reply that also carries answers_command and conflicts loads; "null" becomes None; a reply without discovery_met is refused (both forms).
 - test_please_plug_the_card_is_granted_without_a_review: "Please plug the memory card into the laptop." with a claimed discovery and nothing forced is granted and no review request is made; a command that does not start with one of the verbs does get a review request.

C. .plans/new-game-plan/review-repro.py was also edited by the earlier work (it now reads variant-shaped story YAML). Keep that edit; do not loosen any check in it.

After your last edit run the mutation gate yourself and read its output until it prints no SURVIVED line:
  .venv/bin/python scripts/mutation_gate.py --base HEAD --paths $(git status --porcelain | awk '{print $NF}' | grep -E '^storygame/.*\.py$') --tests $(git status --porcelain | awk '{print $NF}' | grep -E '^tests/test_.*\.py$') --max-mutants 60
An exemption (scripts/mutation_exemptions/reply-check-fix.json) is only for a line whose breakage cannot change behaviour, with the reason. Do not say the self-check passed unless you saw it print "self-check passed"; it takes up to 18 minutes, so wait for it.
Edit only: what the patch already changed, tests/, and that exemption file.
'''
exec_src = open("check.py").read()
CHECK = eval(exec_src[exec_src.index("CHECK = ") + 8:exec_src.index("m = manifest(")], {"DRY_FROZEN": DRY_FROZEN})
m = manifest("reply-check-fix", SPEC, CHECK,
      r"^data/stories/continuity-initiative/|^storygame/runtime/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/new-game-plan/review-repro\.py$|^\.plans/qualification/coverage-ledger\.md$|^docs/retired-code\.md$",
      "The reply check only decides discoveries and loses no command; the KMS clue is found by looking", [
          "test_no_review_call_without_a_claimed_discovery", "test_the_review_request_has_no_story_facts",
          "test_a_denied_discovery_still_runs_the_command", "test_a_conflict_or_unanswered_verdict_from_the_reviewer_refuses_nothing",
          "test_the_opening_names_the_drawer_without_the_letters", "test_looking_at_the_drawer_shows_the_letters",
          "test_the_letters_are_not_offered_after_the_gap_or_the_card",
          "test_a_reviewer_no_or_uncertain_commits_without_the_discovery", "test_an_unreadable_review_still_runs_the_command",
          "test_the_review_reply_parser_reads_old_and_new_forms", "test_please_plug_the_card_is_granted_without_a_review"], timeout=3600, n=16)
m["tasks"][0]["check_timeout_s"] = 1800
write("reply-check-fix", m)
