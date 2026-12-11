# 1C rebuild: final story text for owner review (2026-12-09)
Raw source text; $variables resolve to names in play. Generated from the source, not hand-written.

## 1C entry
$friend's lead has brought $player and $theorist to the freight terminal. It is supposed to be abandoned. Fresh tire tracks cross the loading docks. The air vents hum. $theorist says, "Check the loading docks for signs of activity. If anything comes or goes, it uses that ramp. Let's find out what is happening before we try to get inside."

## 1C storylets

### sl_1c_a The “Abandoned” Terminal Is Working Too Hard
- **r1** earn_when: inspects signs of activity at the loading docks
  text: $player finds electrical load, fresh air from the vents, and signs of recent work. The freight terminal is still running. $theorist says, "Get down behind the pallets. Something is backing up to the ramp."

### sl_1c_b The Van at the Ramp
- **r1** earn_when: watches the van, the ramp or the captives
  text: A transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number under the fold. $player checks her watch without thinking. $theorist says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance."
- **r2** earn_when: searches the ramp or the captives for $friend
  text: $player searches the ramp for $friend. The captives come down it in long grey sleeves and grey blankets, hoods up, groggy but alive, every face turned to the concrete. Their stenciled numbers sit under the folds of their hoods. Near the top one captive stumbles, and for a moment her blanket lies flat under the floodlight: $designation_group-06. The woman right behind her keeps her hood up and her head down. $player's hand goes to her watch. $theorist says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance."

### sl_1c_c The Transfer Window
- **r1** earn_when: crosses to the hooded woman, reaches or touches her, calls to her, or hands her something
  text: $player waits for the nearer guard to turn, then crosses the open dock low and fast. She pulls off her watch and presses it into the hooded woman's hand. The fingers close around it, and it slides up the long grey sleeve. The hood never turns. A shout goes up behind $player as she drops back behind the pallets. $theorist says, "They saw something. The entrance is gone. We pull back and find another way in."
- **r2** earn_when: asks $theorist about the transfer route or opens the service entrance with the $route_clue.noun
  text: $theorist explains the transfer route and opens the service entrance with the $route_clue.noun. Behind them the last captives go down the ramp, and $player never sees where the hooded woman goes. $theorist says, "We have an approach. Now we need to prepare."

### sl_1c_d The Sweep Closes In
- **r1** earn_when: follows $theorist through the service entrance as the sweep closes in
  text: $theorist leads $player through the service entrance. He shows her the service approach. The ramp door is shut, and the hooded woman is somewhere behind it. The sweep closes in. $theorist says, "We have to pull back. We can prepare now that we know the approach."

### sl_1c_e Water at the Dock
- **r1** earn_when: inspects the water pallets, their bottles or their label
  text: The pallets carry the county label on every bottle, and the lot number matches the one on the thermos in the park.

### sl_1c_f He Watches the Door
- **r1** earn_when: watches $theorist while the guards work the ramp
  text: $theorist says only, "Somebody has to watch the door."

### sl_1c_g The Same Statement
- **r1** earn_when: listens to the air vents, the speaker or the sound from below
  text: Under the hum of the vents, a speaker below plays the emergency statement from the park, word for word. Nobody on the line looks up at it.

### sl_1c_h The Last Line
- **r1** earn_when: compares the number she saw on the ramp with $friend's $coded_clue.noun, or reads the $coded_clue.noun again at the ramp
  text: $player unfolds $friend's sequence. Its last line, underlined twice, reads $friend_designation.

## 1C deliveries (fallback / cue / nudge)
- **facility_proof**: fallback: Fresh tire tracks, humming air vents, and heavy electrical service prove that the supposedly abandoned terminal hides an active facility. The signs point to an underground complex beneath the loading docks. | cue: $theorist says, "Check the loading docks for signs of activity." | nudge: The terminal looks abandoned from here. The loading docks, where any real activity would show, are the part $player hasn't checked.
- **possible_friend_reached**: fallback: $player crosses the open dock while the guards' backs are turned and presses her watch into the hooded woman's hand. The fingers close on it, and it slides up the long grey sleeve. Behind her, a guard shouts. | cue: None | nudge: None
- **service_level_access_known**: fallback: $theorist explains the transfer route and opens the service entrance. | cue: None | nudge: $theorist keeps glancing at the service entrance while every guard works the ramp.
- **captives_confirmed_alive**: fallback: A transfer van backs up to the dock ramp, and guards walk sedated captives down it to the service level. The captives are groggy in their grey blankets, but they are alive. | cue: $theorist says, "Get down behind the pallets. Something is backing up to the ramp." | nudge: An engine idles near the top of the dock ramp, past the water pallets.

## 1C beats
- transfer_window_1c (turn 5): [{'text': 'The last captive goes down the ramp, and the ramp door rolls shut behind the line. $theorist says, "That chance is gone. We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep."', 'verbatim': True}]
- transfer_nudge_1c (turn 6): [{'text': 'A siren sounds somewhere below. The sweep is coming closer. $theorist grabs $player\'s arm. "We are almost out of time," he says. "The service entrance is still open. Follow me through it, or we leave with nothing."', 'verbatim': True}]
- transfer_withdrawal_1c (turn 8): [{'text': 'The sweep reaches the loading docks. $theorist pulls $player back from the pallets. "We are leaving. Now," he says. They slip out the way they came, with no route. $theorist says, "We will have to find another way in."', 'verbatim': True}]
- ramp_closing_1c (turn 4): [{'text': "The van's driver starts the engine for the drive out. Only a few captives are left at the top of the ramp, and the nearer guard turns toward the pallets before he looks away.", 'verbatim': True}]

## 2A entry addition
[{'when': ['possible_friend_reached'], 'text': "$player's wrist is bare where her watch used to be. Somewhere past this gate is the hooded woman who has it."}, {'when': ['service_level_access_known'], 'text': '$theorist knows the service approach. If they get past this man, he can take them around the second checkpoint.'}]

## 3C phase file
{'source_kind': 'observation', 'source_entity': 'player', 'fallback_text': 'One $secret_system file in the archive copies remains unopened.', 'cue_text': 'One $secret_system file in the archive copies has not been opened yet.', 'nudge_text': 'One $secret_system file in the archive copies is still unopened.'}
