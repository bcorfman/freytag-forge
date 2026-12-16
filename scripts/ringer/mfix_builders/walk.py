from common import *

# Blockers from the first whole-game walk (.plans/new-game-plan/walk-1-*). Three runs side by side, disjoint files.
GROUP = r'''TASK WALK-GROUP (no real model or network call). Other runs edit storygame/runtime/draft_reply.py, draft_turn.py, draft_repair.py, draft_records.py, the term checks and data/stories: do not touch those.

BUG: a draft reply that moves the player and then their companion to the same place is refused out_of_reach on the companion's change, so the player cannot go anywhere with company. Reproduce: state_from_snapshot of the 3C entry (storygame/runtime/entry_snapshots.py; Michelle is Kristin's companion in broadcast_chamber), run_draft_line with a fake model whose draft is {"prose":"...","attempt":{"about":["executive office"],"relocates":["Kristin","Michelle"]},"clarify":[],"additions":[],"changes":[{"op":"place","thing":"Kristin","to":"executive office","by":"Kristin"},{"op":"place","thing":"Michelle","to":"executive office","by":"Kristin"}],"commitments":[],"discovery":null} -> rejected out_of_reach changes.1. The same two changes with Michelle first commit; so does Kristin alone. The 3A entry with Brandon and "medical level" fails the same way.
FIX: a place change for a companion who already arrived at that same destination because they went along with an earlier change of the same reply is accepted and changes nothing more. A companion sent somewhere ELSE, or a non-companion who is out of reach, is refused as today. Story-agnostic.
Required tests in the new file tests/test_draft_group_move.py: test_moving_the_player_then_the_companion_commits, test_moving_the_companion_then_the_player_still_commits, test_a_companion_sent_elsewhere_after_the_player_leaves_is_still_refused, test_an_absent_person_still_cannot_be_moved. Add its shard_durations row.
Edit only: storygame/runtime/draft_changes.py, packages/worldkeeper (only if the fix belongs there), tests/, scripts/mutation_exemptions/walk-group.json.
'''
DROP = r'''TASK WALK-DROP (no real model or network call). Other runs edit storygame/runtime/draft_changes.py and data/stories: do not touch those. Do not change any text the FIRST draft request sends. The real replies are in .plans/new-game-plan/walk-1-ledger.jsonl.

FIX 1: a `state` change must never fail a turn. Today a reply such as {"op":"state","thing":"cooling water pressure","value":"failing"}, {"op":"state","thing":"gate keypad","value":"in use"}, {"op":"state","thing":"national broadcast","value":"active"} or {"op":"state","thing":"detention captives","value":"free"} is refused (name_not_available / undeclared_state / bad_value on that change), repaired with "show the player look for it and not find it", and often ends in "That did not work". New rule: a state change whose thing is not a thing in the world, or whose value that thing does not declare, is DROPPED (before the reviewer sees the changes, recorded on the turn record so it can be read later), and the rest of the reply is handled as if it had never been listed: no repair is asked for it and it creates nothing. A valid state change, and every place or damage change, behaves exactly as today.
FIX 2: the unavailable-knowledge term check must not block a phrase that the request itself shows as world text. Real case: scene 3A, the wrist tags' description says "the same transfer date, already past", while "already past" is a blocked term of an unearned scene 2C claim, so any reply that describes the tags is refused narration_known_term_leak and "That did not work" follows. A blocked term that appears in the text of the THINGS or PLACES entries of that turn's request is not blocked on that turn. Text listed as not yet known never licenses anything. When the check does refuse, the ONE repair must say which words to leave out (Do not write "<words>".); those words are already in the model's own draft.
Required tests in the new file tests/test_draft_dropped_state.py: test_a_state_change_on_an_unknown_name_is_dropped, test_an_undeclared_state_value_is_dropped, test_a_dropped_state_change_needs_no_repair_call, test_a_valid_state_change_still_applies, test_a_blocked_phrase_shown_in_things_is_allowed, test_a_blocked_phrase_not_in_the_request_is_still_refused, test_the_repair_names_the_blocked_words. Add its shard_durations row. Update old tests that pin the replaced behaviour.
Edit only: storygame/runtime/draft_*.py except draft_changes.py (unless the drop can only live there, then say so), storygame/runtime/narration_safety.py, tests/ (not tests/test_draft_group_move.py), scripts/mutation_exemptions/walk-drop.json.
'''
GAUGE = r'''TASK WALK-GAUGE (no model or network call). Another run edits storygame: do not touch it.
In scene 2A the story tells the player to "read the gauge" at the cooling manifold, but no gauge is a thing in the world, so "Read the pressure gauge." is answered as a search that finds nothing. Declare a thing for it through the story CLI: name "pressure gauge", placed at the cooling manifold (or, if the manifold is not a thing, in the same place the manifold text puts it), fixed (it cannot be picked up), present from the scene's start in 2A, with a one-line description: a dial on the return line of the cooling manifold. No alias that collides with another thing. Run `.venv/bin/python -m storygame.runtime.entry_snapshots write`. Check the other scenes' spoken lines for a thing a speaker tells the player to use that is not declared, and list them in your final message; do not add them.
Required test in the new file tests/test_2a_gauge.py: test_the_pressure_gauge_is_in_scene_2a. Add its shard_durations row.

''' + REFREEZE_SPEC + r'''
Edit only: data/stories/continuity-initiative (through the CLI and generated files), tests/ (not the other runs' new files), .plans/new-game-plan/step4-run (re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/walk-gauge.json.
'''
CODE_CHECK = r'''[ -z "$(git status --porcelain -- data/stories .plans storygame/web_demo.py frontend)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_SAME
GAUGE_CHECK = r'''grep -rqi --include='*.yaml' 'pressure gauge' data/stories/continuity-initiative/source || { echo "no pressure gauge in the story source"; exit 1; }
[ -z "$(git status --porcelain -- storygame frontend)" ] || { echo "code changed in a story-only task"; exit 1; }
''' + DRY_FROZEN
write("walk-group", manifest("walk-group", GROUP, CODE_CHECK, r"^storygame/runtime/draft_changes\.py$|^packages/worldkeeper/|^tests/",
      "The player can move with a companion", ["test_moving_the_player_then_the_companion_commits",
      "test_moving_the_companion_then_the_player_still_commits", "test_a_companion_sent_elsewhere_after_the_player_leaves_is_still_refused",
      "test_an_absent_person_still_cannot_be_moved"], timeout=3000, n=5))
write("walk-drop", manifest("walk-drop", DROP, CODE_CHECK, r"^storygame/runtime/(draft_[a-z_]+|narration_safety)\.py$|^tests/",
      "A bad state change never fails a turn; a shown phrase is not blocked", ["test_a_state_change_on_an_unknown_name_is_dropped",
      "test_an_undeclared_state_value_is_dropped", "test_a_dropped_state_change_needs_no_repair_call", "test_a_valid_state_change_still_applies",
      "test_a_blocked_phrase_shown_in_things_is_allowed", "test_a_blocked_phrase_not_in_the_request_is_still_refused",
      "test_the_repair_names_the_blocked_words"], timeout=3600, n=6))
write("walk-gauge", manifest("walk-gauge", GAUGE, GAUGE_CHECK,
      r"^data/stories/continuity-initiative/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "Scene 2A has the gauge its speaker names", ["test_the_pressure_gauge_is_in_scene_2a"], timeout=3000, n=5))
