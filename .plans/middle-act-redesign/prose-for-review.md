# Review packet: middle act (2A to 3C), authored prose and structure

Names are story variables ($player = Kristin, $friend = Michelle, $theorist = Brandon, $executive = Rebecca, $antagonist = the Director). `when` shows the facts a line needs.


# Scene 2A  turns={'min': 7, 'nudge': 8, 'handoff': 11}

**Situation.** The facility gate at night. A shift supervisor has come out to meet two unscheduled inspectors. The facility's strained cooling-water and ventilation systems are the only pretext for the visit, and the fault is real.

**Entry.** They spent the night in $theorist's hideout arguing out how to get through this gate. What they have is two hi-vis jackets, a work order for a cooling-water fault that $theorist printed, and no badges. $player and $theorist stand at the facility gate while a shift supervisor walks out to meet them, reading the work order with a frown. "Nobody scheduled you," he says. "If there is a fault, show me. The cooling manifold is just inside the gate." Down the fence, a county pump tech works alone at a shed with his earbuds in, a badge swinging on his lanyard. $theorist murmurs, "This is your field, $player. Be precise."

- Entry addition (if ['possible_friend_reached']): $player's wrist is bare where her watch used to be. Somewhere past this gate is the hooded woman who has it.
- Entry addition (if ['service_level_access_known']): $theorist knows the service approach. If they get past this man, he can take them around the second checkpoint.
- Entry addition (if ['withdrawal_spotted']): The supervisor taps his tablet. "And security wants every unscheduled visitor logged tonight. Somebody was hiding behind the water pallets at the freight terminal during a transfer."

## Beats
- supervisor_impatience_2a @turn 3 when={'inspection_window_missed': False, 'restricted_corridor_access': False} sets={'supervisor_impatient': True}: The needle on the pressure gauge drops another notch. The shift supervisor watches it, then $player.
- inspection_window_2a @turn 5 when=None sets={'inspection_window_missed': True}: The shift supervisor's patience ends. He escorts $player and $theorist in to watch the inspection. The supervisor checks his watch again.
- inspection_nudge_2a @turn 6 when={'inspection_window_missed': True, 'restricted_corridor_access': False} sets={'supervisor_escorting': True}: The shift supervisor stays close. He tells $player to prove what is wrong with the cooling water.
- inspection_recovery_2a @turn 7 when={'inspection_window_missed': True, 'supervisor_escorting': True, 'restricted_corridor_access': False} sets={'inspection_recovery_ready': True}: 

## Storylets

### SL-2A-B The Manifold Shows the Fault window 0/1/2 available_while={'inspection_window_missed': False}
- **r1** earn_when: feels the cooling lines, reads the gauge or traces the vent at the cooling manifold | when={'inspection_window_missed': False} | commits={'manifold_fault_found': True}
  $player feels the cooling lines, reads the gauge and traces the vent. The water pressure is falling on the return line, and the ventilation is hiding the drop. The shift supervisor says, "Well? What is failing, and what happens if nobody fixes it?"

### SL-2A-C The Supervisor Needs a Reason window 0/3/5 available_while={'manifold_fault_found': True}
- **r5** earn_when: diagnoses the cooling fault at the manifold and explains the pressure and ventilation problem to the shift supervisor | when={'manifold_fault_found': True} | commits={'supervisor_convinced': True, 'restricted_corridor_access': True, 'executive_observing_infiltrators': True, 'inspection_console_used': True, 'gate_talked_in': True}
  $player tells him what he has been trying to tell upstairs: the pressure is bleeding off the return line, and the vents are hiding it. He stares at her. "They bury it upstairs," he says. "Every time." He signs them in on his own name, and the restricted infrastructure corridors are open to them. $lines.console_limits_2a $lines.console_cannot_open_2a
- **r6** earn_when: gives a vague or overlong explanation of the cooling and ventilation faults to the shift supervisor | when={'manifold_fault_found': True} | commits={'restricted_corridor_access': True, 'executive_observing_infiltrators': True, 'inspection_console_used': True, 'cover_suspected': True, 'gate_talked_in': True}
  $player gives a vague account of the cooling-water pressure fault and the ventilation fault. $lines.logs_followup_2a He lets them enter the restricted infrastructure corridors under closer watch. $lines.console_limits_2a $lines.console_cannot_open_2a

### SL-2A-E The Badge Readers window 0/2/4 available_while={'inspection_window_missed': False}
- **r1** earn_when: looks closely at the badge reader or asks $theorist what the reader checks | when={'inspection_window_missed': False} | commits={'badge_craft_noted': True}
  The reader beside the gate blinks red at anyone it does not know. $theorist glances down the fence at the side gate's reader. "They only check three things," he says. "I know which three." He says it easily, and he does not say how he knows.

### SL-2A-F The Alarm Log window 0/2/4 available_while={'inspection_window_missed': False}
- **r1** earn_when: asks the shift supervisor how often the cooling alarm has fired, or what the alarm has been doing | when={'inspection_window_missed': False} | commits={'alarm_log_read': True}
  $player asks the supervisor how often the cooling alarm has fired. "Forty times in three weeks," he says, and holds his tablet a little tighter. "Every one closed from upstairs as a sensor fault. Nobody puts a name on it. If that pressure goes," he says, to nobody, "the pumps that keep the lower levels dry go with it."

### SL-2A-G The Return Line window 0/2/4 available_while={'inspection_window_missed': False, 'manifold_fault_found': True}
- **r1** earn_when: traces or follows the return line from the manifold | when={'inspection_window_missed': False, 'manifold_fault_found': True} | commits={'return_line_traced': True}
  $player follows the return line upstream, away from the manifold. It shares its feed with the pumps that keep the lower levels dry, and a heavy door across the corridor beyond holds water back. If the pressure fails, the pumps lose power first. She touches neither.

### SL-2A-H The Camera window 0/2/4 available_while={'inspection_window_missed': False, 'manifold_fault_found': True}
- **r1** earn_when: looks at or watches the security camera | when={'inspection_window_missed': False, 'manifold_fault_found': True} | commits={'camera_on_theorist_seen': True}
  The camera holds $theorist in its view. $theorist does not look up.

### SL-2A-D The Supervisor Takes Them In window 5/6/10 available_while={'inspection_window_missed': True}
- **r1** earn_when: None | when=None | commits={'restricted_corridor_access': True, 'executive_observing_infiltrators': True, 'inspection_console_used': True, 'cover_suspected': True, 'supervisor_escorting': True, 'inspection_recovery_ready': True}
  (no text; delivered by beat)

### SL-2A-I The Pump Tech's Badge window 0/2/5 available_while={'inspection_window_missed': False}
- **r1** earn_when: tells the pump tech the shift supervisor wants him somewhere else, or sends the pump tech away | when={'inspection_window_missed': False} | commits={'badge_taken': True}
  $player cups a hand to her mouth and calls down the fence that the shift supervisor wants the pump tech at pump three, now. He pulls out one earbud, takes in her hi-vis jacket, and believes her. He peels the lanyard over his head so it will not snag the fence, drops it on the dash of the county pickup, and jogs off into the dark. $player has the county badge in her fist before his footsteps fade.
- **r2** earn_when: asks the pump tech for a hand, or lifts the badge off him while he is busy | when={'inspection_window_missed': False} | commits={'badge_taken': True}
  $player walks up to the pump tech with the work order in her hand and asks him to read her the number stamped on the pump, because the light is bad and her eyes are tired. He is glad to help. He bends over the housing, and she lifts the lanyard over his head in one easy motion, the way a supply sergeant lifts a key from a hook. "Forty-one," he says, and never looks around.
- **r3** earn_when: hides the pump tech in the pump shed or the pickup, or knocks him out and hides him | when={'inspection_window_missed': False} | commits={'badge_taken': True, 'tech_knocked_out': True, 'tech_hidden': True}
  The pump tech has his back to her, bent over a pump. $player does not have time to be good at this. One hard blow behind his ear and he folds without a sound. She drags him by the jacket into the pump shed, shuts the door on his earbuds still playing, and lifts the badge from his neck. $theorist stands very still at the fence. "I didn't come here to hurt anyone," he says, and he does not look at her again until the badge is in the reader.
- **r4** earn_when: knocks out the pump tech and takes his badge | when={'inspection_window_missed': False} | commits={'badge_taken': True, 'tech_knocked_out': True, 'tech_left_in_open': True}
  One hard blow behind his ear and the pump tech drops beside the county pickup. There is no time to move him. $player takes the badge off his neck and does not look at his face. $theorist stares at the man on the ground. "I didn't come here to hurt anyone," he says, and it is not an argument. It is a note for later.

Incident i_2a_real_leak: reveal sl_2a_c, outcomes ['r5', 'r6'], recovery sl_2a_d, missed window inspection_window_2a

# Scene 2B  turns={'min': 8, 'nudge': 10, 'handoff': 15}

**Situation.** The facility's audit office at the end of the records archive: a glass-walled room with a steel case chained to the desk. An audit sweep is working down the aisles toward $player and $theorist.

**Entry.** $player and $theorist come through the cooling-service panel into the records archive just as the lights come up at the far end. An audit sweep has started. Voices and footsteps are working their way down the aisles toward them. At the end of the stacks, behind a glass wall, a steel case is chained to the audit desk, and a clerk sits beside it with a radio at her elbow. $theorist looks at the case and nowhere else. His fingers are already moving, tracing the motions that open that kind of lock.

- Entry addition (if ['cover_suspected']): The supervisor logged them at the gate, and the audit sweep has started early because of it. The voices are already close, working down the nearest aisle. $player and $theorist have barely a minute among the stacks.
- Entry addition (if ['withdrawal_spotted']): The report from the freight terminal reached the audit office before they did: two unscheduled visitors hid behind the water pallets during a transfer. The sweep is checking every unfamiliar face against it.

## Beats
- loop_voice_signed_2b @turn 1 when={'case_taken': True, 'loop_voice_heard': True} sets={'loop_voice_named': True}: The title on that order stays with $player. She has heard it at the end of every pass of the emergency statement, in the same calm voice.
- tech_found_open_2b @turn 1 when={'tech_left_in_open': True} sets={'tech_found': True}: A radio at the far end of the stacks crackles. "Pump tech down at the side gate, out cold. Badge missing. Check every badge in the building."
- tech_found_hidden_2b @turn 3 when={'tech_hidden': True} sets={'tech_found': True}: The radio at the far end crackles again. "We found the pump tech in his own shed. Out cold, badge missing. Check every badge in the building."
- audit_window_2b @turn 5 when=None sets={'audit_window_missed': True}: The audit sweep reaches the archive stacks. Footsteps are coming down the aisle. Footsteps are coming down the aisle.
- audit_nudge_2b @turn 6 when={'audit_window_missed': True, 'theorist_name_kept': False, 'theorist_name_erased': False} sets={'audit_reaches_stacks': True}: The shift supervisor is close to the archive stacks. Every word between $player and $theorist has to stay a whisper.
- audit_recovery_2b @turn 8 when={'audit_window_missed': True, 'audit_reaches_stacks': True, 'theorist_name_kept': False, 'theorist_name_erased': False} sets={'audit_recovery_ready': True}: 
- decision_case_2b @turn 2 when=None sets={'case_options_seen': True}: $player takes stock of the glass office. The clerk keeps one hand on her radio and answers it the moment it crackles, so a call on that radio would pull her away from the case. At the mouth of the aisle a cart of binders stands on a crooked wheel, and $theorist has not taken his eyes off it. Ahead of the supervisor a handheld reader sweeps each aisle end, chirping at any badge it does not know.

## Storylets

### SL-2B-A The Chained Case window 0/1/3 available_while={'audit_window_missed': False}
- **r1** earn_when: calls the audit clerk away on her radio, or tells her the supervisor wants her somewhere else | when={'audit_window_missed': False} | commits={'case_taken': True}
  $player ducks behind the shelving and drops her voice into the clipped, tired rasp of the shift supervisor. She calls down the aisle that the audit clerk is wanted at the far stacks, now. The clerk's radio answers with a burst of static. She looks at the case, then at the glass door, and goes. $theorist is at the desk before the door has finished swinging. His thumb finds a seam in the lock he drew himself and the chain falls open without a sound. $player lifts the case. $lines.photo_under_case_2b $lines.file_retained_2b
- **r2** earn_when: has $theorist tip over the binder cart, or knocks the cart of binders into the aisle | when={'audit_window_missed': False} | commits={'case_taken': True}
  $theorist has been looking at the binder cart the whole time. When $player nods, he hooks a foot under its crooked wheel and tips it. Two hundred pounds of binders hit the floor at the mouth of the aisle, and every head in the archive turns. The clerk is out of the glass office before the first binder stops sliding. $theorist's thumb is already in the seam of the lock he drew himself, and the chain drops. $player lifts the case. $lines.photo_under_case_2b $lines.file_retained_2b
- **r3** earn_when: has $theorist walk the county badge past the handheld reader to draw the clerk off | when={'audit_window_missed': False, 'badge_taken': True} | commits={'case_taken': True}
  $player puts the county badge in $theorist's hand. He walks it down the aisle past the sweep's handheld reader, slowly, the way a man walks who has every right to be there. The reader chirps red. The clerk is on her feet with one hand on her radio, watching it chase a badge it does not know down the stacks. By then $player has the chain off the post and the case in her arms. $lines.photo_under_case_2b $lines.file_retained_2b

### SL-2B-B The Plate window 0/5/7 available_while={'case_taken': True}
- **r4** earn_when: tells $theorist to leave his name on the brass plate | when={'case_taken': True} | commits={'theorist_name_kept': True, 'theorist_secret_system_role_known': True, 'theorist_claimed_reform_motive': True, 'secret_system_known': True, 'player_was_bait': True, 'friend_selected_for_resistance_influence': True, 'secret_system_evidence': True, 'archive_crisis_understood': True}
  The brass plate on the front of the case names $theorist.first $theorist.last as the system's architect, and the system is called $secret_system. Her photograph lies face up on the blotter where the case sat. $lines.theorist_writes_2b $lines.theorist_stops_2b $player tells him to leave the plate where it is. The case is hers now, and so is his name. $lines.note_from_runner_2b Only $player uses that name. $lines.note_window_2b
- **r5** earn_when: lets $theorist scrape his name off the brass plate | when={'case_taken': True} | commits={'theorist_name_erased': True, 'theorist_secret_system_role_known': True, 'theorist_claimed_reform_motive': True, 'secret_system_known': True, 'player_was_bait': True, 'friend_selected_for_resistance_influence': True, 'secret_system_evidence': True, 'archive_crisis_understood': True, 'evidence_gap_development_record': True}
  The brass plate on the front of the case names $theorist.first $theorist.last as the system's architect, and the system is called $secret_system. Her photograph lies face up on the blotter where the case sat. $lines.theorist_writes_2b $lines.theorist_stops_2b $player lets him scrape it off. $lines.plate_gap_2b $player carries the case with the bare steel facing her. $lines.note_from_runner_2b Only $player uses that name. $lines.note_window_2b

### SL-2B-C The Note window 4/6/7 available_while={'archive_crisis_understood': True}
- **r3** earn_when: writes one word back on the note, or answers the runner who brought it | when={'secret_system_evidence': True} | commits={'friend_resistance_known': True, 'friend_reply_received': True, 'archive_crisis_understood': True}
  $player writes one word on the back of the note and presses it into the runner's hand. Three aisles on, the runner leans in once more and says it low: $friend is alive, she is working inside the facility, and she will send a route.

### SL-2B-D The Sweep Reaches the Stacks window 5/6/10 available_while={'audit_window_missed': True}
- **r1** earn_when: None | when=None | commits={'theorist_name_kept': True, 'secret_system_known': True, 'player_was_bait': True, 'friend_selected_for_resistance_influence': True, 'theorist_secret_system_role_known': True, 'theorist_claimed_reform_motive': True, 'secret_system_evidence': True, 'friend_resistance_known': True, 'friend_reply_received': True, 'archive_crisis_understood': True, 'audit_recovery_ready': True, 'case_taken': True, 'sweep_let_them_walk': True}
  (no text; delivered by beat)

### SL-2B-E The Reader window 0/6/6 available_while={'audit_window_missed': False, 'badge_taken': True}
- **r1** earn_when: watches the three lights on the handheld reader as the badge passes it, or checks what the readers check | when={'audit_window_missed': False, 'badge_taken': True} | commits={'badge_checks_read': True}
  The handheld reader chirps three times as the county badge passes it, one light for each check: the same three $theorist said he knew at the gate.

Incident i_2b_audit: reveal sl_2b_b, outcomes ['r4', 'r5'], recovery sl_2b_d, missed window audit_window_2b

# Scene 2C  turns={'min': 8, 'nudge': 9, 'handoff': 16}

**Situation.** A command corridor on the command levels, closed at both ends by guards. Transfer orders for the captives are moving, and a maintenance network runs through the walls. Security activity is rising faster than $player can explain.

**Entry.** Guards close the command corridor at both ends, and behind them a line of transfer carts waits, captives strapped into every one. Then a woman in an executive's suit walks between them, unhurried, a tablet under her arm. She looks at $theorist first. "I wondered when you'd come back," says $executive.first $executive.last. "$antagonist.first means to kill everyone below us, my people too. Help me remove him, $theorist, and I will give you $friend." Her eyes drop to the $evidence_case.noun in $player's arms. "And that is what he is afraid of," she says. "I would like it on my desk. In return, the carts behind me stay exactly where they are."

- Entry addition (if ['tech_found']): $executive glances at her tablet. "Someone put a county technician on the ground at my fence tonight," she says, "and his badge opened my side gate. I have the number. Let us not make this a conversation about that."
- Entry addition (if ['sweep_let_them_walk']): $executive does not look surprised. "The sweep let you walk," she says. "$antagonist.first wanted you to reach me. Let us not waste it."

## Beats
- decision_case_2c @turn 2 when=None sets={'case_options_seen_2c': True}: $player holds the $evidence_case.noun against her chest, and $executive's eyes never leave it. The guard at the first cart has his hand on the latch. If she hands it over, the latch stays shut and the carts stay loaded where they are; the case will be on $executive's desk. If she refuses and keeps it, he pulls the latch and the carts roll. $theorist shifts the empty twin on his shoulder strap, a matching case he must have lifted from the audit desk, and watches her face. A swap would buy the carts and keep the real case. She has seconds to decide.
- carts_rolling_2c @turn 3 when={'case_kept': False, 'case_handed_over': False, 'case_swapped': False} sets={'carts_rolling_seen': True}: The guard at the first cart looks to $executive. His hand has not left the latch, and the carts will not wait for ever.
- purge_window_2c @turn 5 when=None sets={'purge_window_missed': True}: The purge alarm forces $player and $theorist out. Behind them the guard at the first cart pulls the latch, and the carts roll. A maintenance tech brushes past in the stairwell and drops a folded ticket that opens a way forward. The purge alarm forces $player and $theorist out.
- purge_nudge_2c @turn 6 when={'purge_window_missed': True, 'case_kept': False, 'case_handed_over': False, 'case_swapped': False} sets={'purge_alarm_active': True}: The purge alarm keeps sounding. The maintenance corridor is open, and the only way on is through it.
- purge_recovery_2c @turn 6 when={'purge_window_missed': True, 'purge_alarm_active': True} sets={'purge_recovery_ready': True}: 

## Storylets

### SL-2C-C $executive Hears Her Answer window 0/1/2 available_while={'purge_window_missed': False}
- **r1** earn_when: answers $executive's offer by speaking, bluffing, threatening, refusing, or staying silent | when={'purge_window_missed': False} | commits={'executive_offer_heard': True}
  $lines.executive_offer_2c Her tablet chimes. She reads it, and her face changes. $lines.purge_order_2c $theorist looks at $player, then says, "Yes." The guards stand down, and $executive turns back to $player. $lines.theorist_choice_2c
  - if ['theorist_name_kept']: $lines.executive_offer_2c Her tablet chimes. She reads it, and her face changes. $lines.purge_order_2c $theorist says, "Yes." He says it coldly and avoids $player's eyes. The guards stand down, and $executive turns back to $player. $lines.theorist_choice_2c
  - if ['theorist_name_erased']: $lines.executive_offer_2c Her tablet chimes. She reads it, and her face changes. $lines.purge_order_2c $theorist says, "Yes." He glances at $player as he says it. The guards stand down, and $executive turns back to $player. $lines.theorist_choice_2c

### SL-2C-D The Case Dilemma window 0/13/14 available_while={'executive_offer_heard': True}
- **r3** earn_when: tells $executive no and keeps the $evidence_case.noun, or refuses to hand it over | when={'executive_offer_heard': True} | commits={'case_kept': True, 'detention_sectors_sealed': True, 'carts_gone': True, 'executive_offer_active': True, 'antagonist_split_known': True, 'purge_clock_started': True, 'route_plan_ready': True, 'executive_office_required_for_broadcast': True, 'combined_broadcast_rescue_plan_known': True}
  $player tightens her arms around the $evidence_case.noun. "No." $executive's mouth thins. She lifts two fingers, and the guard at the first cart pulls the latch. The carts roll through the far doors one after another, loaded and strapped, and somewhere below them the detention sectors seal with a thud felt through the floor. $executive does not watch them go. She watches $player. $lines.route_ticket_2c $lines.office_plan_2c
- **r4** earn_when: hands the $evidence_case.noun to $executive, or gives her what she asked for | when={'executive_offer_heard': True} | commits={'case_handed_over': True, 'executive_offer_active': True, 'antagonist_split_known': True, 'purge_clock_started': True, 'route_plan_ready': True, 'executive_office_required_for_broadcast': True, 'combined_broadcast_rescue_plan_known': True}
  $player puts the $evidence_case.noun into $executive's hands. She weighs it, tips her head at the guard at the first cart, and the guard takes his hand off the latch. "They stay where they are," she says. "I do not waste what I hold." $theorist does not look at $player. $lines.route_ticket_2c $lines.office_plan_2c
- **r5** earn_when: swaps the decoy for the real $evidence_case.noun, or has $theorist give $executive the empty twin | when={'executive_offer_heard': True} | commits={'case_swapped': True, 'executive_expects_decoy': True, 'executive_offer_active': True, 'antagonist_split_known': True, 'purge_clock_started': True, 'route_plan_ready': True, 'executive_office_required_for_broadcast': True, 'combined_broadcast_rescue_plan_known': True}
  $player turns to $executive as if to hand the $evidence_case.noun across, and $theorist slides the empty twin from his strap into $executive's hands instead. She takes it without opening it, tips her head at the guard, and the guard takes his hand off the latch. "I will see it opened in my office," she says. The real $evidence_case.noun stays against $player's ribs. $lines.route_ticket_2c $lines.office_plan_2c

### SL-2C-E $friend’s Route Arrives window 5/6/10 available_while={'purge_window_missed': True}
- **r1** earn_when: None | when=None | commits={'executive_offer_active': True, 'antagonist_split_known': True, 'purge_clock_started': True, 'executive_office_required_for_broadcast': True, 'combined_broadcast_rescue_plan_known': True, 'purge_alarm_active': True, 'purge_recovery_ready': True, 'transfer_door_forced': True, 'route_plan_ready': True, 'carts_gone': True}
  (no text; delivered by beat)

### SL-2C-F The Camera Lets Go window 0/6/6 available_while={'purge_window_missed': False, 'executive_offer_heard': True}
- **r1** earn_when: looks up at or watches the corridor camera | when={'purge_window_missed': False, 'executive_offer_heard': True} | commits={'corridor_watch_lifted': True}
  The corridor camera over the guards swings off $theorist and goes back to its slow sweep.

### SL-2C-G The Cart Captives window 0/6/6 available_while={'purge_window_missed': False}
- **r1** earn_when: asks the captives in the carts what they were told, or talks to the people in the transfer carts | when={'purge_window_missed': False} | commits={'held_carts_known': True}
  A woman in the nearest cart whispers through the strap: they were held below for a week and told tonight's transfer is a release. Nobody believes it. The tag on the rail carries a date that has already passed.

### SL-2C-I The Notched Door window 0/8/12 available_while={'combined_broadcast_rescue_plan_known': True}
- **r1** earn_when: fits the $route_clue.noun to the notched lock on the transfer stair door, or unlocks the stair door with it | when={'combined_broadcast_rescue_plan_known': True} | commits={'transfer_door_opened': True}
  $player fits the $route_clue.noun into the plate on the stair door. The lock turns without a sound, and the door opens on concrete stairs going down. $friend left that $route_clue.noun under a park bench for her to find, and it has been in $player's pocket ever since.
- **r2** earn_when: has $theorist force the transfer stair door, or breaks the lock on it | when={'combined_broadcast_rescue_plan_known': True} | commits={'transfer_door_forced': True}
  $theorist drops to one knee, works a card into the seam of the stair door, and leans. The lock gives with a crack. Somewhere above them a siren starts, thin and far away. "That will have been heard," he says. The door swings open on the stairs.

Incident i_2c_executive_corridor: reveal sl_2c_d, outcomes ['r3', 'r4', 'r5'], recovery sl_2c_e, missed window purge_window_2c

# Scene 3A  turns={'min': 12, 'nudge': 13, 'handoff': 16}

**Situation.** The detention sector: rows of holding blocks, scattered $secret_channel.plural, and captives who are alert rather than passive. Security is tightening around the lower levels. $friend is beside the captives.

**Entry.** A partly unsecured detention sector opens onto rows of captives. Secret messages crackle through $secret_channel.plural, and the prisoners move with a discipline no captor has taught them - someone inside has been organizing this long before rescue arrived.



- Entry addition (if ['detention_sectors_sealed']): Every other detention sector locked down above. This is the one sector still open, and the captives here heard it happen.
- Entry addition (if ['carts_gone']): The carts rolled out above, and the captives here heard them go. $friend has been counting the wheels.
- Entry addition (if ['transfer_door_forced']): The siren that started on the stairs is still sounding somewhere above. The captives have heard it too, and they are already looking toward the stairs.
- Entry addition (if ['transfer_door_opened']): $friend sees the small notched piece of metal in $player's hand before she sees anything else. "You kept it," she says.

## Beats
- override_deadline_3a @turn 9 when={'military_override_codes_available': True} sets={'override_codes_deadline_known': True}: The emergency-gate authorization will expire soon.
- detention_lockdown_3a @turn 8 when=None sets={'detention_lockdown_spreading': True}: Armored teams seal one holding block after another.
- watch_with_friend_3a @turn 0 when={'possible_friend_reached': True} sets={'watch_with_friend': True}: 
- signal_window_3a @turn 11 when=None sets={'signal_window_missed': True}: The window closes. $friend takes the radio out of $player's reach and keys the signal herself. The seconds run out.
- signal_nudge_3a @turn 12 when={'signal_window_missed': True, 'detention_uprising_started': False} sets={'signal_recovery_ready': True}: $friend is at the radio now, her thumb on the key, and she is not waiting for anyone.
- signal_recovery_3a @turn 12 when={'signal_window_missed': True, 'signal_recovery_ready': True} sets={'detention_uprising_started': True, 'blocks_sealed_late': True, 'friend_reached': True, 'military_override_codes_available': True}: 

## Storylets

### SL-3A-A $friend Has Turned Sabotage Into an Uprising window 0/2/3 available_while={}
- **r1** earn_when: finds $friend in detention, frees the captives, or helps $friend | when=None | commits={'friend_reached': True, 'uprising_prepared': True}
  $player joins $friend beside the captives. $lines.awake_captives_3a $lines.friend_embrace_then_3a $lines.friend_greeting_3a "You're really here." $player holds on just as hard, and for one unhurried moment nobody asks anything of either of them. $lines.friend_wipes_3a $lines.prisoners_ready_3a $lines.friend_points_3a
  - if ['possible_friend_reached']: $player joins $friend beside the captives. They are awake: the dose they were given is for the trip, and it wears off in the detention block. $friend looks up, goes completely still, and then pulls $player into a tight embrace. "You're here," she says, her voice breaking. "You're really here." When they step apart, $friend's sleeve rides up. $lines.watch_above_tag_3a "When I could finally look at it, I turned it over and knew it was the watch I gave you," $friend says. $lines.watch_closes_3a $lines.unhurried_moment_3a Then $friend wipes her eyes and turns back to her secret messages. $lines.prisoners_ready_3a $lines.friend_points_3a
  - if ['possible_friend_unreached']: $player joins $friend beside the captives. $lines.awake_captives_3a $lines.friend_embrace_then_3a $lines.friend_greeting_3a "You're really here." When they step apart, $player sees the intake tag on $friend's wrist. It is stamped $friend_designation. $lines.unhurried_moment_3a $lines.friend_wipes_3a $lines.prisoners_ready_3a $lines.friend_points_3a
- **r2** earn_when: asks $friend about other sites | when=None | commits={'friend_reached': True, 'uprising_prepared': True}
  $lines.friend_embrace_3a $lines.friend_greeting_really_3a $lines.unhurried_moment_3a Then she wipes her eyes and explains that freeing this block means little without exposing the other sites. $lines.prisoners_ready_3a $lines.medical_point_3a
  - if ['possible_friend_reached']: $friend looks up, goes completely still, and pulls $player into a tight embrace. "You're really here," she says, her voice breaking. When they step apart, $friend's sleeve rides up. $lines.watch_above_tag_3a "When I could finally look at it, I turned it over and knew it was the watch I gave you," $friend says. $lines.watch_closes_3a $lines.unhurried_moment_3a Then she wipes her eyes and explains that freeing this block means little without exposing the other sites. $lines.prisoners_ready_3a $lines.medical_point_3a
  - if ['possible_friend_unreached']: $lines.friend_embrace_3a $lines.friend_greeting_really_3a When they step apart, $player sees the intake tag on $friend's wrist. It is stamped $friend_designation. $lines.unhurried_moment_3a Then she wipes her eyes and explains that freeing this block means little without exposing the other sites. $lines.prisoners_ready_3a $lines.medical_point_3a

### SL-3A-B The “Rescued” Captives Were Being Prepared window 0/6/7 available_while={'friend_reached': True}
- **r1** earn_when: listens to the captive in the treatment chair, or asks $friend what the treatment room is for | when={'friend_reached': True} | commits={'behavioral_experiments_known': True, 'conditioned_release_plan_known': True}
  $friend stops $player at the door of the treatment room. Headsets hang on the chair backs, and a monitor loops one line: the rescue teams saved us. In the nearest chair a captive says it back, calm and word for word. $player reaches for his shoulder, and $friend catches her wrist. "Not yet," she says. "He doesn't know he's saying it." $lines.conditioned_story_3a $lines.official_waits_3a
- **r2** earn_when: enters the medical level, or reads or opens the records, the cabinet or the transfer slip | when={'friend_reached': True} | commits={'behavioral_experiments_known': True}
  $friend shows $player the medical level. The prisoners were subjected to memory, compliance, and resistance experiments. The records cabinet at the end of the room hangs open and empty, and a transfer slip is taped inside its door: all C-series treatment files to the executive office, tonight. $lines.official_waits_3a

### SL-3A-D The Framed Official's Window window 0/8/9 available_while={'friend_reached': True, 'official_believes': True}
- **r1** earn_when: takes the authorization codes from the senior official, or speaks with the senior official after he believes her | when={'friend_reached': True, 'official_believes': True} | commits={'military_override_codes_available': True, 'antagonist_framed_officials_known': True, 'override_codes_deadline_known': True}
  The senior official $antagonist.first framed gives $player one-use authority for the emergency surface gates. It expires when $antagonist.first activates his new authority. $lines.friend_checkpoint_turns_3a
- **r2** earn_when: checks the gate-status panel | when={'friend_reached': True, 'official_believes': True} | commits={'military_override_codes_available': True, 'antagonist_framed_officials_known': True, 'override_codes_deadline_known': True}
  The framed official proves the emergency gate authorization is real. The brief panel response shows the one-use code is about to expire. $lines.friend_checkpoint_turns_3a

### SL-3A-C The Uprising Begins window 0/9/10 available_while={'friend_reached': True, 'uprising_prepared': True, 'military_override_codes_available': True}
- **r1** earn_when: gives the signal on the radio after $friend holds it out | when={'friend_reached': True, 'uprising_prepared': True, 'military_override_codes_available': True} | commits={'detention_uprising_started': True, 'signal_given_by_player': True}
  $friend hands $player the $secret_channel.noun and $player gives the signal. Prisoners seize checkpoints and open a fighting route toward the command and broadcast levels.
- **r2** earn_when: warns $friend about expiring codes | when={'friend_reached': True, 'uprising_prepared': True, 'military_override_codes_available': True, 'override_codes_deadline_known': True} | commits={'detention_uprising_started': True, 'signal_given_after_warning': True}
  $player warns $friend that the emergency-gate authorization is about to expire. $friend hands $player the $secret_channel.noun, and $player gives the signal because the authorization is about to expire.

### SL-3A-F The Wrist Tags window 0/8/9 available_while={'friend_reached': True}
- **r1** earn_when: reads the wrist tags | when={'friend_reached': True} | commits={'wrist_tags_read': True}
  $friend says she held the transfer behind every tag, one ticket at a time, through the maintenance reports, because it was all she could reach.

### SL-3A-G The Loop in the Radios window 0/8/9 available_while={'friend_reached': True}
- **r1** earn_when: listens to the $secret_channel.noun | when={'friend_reached': True} | commits={'radio_loop_known': True}
  $friend's code words ride inside the message and change one word. $lines.captives_know_loop_3a $lines.friend_stops_loop_3a
  - if ['broadcast_loop_confirmed']: It is the same ninety seconds $player timed on the truck radio. $friend's code words ride inside it and change one word. $lines.captives_know_loop_3a $lines.friend_stops_loop_3a

### SL-3A-H $friend's Proof window 0/8/9 available_while={'friend_reached': True, 'behavioral_experiments_known': True, 'lemon_cake_calendar_read': True}
- **r1** earn_when: asks $friend about the lemon cake or the calendar | when={'friend_reached': True, 'behavioral_experiments_known': True, 'lemon_cake_calendar_read': True} | commits={'friend_private_proof': True}
  $friend answers without a pause and gets every detail right: Saturday, the circle, the lemon cake.

### SL-3A-I The Reader Opens window 0/8/9 available_while={'friend_reached': True}
- **r1** earn_when: watches the checkpoint reader | when={'friend_reached': True} | commits={'checkpoint_opened': True}
  $theorist steps up to the reader. $lines.reader_opens_3a $lines.people_watch_reader_3a
  - if ['badge_craft_noted']: $theorist steps up to the reader. $lines.reader_opens_3a $lines.people_watch_reader_3a It is the same ease he showed at the gate.

### SL-3A-J One Piece of Paper window 0/7/9 available_while={'friend_reached': True, 'behavioral_experiments_known': True}
- **r1** earn_when: shows or tells the senior official what his own entry in the $evidence_case.noun says | when={'friend_reached': True, 'behavioral_experiments_known': True} | commits={'official_believes': True}
  $player sets the $evidence_case.noun on the table and opens its latch. Among the pages inside, she turns to the senior official's own entry and puts it in his hands. "They told the whole country I did this," he says, and he reads it twice before he speaks again. "Then someone was keeping count."
  - if ['case_handed_over']: $player tells him what the $evidence_case.noun held, the case now on $executive's desk, and recites his own entry from memory. "They told the whole country I did this," he says, and he asks her to say it twice. "Then someone was keeping count."
- **r2** earn_when: asks $friend to vouch for $player to the senior official, or $friend vouches for her | when={'friend_reached': True, 'behavioral_experiments_known': True} | commits={'official_believes': True}
  $friend crouches by the senior official's chair so their eyes are level. "She walked into that room and saw what I see every night," she says. "Look at her face." The senior official studies $player for a long moment. Then he nods once.
- **r3** earn_when: says the changed word from the radio loop to the senior official | when={'friend_reached': True, 'behavioral_experiments_known': True, 'radio_loop_known': True} | commits={'official_believes': True}
  $player says the changed word from the radio loop, quietly. The senior official's head comes up. "I have heard that word through the wall for weeks," he says. "I thought I was the only one who understood it."

### SL-3A-K $friend Gives the Signal window 11/12/15 available_while={'signal_window_missed': True}
- **r1** earn_when: lets $friend give the signal on the radio while the window closes | when={'signal_window_missed': True} | commits={'detention_uprising_started': True, 'blocks_sealed_late': True, 'friend_reached': True, 'military_override_codes_available': True}
  $friend gives the signal herself, with the gate code she kept back for this. Prisoners seize the checkpoints and open a fighting route upward, but two blocks stay shut behind the lockdown. $friend does not look at $player while she counts them.

Incident i_3a_signal: reveal sl_3a_c, outcomes ['r1', 'r2'], recovery sl_3a_k, missed window signal_window_3a

# Scene 3B  turns={'min': 10, 'nudge': 11, 'handoff': 15}

**Situation.** $secret_system is tracking $player's moves.

**Entry.** Alarms layer over alarms as the facility fights to predict its attackers. Water-pressure warnings flash on the inspection console while doors open and close in empty service corridors that $secret_system watches move by move.



- Entry addition (if ['theorist_name_erased']): $theorist scraped his name off the brass plate on the case. Now only his own word can show what he built, and he knows it.
- Entry addition (if ['case_kept']): $player still has the $evidence_case.noun, and the broadcast is the first chance to get it out.
- Entry addition (if ['case_handed_over']): The $evidence_case.noun is on $executive's desk upstairs, and the broadcast cannot start without it.
- Entry addition (if ['executive_expects_decoy']): $executive's guards are waiting for the case she was promised. $player carries the real one.
- Entry addition (if ['theorist_name_kept']): The brass plate on the case still carries $theorist's name. Anyone who opens it will read who built this.
- Entry addition (if ['blocks_sealed_late']): Two detention blocks never opened behind them. $friend has not said their numbers aloud since.
- Entry addition (if ['tech_knocked_out']): $friend has noticed whose badge is clipped to $player's jacket. She has not asked what happened to the pump tech, and the silence sits between them.

## Beats
- destruction_3b @turn 9 when={'antagonist_abandoned_executive': True} sets={'facility_destruction_threat': True}: $antagonist.first has opened the emergency deluge in the outer access level. Water is spreading toward the command routes.
- relay_power_3b @turn 9 when=None sets={'relay_power_failing': True}: $antagonist.first's countermeasures make the relay lights flicker. The open connection will not hold much longer.
- relay_drop_3b @turn 10 when={'relay_power_failing': True, 'relay_open': True} sets={'theorist_hurt_at_relay': True}: The relay lights drop out once. $theorist forces the housing back open with his bare hand and keeps it there. He does not say that it burned.

## Storylets

### SL-3B-A Give $secret_system Too Many Emergencies window 0/3/4 available_while={}
- **r1** earn_when: opens the relief valves, sets off false alarms, or traces the water-pressure warnings | when=None | commits={'human_security_control': True}
  $player opens the relief valves along the corridor one after another, and every pressure warning in the facility fires at once. $secret_system cannot tell which emergency is real. Human operators take control. $lines.executive_office_waits_beyond_corridors_in_3b
- **r2** earn_when: makes $secret_system guidance useless | when=None | commits={'human_security_control': True}
  $player makes the emergencies impossible to predict. Security leaves $secret_system's guidance. $lines.executive_office_waits_beyond_corridors_in_3b

### SL-3B-E Reach $executive’s Office window 0/5/6 available_while={'human_security_control': True}
- **r1** earn_when: enters, reaches, goes or proceeds to, or makes their way to the executive office | when={'human_security_control': True} | commits={'executive_office_reached': True}
  $player and $friend enter the executive office. $theorist stays behind in the corridors and holds off the security forces. $executive's experiment approvals lie near the marked site list.

### SL-3B-B $executive Bargains With the Only Thing She Still Has window 0/7/8 available_while={'human_security_control': True, 'executive_office_reached': True}
- **r1** earn_when: confronts $executive with approvals | when={'human_security_control': True, 'executive_office_reached': True} | commits={'executive_experiment_approval_confronted': True, 'detention_locations_offer_known': True, 'detention_locations_secured': True, 'case_recovered': True}
  $friend confronts $executive with the experiment approvals. $executive offers the detention-site locations as leverage. $lines.executive_screen_remote_channel_in_3b
  - if ['case_handed_over']: $friend confronts $executive with the experiment approvals. $executive offers the detention-site locations as leverage. $lines.executive_screen_remote_channel_in_3b On the blotter the $evidence_case.noun is waiting where $player left it. $executive says, "Take it. Then see what it buys you." $player lifts it from the desk and puts it back under her arm.
- **r2** earn_when: examines, inspects, reads, checks, studies, or secures the marked site list | when={'human_security_control': True, 'executive_office_reached': True} | commits={'detention_locations_offer_known': True, 'detention_locations_secured': True, 'case_recovered': True}
  $executive offers the detention-site locations. $friend secures them without trusting $executive. $lines.executive_screen_remote_channel_in_3b
  - if ['case_handed_over']: $executive offers the detention-site locations. $friend secures them without trusting $executive. $lines.executive_screen_remote_channel_in_3b On the blotter the $evidence_case.noun is waiting where $player left it. $executive says, "Take it. Then see what it buys you." $player lifts it from the desk and puts it back under her arm.

### SL-3B-D $antagonist.first Makes the Deluge Real window 0/9/10 available_while={'human_security_control': True, 'detention_locations_secured': True}
- **r1** earn_when: listens to $antagonist.first on the intercom, or hears his remote voice | when={'human_security_control': True, 'detention_locations_secured': True} | commits={'antagonist_abandoned_executive': True, 'facility_destruction_threat': True}
  $antagonist.first's calm voice comes over the intercom and locks down $executive's office. He turns the harmless water emergency into a real deluge through the outer access level.
  - if ['loop_voice_named']: Before $antagonist.first's face settles on the executive screen, $player knows the voice. It is the calm voice of the emergency statement, live this time. He locks down $executive's office. He turns the harmless water emergency into a real deluge through the outer access level.
- **r2** earn_when: finds $antagonist.first's flood order | when={'human_security_control': True, 'detention_locations_secured': True} | commits={'antagonist_abandoned_executive': True, 'facility_destruction_threat': True}
  $antagonist.first orders the outer access level flooded rather than lose control of the evidence. This traps $executive with the people she endangered.
  - if ['loop_voice_named']: $antagonist.first orders the outer access level flooded rather than lose control of the evidence. The order goes out in the calm voice of the emergency statement, live this time. This traps $executive with the people she endangered.

### SL-3B-C $theorist Holds the Relay Open window 0/11/12 available_while={'human_security_control': True, 'antagonist_abandoned_executive': True, 'detention_locations_secured': True}
- **r1** earn_when: asks or tells $theorist to send a confession | when={'human_security_control': True, 'antagonist_abandoned_executive': True, 'detention_locations_secured': True} | commits={'relay_open': True, 'theorist_confession_available': True}
  $theorist disconnects the external relay from $secret_system. He sends a confession that authenticates $friend's evidence.
- **r2** earn_when: begins the public broadcast | when={'human_security_control': True, 'antagonist_abandoned_executive': True, 'detention_locations_secured': True} | commits={'relay_open': True, 'theorist_confession_available': True}
  $theorist holds the relay open against the security lockdown. $player and $friend can begin the broadcast.

# Scene 3C  turns={'min': 15, 'nudge': 16, 'handoff': 19}

**Situation.** 

**Entry.** The broadcast chamber lights are steady. $theorist's relay is open. $friend's evidence package is ready to send. Water is entering the outer access level.




## Beats
- collapse_3c @turn 4 when=None sets={'facility_collapse_escalating': True}: Water seeps under the outer doors. $player left without a copy of the development record bearing $theorist's name. Water seeps under the outer doors. $antagonist.first's emergency deluge is becoming real.
- evacuation_window_3c @turn 14 when=None sets={'evacuation_window_missed': True}: The surge is on them.
- evacuation_recovery_3c @turn 15 when={'evacuation_window_missed': True, 'evacuation_surge_building': True, 'evacuation_recovery_ready': True} sets={'evacuation_complete': True, 'surge_forced_evacuation': True}: 
- evacuation_nudge_3c @turn 15 when={'evacuation_window_missed': True, 'barrier_held': False, 'captives_out_costly': False} sets={'evacuation_surge_building': True, 'evacuation_recovery_ready': True}: The surge is building at the barrier and the pumps.
- routes_collapse_3c @turn 10 when=None sets={'escape_routes_collapsing': True}: $lines.routes_closing_3c $executive gave $player the locations, but $player left without a copy of her marked site list. $lines.routes_closing_3c The remaining routes are narrowing fast.

## Storylets

### SL-3C-A $antagonist.first Tries to Reframe the Broadcast window 0/3/4 available_while={'broadcast_started': True}
- **r1** earn_when: plugs the $evidence_case.noun into the broadcast mast | when={'broadcast_started': True} | commits={'national_facility_locations_broadcast': True, 'truth_no_longer_containable': True}
  $player plugs the $evidence_case.noun into the broadcast mast, and $friend's evidence goes out to independent networks: video of the captives, $secret_system records, planning sessions, and detention locations. $antagonist.first cuts in to call them terrorists, but the files are already out of his reach, and $friend follows them with live revolts from other facilities. $lines.loop_silent_3c $executive is crossing the broadcast chamber with her guards.
  - if ['broadcast_loop_confirmed']: $player plugs the $evidence_case.noun into the broadcast mast, and $friend's evidence goes out to independent networks: video of the captives, $secret_system records, planning sessions, detention locations, and one recording of her own: his emergency statement against a running clock: ninety seconds, the same breath before he signs off, and then the same ninety seconds again, word for word. $antagonist.first cuts in to call them terrorists, but the files are already out of his reach, and $friend follows them with live revolts from other facilities. $lines.loop_silent_3c $executive is crossing the broadcast chamber with her guards.
- **r2** earn_when: answers $antagonist.first's terrorist claim | when={'broadcast_started': True} | commits={'truth_no_longer_containable': True}
  $antagonist.first cuts into the broadcast and calls them terrorists. $player answers him on air with her own photograph from the $evidence_case.noun, stamped RETAINED. $friend follows with live revolts from facility after facility. $lines.loop_silent_3c The truth is impossible to contain. $executive is crossing the broadcast chamber with her guards.
  - if ['broadcast_loop_confirmed']: $antagonist.first cuts into the broadcast and calls them terrorists. $player answers by putting his own emergency statement on air beside a running clock: ninety seconds, the same breath before he signs off, and then the same ninety seconds again, word for word. $friend follows with live revolts from facility after facility. $lines.loop_silent_3c The truth is impossible to contain. $executive is crossing the broadcast chamber with her guards.

### SL-3C-B $executive Wants the Case window 0/7/8 available_while={'truth_no_longer_containable': True}
- **r1** earn_when: keeps the $evidence_case.noun from $executive's grip, or stops $executive taking it | when={'truth_no_longer_containable': True} | commits={'archive_contains_prisoner_locations': True, 'archive_copies_distributed': True, 'executive_captured': True, 'case_secured': True}
  $player keeps the $evidence_case.noun from $executive's grip. It holds the prisoner locations, so $player keeps it whole, and on her word $friend sends copies to independent networks. The drainage pumps need power. $lines.water_rises_3c
- **r2** earn_when: copies the archive beyond $executive's reach | when={'truth_no_longer_containable': True} | commits={'archive_copies_distributed': True, 'archive_contains_prisoner_locations': True, 'executive_captured': True, 'case_secured': True}
  $player copies the archive beyond $executive's reach, and the prisoners capture $executive. $antagonist.first escapes his remote command site.

### SL-3C-I The Gate Authorization Changes Hands window 0/9/12 available_while={'truth_no_longer_containable': True, 'evacuation_complete': False}
- **r1** earn_when: hands the gate authorization to $friend | when={'truth_no_longer_containable': True} | commits={'gate_authorization_with_friend': True}
  $player presses the gate authorization into $friend's hand. $friend closes her fingers around it. When the last captive reaches the surface gates, she will be the one to open them.
  - if ['possible_friend_reached']: $player presses the gate authorization into $friend's hand. $friend's fingers close around it the way they closed around a watch on the dock ramp. When the last captive reaches the surface gates, she will be the one to open them.

### SL-3C-C Escape While the Facility Comes Apart window 0/11/14 available_while={'truth_no_longer_containable': True, 'executive_captured': True}
- **r1** earn_when: restores the pumps and braces the watertight barrier | when={'truth_no_longer_containable': True, 'executive_captured': True} | commits={'evacuation_route_open': True, 'evacuation_complete': True, 'barrier_held': True}
  $player restores the pumps and holds the barrier until the last captive is through. Then she uses the gate authorization herself, and the surface gates release once. The lower levels still stand.
  - if ['gate_authorization_with_friend']: $player restores the pumps and holds the barrier until the last captive is through. At the surface gates $friend uses the authorization $player gave her, and the gates release once. The lower levels still stand.
- **r2** earn_when: gives up the lower levels so the captives can pass | when={'truth_no_longer_containable': True, 'executive_captured': True} | commits={'evacuation_route_open': True, 'evacuation_complete': True, 'captives_out_costly': True, 'lower_levels_lost': True}
  $lines.lower_levels_water_3c Then she uses the gate authorization herself, and the surface gates release once. $theorist remains at the relay.
  - if ['gate_authorization_with_friend']: $lines.lower_levels_water_3c At the surface gates $friend uses the authorization $player gave her, and the gates release once. $theorist remains at the relay.

### SL-3C-H The Surge Takes the Choice window 14/15/18 available_while={'evacuation_window_missed': True}
- **r1** earn_when: None | when=None | commits={'evacuation_recovery_ready': True, 'evacuation_complete': True, 'surge_forced_evacuation': True}
  (no text; delivered by beat)

### SL-3C-F Open the Surface Gates window 0/11/12 available_while={'truth_no_longer_containable': True, 'executive_captured': True}
- **r1** earn_when: None | when=None | commits={'los_angeles_facility_lost': True}
  (no text; delivered by beat)

### SL-3C-D The Network Fractures window 0/13/13 available_while={'truth_no_longer_containable': True, 'captives_reaching_surface': True}
- **r1** earn_when: checks reports from detention sites | when={'truth_no_longer_containable': True, 'captives_reaching_surface': True} | commits={'national_network_fragmenting': True}
  Across the country, detention sites begin to surrender or release prisoners. The national network fractures.

### SL-3C-G Families Begin the Rescue window 0/13/13 available_while={'truth_no_longer_containable': True, 'captives_reaching_surface': True}
- **r1** earn_when: calls the families of the missing | when={'truth_no_longer_containable': True, 'captives_reaching_surface': True} | commits={'community_rescue_efforts_begun': True}
  $lines.families_rescue_efforts_3c $lines.missing_still_alive_3c

### SL-3C-E Phase One window 0/8/13 available_while={'archive_copies_distributed': True}
- **r1** earn_when: opens the $secret_system file in the archive copies | when={'truth_no_longer_containable': True, 'captives_reaching_surface': True, 'national_network_fragmenting': True, 'antagonist_at_large': True} | commits={'phase_one_label_known': True, 'phase_two_conflict_plan_known': True}
  The $secret_system file from the archive copies calls the disappearances Phase One. It names a second plan to provoke conflict among survivors.
- **r2** earn_when: traces $antagonist.first's unknown location | when={'truth_no_longer_containable': True, 'captives_reaching_surface': True, 'national_network_fragmenting': True, 'antagonist_at_large': True} | commits={'phase_one_label_known': True, 'phase_two_conflict_plan_known': True}
  The $secret_system file from the archive copies labels the disappearances Phase One. Phase Two was designed to provoke conflict among those who remained. From an unknown location, $antagonist.first watches the unrest, believing frightened people may yet ask him to restore order.

Incident i_3c_evacuation: reveal sl_3c_c, outcomes ['r1', 'r2'], recovery sl_3c_h, missed window evacuation_window_3c

## Ending
Dawn finds $friend alive and $player reunited with her. The captives are out. $theorist was last seen holding the relay, and no one knows what happened to him. $antagonist.first is still out there. Their old lives are gone.
- if ['barrier_held']: The lower levels stand.
- if ['carts_gone']: The carts that rolled out of the command corridor never came back.
- if ['case_handed_over']: $executive had held the carts until she held the case, and $player remembers what she paid for them.
- if ['lower_levels_lost']: The lower levels went under. Everyone who reached the surface lived.
- if ['surge_forced_evacuation']: The surge, not a plan, carried the captives out. No one yet knows how many.
- if ['archive_copies_distributed', 'executive_captured']: Copies are with independent networks. The prisoners hold $executive.
- if ['theorist_name_kept']: $theorist's confession stood beside the record.
- if ['theorist_name_erased']: $theorist's confession was the only proof.
- if ['phase_two_conflict_plan_known']: The file from the archive copies labels the operation Phase One and shows Phase Two.
- if ['blocks_sealed_late']: Two holding blocks never opened. Those are the names $friend keeps saying aloud.
- if ['theorist_hurt_at_relay']: The last anyone saw of $theorist, his burned hand was still on the relay.
- if ['executive_expects_decoy']: $executive opened the empty twin in her office and understood what she had been given. By then the broadcast was already out.