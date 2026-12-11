# Nudge line edits agreed with the owner, not yet applied

Apply with `.venv/bin/python -m storygame.story_cli --story continuity-initiative set "delivery:<fact_id>.nudge_text" '"<YAML string>"'` after the 1C beat build patch lands (the build also edits 2A, 2B, 2C, 3A, 3C). Then run `python -m storygame.runtime.entry_snapshots write`.

Already applied to the main checkout (snapshots not yet regenerated):
- 1B transport_route_identified, theorist_identified, missing_may_be_alive, park_pursuit_resolved
- 1C facility_proof

Dropped with the 1C rewrite: every 1C line tied to the shaft and numbers (processing_numbers_copied, captives_confirmed_alive, service_level_access_known are being rewritten in the build spec).

Agreed, waiting to apply:
- 2A restricted_corridor_access: "The supervisor stands with the work order crumpled in one fist, waiting. He doesn't want an explanation. He wants someone to read his gauges and trace his lines until she can tell him exactly what is failing."
- 2A supervisor_convinced: KEEP the existing line unchanged ("The supervisor is still weighing $player's story. She suspects a clear diagnosis of the cooling fault would settle it.")
- 2A inspection_console_used: "The inspection console is still lit with its water-pressure, ventilation, door and lighting readouts. Nobody has touched it."
- 2A executive_observing_infiltrators, cover_suspected, inspection_window_missed, supervisor_escorting: owner agreed to leave WITHOUT a nudge (they are consequences).
- 2B secret_system_evidence: "The archive terminal is still open, its cursor waiting. $player's own file is the quickest one to pull."
- 2B player_was_bait: "$player's file doesn't say taken, or missing. It says RETAINED."
- 2B theorist_secret_system_role_known: "The $author_record.noun just below her file lists $theorist as its author. He hasn't said a word about it."
- 2B theorist_claimed_reform_motive: "$theorist built part of the machine that took $friend, and he has walked beside $player through all of it without a word. $player's hands shake with rage at $theorist's seeming betrayal, and she feels like she can barely contain her anger."
- 2B friend_resistance_known: "The maintenance line is signed with the name only $player uses for $friend. It is either her, or someone who wants $player to believe so."
- 2B theorist_name_kept: "$theorist asked to delete his name from the $author_record.noun before they copy the files. It is still there." (pairs with theorist_name_erased; both show together)
- 2B theorist_name_erased: "He is watching her face, waiting for an answer." (follows theorist_name_kept)
- 2B friend_reply_received: "The cursor on the maintenance line is still blinking, waiting on her reply."
- 2C purge_clock_started: "$executive's tablet chimes mid-sentence. She reads it, and her face changes."
- 2C combined_broadcast_rescue_plan_known: KEEP the existing line unchanged (owner: "keep the original"; it contains "wonders").
- 2C committed_to_rescue: "The transfer carts are still loaded with captives. A single cart might be freed before anyone notices."
- 2C committed_to_transmit: "The broadcast uplink has one outbound channel. The copied files could go out through it."
- 2C evidence_ready_to_transmit: "The copied $secret_system files are in $player's hands, ready to send."
- 2C executive_office_required_for_broadcast: "$friend's route crosses the command level, and she wouldn't take a risk like that without a purpose."
- 2C DONE (6 of 6): purge_clock_started, combined_broadcast_rescue_plan_known (keep original), committed_to_transmit, committed_to_rescue, evidence_ready_to_transmit, executive_office_required_for_broadcast.
- 3A friend_reached: "$friend's voice carries from the holding blocks over a $secret_channel.noun. She can't be far."
- 3A override_codes delivery (fallback "The senior official $antagonist.first framed gives $player one-use authorization..."): "The senior official waits among the government prisoners, and he seems to know what the gate panel is for." (owner's wording)
- 3A SETUP LINE: APPLIED 2026-12-09 to variant:sl_3a_a/r1.text and r2.text (owner: "implement it"); fmt --check and names --check clean; entry snapshots not yet regenerated. The T4 spec for the 3A reunion texts must build on this text. Wording: sentence "The block is ready to rise, she says, and it will move on $player's word once there is a way out." Goes into BOTH r1 (after "turns back to her secret messages.") and r2 (after "...without exposing the other sites."), before she points toward the medical level. Reason: the uprising delivery has $player "give the signal" with no earlier mention of a signal.
- 3A detention_uprising_started nudge: AGREED (owner "keep it", 2026-12-09): "Prisoners are gathering at the checkpoints, and $friend is holding the stolen radio out to $player." (variable form: $secret_channel.noun = "stolen radio")
- 3A setup sentence REWORD APPLIED 2026-12-09 (owner: "yes, use that wording"): "The prisoners here are ready to move, she says, and they will go on $player's word once there is a way out." in r1 and r2; replaces "The block is ready to rise". fmt/names checks clean; snapshots not yet regenerated.
- 3B relay_open: "The access panel past the broadcast controls has fresh tool marks. $player speculates that maybe $theorist could get it open." (owner's wording for the second sentence)
- 3B human_security_control: "The cameras follow $player's every move. The inspection console could give them something else to chase."
- 3B antagonist_abandoned_executive: "The executive screen still shows a remote channel marked $antagonist.first, and a message is waiting on it."
- 3B theorist_confession_available: "$antagonist.first will call the evidence fabricated. Only $theorist can say otherwise." (replaces the whole line; drops the invented "voice channel marked $theorist")
- STORY GAP (3B, found 2026-12-09): "$theorist's voice channel" appears only in theorist_confession_available cue_text (3B.yaml:142) and the storylet earn_when (3B.yaml:513); no catalog entry, not in the outline. Owner: "makes no sense at all". Cue and earn_when need rewriting (confession is sent from the relay chamber). Add to the story-gap list; not yet fixed.
- 3B detention_locations_secured: "The marked site list still lies beside $executive's controls, with the detention locations $friend needs for her broadcast."
- 3B DONE (5 of 5): relay_open, human_security_control, antagonist_abandoned_executive, theorist_confession_available, detention_locations_secured.
- 3C truth_no_longer_containable: "$antagonist.first is still calling $friend a terrorist on the live broadcast, and nobody has challenged him. $player feels her anger at a breaking point." (owner wrote "Kristin"; stored as $player per the catalog-variable rule)
- 3C evacuation_route_open: "Water is rising around the drainage pump controls, and the pumps still have no power."
- 3C national_network_fragmenting: "Reports from other detention sites keep reaching the broadcast chamber, and the queue is growing."
- 3C phase_two_conflict_plan_known: "One $secret_system file in the archive copies is still unopened." (replaces the whole line; owner rejected "a recovered document" as unintroduced)
- STORY GAP (3C, found 2026-12-09): the "partially recovered $secret_system file" (3C.yaml:90, 156-162, 734-797, 957) is not a declared item, not in the catalog, and no scene says who recovered it or where it is. Its only link is the sl_3c storylet condition "copies of the portable archive have been distributed". cue_text and fallback_text still say "A recovered document" and the earn_when says "opens the recovered $secret_system file". Needs the file declared as a thing placed with the archive copies and the cue/fallback reworded. Add to the story-gap list; not yet fixed.
- 3C executive_captured: "$executive is heading for the door with the $evidence_backup.noun in her hands, and the prisoner locations are on it!" (owner meant: keep the second half and end with "!"; I recommended this longer version over the one-sentence version; owner CONFIRMED 2026-12-09)
- 3C community_rescue_efforts_begun: "Families of the missing are calling the broadcast chamber for word, and $player has news of the captives."
- 3C DONE (6 of 6). Line review finished 2026-12-09 for 1B, 2A, 2B, 2C, 3A, 3B, 3C (1C lines tied to the old beat come from the build). executive_captured longer line confirmed by owner.
- 3B voice-channel gap fix PROPOSED 2026-12-09, awaiting owner OK: theorist_confession_available cue_text -> "$theorist is in the relay chamber, and the broadcast controls can still reach him."; sl_3b_c earn_when (3B.yaml:513) -> "asks or tells $theorist to send a confession"; remove the nine voice-channel phrases from 3B.match.yaml (506-514) with `story_cli drop`.
- T2 DONE 2026-12-09 (applied directly via the CLI; script in scratchpad apply_t2.py).
- 3B voice-channel gap fix APPLIED 2026-12-09 (owner approved the cue wording; earn_when and matcher change were in the same proposal): cue_text "$theorist stands at the relay access panel, hesitating, looking back at $player."; sl_3b_c/r1 earn_when "asks or tells $theorist to send a confession"; ten voice-channel phrases removed from k_sl_3b_c_r1.action_evidence group 0. The old nudge_text (3B.yaml:143) still says "voice channel" until the agreed nudge line is applied.
- 3C recovered-file gap fix APPROVED 2026-12-09 by owner (apply in T4): new item "$secret_system program file" (alias file, parent copied_secret_system_files, text "among the archive copies", not hidden); cue_text "One $secret_system file in the archive copies has not been opened yet."; fallback_text "One $secret_system file in the archive copies remains unopened."; earn_when "opens the $secret_system file in the archive copies"; fact phase_two_conflict_plan_known purpose "The $secret_system file in the archive copies states Phase Two was designed to provoke conflict among those who remained."; revealed texts "A recovered $secret_system file" / "A partially recovered $secret_system file" -> "The $secret_system file from the archive copies" (rest of each text unchanged); nudge as already agreed. Owner removed the remote-channel clause from cue and fallback.
