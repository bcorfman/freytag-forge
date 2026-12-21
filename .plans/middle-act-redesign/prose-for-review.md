# Middle-act redesign: new prose for your review

Everything below is live on branch `story/middle-act-redesign`. Names show as `$variables`; in play they resolve to the real names. Mark anything you want rewritten.

## 2A The Gate

**Entry**

They spent the night in $theorist's hideout arguing out how to get through this gate. What they have is two hi-vis jackets, a work order for a cooling-water fault that $theorist printed, and no badges. $player and $theorist stand at the facility gate while a shift supervisor walks out to meet them, reading the work order with a frown. "Nobody scheduled you," he says. "If there is a fault, show me. The cooling manifold is just inside the gate." Down the fence, a county pump tech works alone at a shed with his earbuds in, a badge swinging on his lanyard. $theorist murmurs, "This is your field, $player. Be precise."

**SL-2A-C r5** (diagnoses the cooling fault at the manifold and explains the pressure and ventilation problem to the shift supervisor)

$player tells him what he has been trying to tell upstairs: the pressure is bleeding off the return line, and the vents are hiding it. He stares at her. "They bury it upstairs," he says. "Every time." He signs them in on his own name, and the restricted infrastructure corridors are open to them. $lines.console_limits_2a $lines.console_cannot_open_2a

**SL-2A-E r1** (looks closely at the badge reader or asks $theorist what the reader checks)

The reader beside the gate blinks red at anyone it does not know. $theorist glances down the fence at the side gate's reader. "They only check three things," he says. "I know which three." He says it easily, and he does not say how he knows.

**SL-2A-F r1** (reads or checks the alarm log)

On the tablet, the alarm log shows the cooling alarm firing forty times in three weeks. Every one was closed from upstairs as a sensor fault. None carries the supervisor's name, and he holds the tablet a little tighter while she reads. "If that pressure goes," he says, to nobody, "the pumps that keep the lower levels dry go with it."

**SL-2A-I r1** (tells the pump tech the shift supervisor wants him somewhere else, or sends the pump tech away)

$player cups a hand to her mouth and calls down the fence that the shift supervisor wants the pump tech at pump three, now. He pulls out one earbud, takes in her hi-vis jacket, and believes her. He peels the lanyard over his head so it will not snag the fence, drops it on the dash of the county pickup, and jogs off into the dark. $player has the county badge in her fist before his footsteps fade.

**SL-2A-I r2** (asks the pump tech for a hand, or lifts the badge off him while he is busy)

$player walks up to the pump tech with the work order in her hand and asks him to read her the number stamped on the pump, because the light is bad and her eyes are tired. He is glad to help. He bends over the housing, and she lifts the lanyard over his head in one easy motion, the way a supply sergeant lifts a key from a hook. "Forty-one," he says, and never looks around.

**SL-2A-I r3** (hides the pump tech in the pump shed or the pickup, or knocks him out and hides him)

The pump tech has his back to her, bent over a pump. $player does not have time to be good at this. One hard blow behind his ear and he folds without a sound. She drags him by the jacket into the pump shed, shuts the door on his earbuds still playing, and lifts the badge from his neck. $theorist stands very still at the fence. "I didn't come here to hurt anyone," he says, and he does not look at her again until the badge is in the reader.

**SL-2A-I r4** (knocks out the pump tech and takes his badge)

One hard blow behind his ear and the pump tech drops beside the county pickup. There is no time to move him. $player takes the badge off his neck and does not look at his face. $theorist stares at the man on the ground. "I didn't come here to hurt anyone," he says, and it is not an argument. It is a note for later.

## 2B The Archive

- **tech_found_open_2b** (turn 1): A radio at the far end of the stacks crackles. "Pump tech down at the side gate, out cold. Badge missing. Check every badge in the building."
- **tech_found_hidden_2b** (turn 3): The radio at the far end crackles again. "We found the pump tech in his own shed. Out cold, badge missing. Check every badge in the building."

## 2C The Corridor

**Rebecca's leverage (only if the tech was found):** $executive glances at her tablet. "Someone put a county technician on the ground at my fence tonight," she says, "and his badge opened my side gate. I have the number. Let us not make this a conversation about that."

**theorist_choice_2c:** $theorist keeps his eyes on the amber light beside the uplink. "Every minute they hold us here, they get closer to burying it," he says, low and certain. "That channel is the only way this ever matters. I am not asking you to like it." Behind him a cart strap slaps against its rail as a guard checks the first tag.

**SL-2C-I r1** (fits the $route_clue.noun to the notched lock on the transfer stair door, or unlocks the stair door with it)

$player fits the $route_clue.noun into the plate on the stair door. The lock turns without a sound, and the door opens on concrete stairs going down. $friend left that $route_clue.noun under a park bench for her to find, and it has been in $player's pocket ever since.

**SL-2C-I r2** (has $theorist force the transfer stair door, or breaks the lock on it)

$theorist drops to one knee, works a card into the seam of the stair door, and leans. The lock gives with a crack. Somewhere above them a siren starts, thin and far away. "That will have been heard," he says. The door swings open on the stairs.

## 3A The Detention Block

**Michelle's problem line:** $friend lowers her voice. "They will rise on your word. But not into a sealed building. The surface gates need an authorization, and the one man down here who has it will not give it to me. He thinks I am another of their tests. They had him in the treatment wing tonight."

**The official's challenge:** The senior official sits apart from the others, a headset hanging unused around his neck. He watches $friend with flat eyes. "Another test," he says. "Bring me one piece of paper that says I am not the man they say I am, and I will listen."

**SL-3A-B r1** (listens to the captive in the treatment chair, reads the monitor script, or asks $friend what the treatment room is for)

$friend stops $player at the door of the treatment room. Headsets hang on the chair backs, and a monitor loops one line: the rescue teams saved us. In the nearest chair a captive says it back, calm and word for word. $player reaches for his shoulder, and $friend catches her wrist. "Not yet," she says. "He doesn't know he's saying it." $lines.conditioned_story_3a $lines.official_waits_3a

**SL-3A-B r2** (enters the medical level, or reads or opens the records, the cabinet or the transfer slip)

$friend shows $player the medical level. The prisoners were subjected to memory, compliance, and resistance experiments. The records cabinet at the end of the room hangs open and empty, and a transfer slip is taped inside its door: all C-series treatment files to the executive office, tonight. $lines.official_waits_3a

**SL-3A-J r1** (shows the senior official his own entry in the copied files, or hands him the copied files)

$player puts the copied files in the senior official's hands and turns the page to his own entry. "They told the whole country I did this," he says, and he reads it twice before he speaks again. "Then someone was keeping count."

**SL-3A-J r2** (asks $friend to vouch for $player to the senior official, or $friend vouches for her)

$friend crouches by the senior official's chair so their eyes are level. "She walked into that room and saw what I see every night," she says. "Look at her face." The senior official studies $player for a long moment. Then he nods once.

**SL-3A-J r3** (says the changed word from the radio loop to the senior official)

$player says the changed word from the radio loop, quietly. The senior official's head comes up. "I have heard that word through the wall for weeks," he says. "I thought I was the only one who understood it."

**3A entry additions tied to 2C:**

- (when ['transfer_door_forced']) The siren that started on the stairs is still sounding somewhere above. The captives have heard it too, and they are already looking toward the stairs.
- (when ['transfer_door_opened']) $friend sees the small notched piece of metal in $player's hand before she sees anything else. "You kept it," she says, and does not trust her voice with anything more yet.
