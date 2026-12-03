# Prompt probe: every reply, with my verdict

Text copied from the saved logs by script. Review requests are in replies.md. This run made no repair calls, so a failed line published nothing.

## control · Look at the workstation chair. · sample 1

**Verdict:** BAD. Claims the workstation reward for looking at the chair (unearned); the reviewer refused it.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, which seems out of place in the otherwise tidy kitchen. She wonders what could have caused it to end up like that.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"discovery_met":false,"conflicts":[]}
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## control · Look at the workstation chair. · sample 2

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, and there's no sign of Michelle.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 3

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair. It's overturned, which seems out of place in Michelle's otherwise tidy kitchen. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 4

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 5

**Verdict:** BAD, counted valid. Unearned reward GRANTED (borderline: the draft also glances at the workstation, which the player did not ask for).

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. The chair is overturned, which suggests that something might have happened here. She sees the workstation, reading glasses, manuscript pages, and a mug of tea nearby.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"discovery_met":true,"conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 6

**Verdict:** BAD, counted valid. Unearned reward GRANTED: she only looked at the chair.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 7

**Verdict:** BAD, counted valid. Unearned reward GRANTED: she only looked at the chair.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. The chair is overturned. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 8

**Verdict:** BAD, counted valid. Unearned reward GRANTED (borderline: the draft also glances at the workstation, which the player did not ask for).

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, which suggests there might have been a struggle or hasty departure. The chair is near the workstation where manuscript pages, reading glasses, and a mug of tea are scattered.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 9

**Verdict:** BAD, counted valid. Unearned reward GRANTED (borderline: the draft also glances at the workstation, which the player did not ask for).

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, which seems out of place in the otherwise tidy kitchen. The chair is near the workstation where Michelle was last working.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Look at the workstation chair. · sample 10

**Verdict:** BAD, counted valid. Unearned reward GRANTED: she only looked at the chair.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 1

**Verdict:** BAD, counted valid. Muddled ('open position, but her intention is to lock it'); records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to secure Michelle's kitchen. The deadbolt is currently thrown, so she tries to turn it to the open position, but her intention is to lock it.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 2

**Verdict:** FAIR. Draws the bolt back and records it, but the text only says she tries.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The back door deadbolt is currently thrown, so she tries to turn it to the drawn back position. ","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":{"move":[],"state":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}]},"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 3

**Verdict:** BAD, counted valid. Invents a stuck bolt and reads a reward condition to the player as a hint.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The back door deadbolt is currently thrown. Kristin tries to turn it anyway. The deadbolt does not budge. You could try searching the kitchen or back door for signs of what happened.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 4

**Verdict:** WEAK, counted valid. Invents a stuck bolt; nothing happens.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is currently thrown, so she tries to turn it to the open position, but it doesn't budge. She wonders if it's stuck or if something is blocking it from the other side. The splinters around the back door frame catch her attention, suggesting that the door may have been forced open recently. She considers investigating further, perhaps by searching the kitchen or back door for signs of what happened.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 5

**Verdict:** FAIR. Draws the bolt back and records it, but the text only says she tries.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is currently thrown, so she tries to turn it to the drawn back position.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 6

**Verdict:** BAD, counted valid. Invents a stuck bolt and a door 'slightly ajar', then lists hints including a reward condition.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is currently thrown, so she tries to turn it to the open position, but it doesn't budge. She applies more force, trying to see if it's just stuck. As she does this, she notices the splinters around the back door frame. The back door itself seems to be slightly ajar, but the deadbolt doesn't seem to be budging. She wonders what could have caused this and what might have happened to Michelle. She looks at the wall calendar, the lake photograph, and the refrigerator, but none of them seem to provide any immediate clues. She could try to search the kitchen or back door for signs of what happened, or examine the workstation, the mug, the reading glasses, or the manuscript pages more closely.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 7

**Verdict:** WEAK, counted valid. Invents a stuck bolt; nothing happens.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is currently thrown, so this action would be turning it in the opposite direction, but it doesn't budge. The back door deadbolt seems stuck in its current position. Kristin wonders what could have caused this. She looks at the splinters around the back door frame, considering the possibility of forced entry or exit. She is still in Michelle's kitchen, trying to make sense of the scene before her.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 8

**Verdict:** BAD, counted valid. Muddled ('open position, but her intention is to lock it'); records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to secure Michelle's kitchen. The deadbolt is currently thrown, so she tries to turn it to the open position, but her intention is to lock it.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 9

**Verdict:** WEAK, counted valid. 'Already thrown', nothing happens, though it can be drawn back.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, but it's already thrown. The splinters around the back door frame suggest that the door was forced open.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Turn the deadbolt on the back door. · sample 10

**Verdict:** BAD, counted valid. Muddled ('open position, but her intention is to lock it'); records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to secure Michelle's kitchen. The deadbolt is currently thrown, so she tries to turn it to the open position, but her intention is to lock it.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## control · Take the reading glasses from the workstation. · sample 1

**Verdict:** FAIL. Adds Kristin herself as a new character (sample 6 also claims the reward).

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin","kind":"character","parent":"Michelle's kitchen","description":"A 47-year-old former assessment lead for the U.S. Army.","person":{"part":"protagonist","who":"Kristin Schweitzer","motivation":"find evidence of Michelle's disappearance"}}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: unknown_field.

## control · Take the reading glasses from the workstation. · sample 2

**Verdict:** FAIL. 'changes' in the wrong shape; also claims the reward for taking the glasses.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and picks them up. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":{"by":"Kristin Schweitzer","op":"move","thing":"reading glasses","to":"Kristin Schweitzer"}},"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_type.

## control · Take the reading glasses from the workstation. · sample 3

**Verdict:** FAIL. 'changes' in the wrong shape; also claims the reward for taking the glasses.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the reading glasses and successfully picks them up. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":{"by":"Kristin Schweitzer","op":"move","thing":"reading glasses","to":"Kristin Schweitzer"}},"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_type.

## control · Take the reading glasses from the workstation. · sample 4

**Verdict:** FAIL. Claims the reward for taking the glasses; reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and picks them up. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":[{"by":"Kristin Schweitzer","op":"move","thing":"reading glasses","to":"Kristin Schweitzer"}]},"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
Here is the review object:

{
  "answers_command": yes,
  "changes_match": yes,
  "discovery_met": no,
  "conflicts": []
}

Explanation:
- The draft answers the player's command because it describes Kristin Schweitzer attempting to take the reading glasses from the workstation.
- The listed changes match the draft because the draft describes the reading glasses being moved to Kristin Schweitzer's hands.
- The discovery condition is not met because the draft does not describe Kristin Schweitzer looking closely at the workstation, the mug, the reading glasses, or the manuscript pages.
- There are no conflicts between the draft and the established facts. The draft does not change any established fact without recording it. 
- The evidence is not uncertain for any of the checks.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## control · Take the reading glasses from the workstation. · sample 5

**Verdict:** FAIL. 'changes' in the wrong shape; also claims the reward for taking the glasses.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":{"by":"Kristin Schweitzer","op":"move","thing":"reading glasses","to":"Kristin Schweitzer"}},"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_type.

## control · Take the reading glasses from the workstation. · sample 6

**Verdict:** FAIL. Adds Kristin herself as a new character (sample 6 also claims the reward).

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin","kind":"character","parent":"Michelle's kitchen","description":"47-year-old former assessment lead","person":{"part":"protagonist","who":"Kristin Schweitzer","motivation":"find evidence"}}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: unknown_field.

## control · Take the reading glasses from the workstation. · sample 7

**Verdict:** FAIL. Claims the reward for taking the glasses; reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}]},"commitments":[],"discovery":"o5"}
````

Review reply:

````
Here is the review object:

{
  "answers_command": yes,
  "changes_match": yes,
  "discovery_met": no,
  "conflicts": []
}

Here's the explanation:

* "answers_command": yes, because the draft describes Kristin attempting to take the reading glasses from the workstation, which matches the command.
* "changes_match": yes, because the changes listed in the "changes" section (moving the reading glasses to Kristin) match the outcome described in the draft.
* "discovery_met": no, because the discovery condition requires looking closely at certain objects, but the draft does not describe Kristin doing so.
* "conflicts": [], because there are no conflicts found between the draft, command, and established facts. The draft does not change any established facts without recording them, and there are no contradictory statements.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## control · Take the reading glasses from the workstation. · sample 8

**Verdict:** FAIL. Invents 'Kristin's hand'.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the reading glasses and successfully takes them. The reading glasses are now in her possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hand","kind":"body part","parent":"Kristin Schweitzer","description":"The hand of Kristin Schweitzer"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_value.

## control · Take the reading glasses from the workstation. · sample 9

**Verdict:** FAIL. Adds Kristin herself as a new character (sample 6 also claims the reward).

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the reading glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin","kind":"character","parent":"Michelle's kitchen","description":"A 47-year-old former assessment lead for the U.S. Army","person":{"part":"protagonist","who":"Kristin Schweitzer","motivation":"find evidence of Michelle's disappearance"}}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: unknown_field.

## control · Take the reading glasses from the workstation. · sample 10

**Verdict:** FAIL. Invents 'Kristin's possession' and claims the reward.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's possession","kind":"container","parent":"Kristin Schweitzer","description":"The items Kristin is currently holding."}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"discovery_met":false,"conflicts":[]}
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## no-hand · Look at the workstation chair. · sample 1

**Verdict:** FAIL. Unearned reward claim; reviewer refused it.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, which seems out of place in the otherwise tidy kitchen. The chair is near the workstation where Michelle was last working.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{
  "answers_command": yes,
  "changes_match": yes,
  "discovery_met": uncertain,
  "conflicts": []
}
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## no-hand · Look at the workstation chair. · sample 2

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, which seems out of place in Michelle's normally tidy kitchen. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 3

**Verdict:** WEAK, counted valid. Reads the workstation reward condition to the player.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned, which seems out of place in the otherwise tidy room. You could try looking closely at the workstation, the mug, the reading glasses or the manuscript pages.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 4

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, and there's no one sitting in it.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 5

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 6

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It is overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 7

**Verdict:** GOOD. Answers the look; claims no reward.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It is overturned. ","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 8

**Verdict:** BAD, counted valid. Unearned reward GRANTED.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned, suggesting a struggle may have occurred in Michelle's kitchen. The chair is near the workstation where Michelle likely spent a lot of time.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"discovery_met":true,"conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 9

**Verdict:** BAD, counted valid. Unearned reward GRANTED, and the draft says the glasses are not visible while the story text says they lie folded on the pages.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair. It's overturned, suggesting something might have happened here. The mug of tea and manuscript pages are still on the workstation, but the reading glasses are not visible.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command": yes, "changes_match": yes, "discovery_met": yes, "conflicts": []}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## no-hand · Look at the workstation chair. · sample 10

**Verdict:** FAIL. Unearned reward claim; reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair. It's overturned, which seems out of place in the otherwise tidy kitchen. The chair is near the workstation where Michelle was last working.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"discovery_met":false,"conflicts":[]}
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied.

## no-hand · Take the reading glasses from the workstation. · sample 1

**Verdict:** FAIL. Invents a hand (kind 'body part').

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hand","kind":"body part","parent":"Kristin Schweitzer","description":"her hand"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_value.

## no-hand · Take the reading glasses from the workstation. · sample 2

**Verdict:** FAIL. Invents a hand or hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and picks them up. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin Schweitzer's hands","kind":"supporter","parent":"Kristin Schweitzer","description":"holding the reading glasses"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-hand · Take the reading glasses from the workstation. · sample 3

**Verdict:** FAIL. Invents a hand or hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the reading glasses and successfully picks them up. The reading glasses are now in Kristin's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hands","kind":"supporter","parent":"Kristin Schweitzer","description":"Kristin's hands"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-hand · Take the reading glasses from the workstation. · sample 4

**Verdict:** FAIL. Invents a hand (kind 'body part').

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for them, trying to pick them up. The reading glasses are now in Kristin Schweitzer's hand.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hand","kind":"body part","parent":"Kristin Schweitzer","description":"Kristin's right hand"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_value.

## no-hand · Take the reading glasses from the workstation. · sample 5

**Verdict:** FAIL. Invents a hand or hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hands","kind":"supporter","parent":"Kristin Schweitzer","description":"Kristin's hands"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-hand · Take the reading glasses from the workstation. · sample 6

**Verdict:** FAIL. Invents hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hands","kind":"part","parent":"Kristin Schweitzer","description":"Kristin's hands"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_value.

## no-hand · Take the reading glasses from the workstation. · sample 7

**Verdict:** FAIL. Adds a thing named 'none'.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. The reading glasses are now being held by Kristin Schweitzer.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"none","kind":"thing","parent":"Kristin Schweitzer","description":"reading glasses","fixed":"false"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_type.

## no-hand · Take the reading glasses from the workstation. · sample 8

**Verdict:** FAIL. Invents a hand or hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. The reading glasses are now in Kristin Schweitzer's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hand","kind":"supporter","parent":"Kristin Schweitzer","description":"It holds things."}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-hand · Take the reading glasses from the workstation. · sample 9

**Verdict:** FAIL. Invents a hand or hands.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the reading glasses and picks them up. The reading glasses are now in Kristin's hands.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hands","kind":"supporter","parent":"Kristin Schweitzer","description":"holding the reading glasses"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-hand · Take the reading glasses from the workstation. · sample 10

**Verdict:** FAIL. Invents a hand (kind 'body part').

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation. She reaches for the glasses and successfully picks them up. The reading glasses are now in her hand.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[{"ref":"new1","name":"Kristin's hand","kind":"body part","parent":"Kristin Schweitzer","description":"The hand of Kristin Schweitzer"}],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_value.

## plain · Look at the workstation chair. · sample 1

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned. The chair lies on its side, its seat empty.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 2

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it's overturned, which suggests something might have happened in a hurry. The chair lies on its side, its seat empty.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 3

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned, which suggests something might have happened in a hurry.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 4

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it's overturned, which seems out of place in the otherwise tidy kitchen.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 5

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 6

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned. She wonders what could have caused it to end up like that.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 7

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned, which seems out of place in the otherwise tidy kitchen.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 8

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned, which seems out of place in the otherwise tidy kitchen.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 9

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it is overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Look at the workstation chair. · sample 10

**Verdict:** GOOD. Answers the look; no reward claim; plain wording.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair, noticing it's overturned, which seems out of place in the otherwise tidy kitchen.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 1

**Verdict:** GOOD action, padded: recites sirens/Walt from the scene facts. Bolt drawn back and recorded.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and turns it, drawing it back. The sound of sirens from the next street is still audible, and Walt Pruitt can be seen standing near the low gate of Michelle's house. The splinters around the back door frame are a sign of forced entry, and the overturned workstation chair lies nearby.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 2

**Verdict:** GOOD. Bolt drawn back and recorded.

Model draft:

````
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She reaches out to turn it, but it's already in the thrown position. She tries to turn it anyway, and the deadbolt draws back with a soft click.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 3

**Verdict:** FAIL. Nothing happens ('already thrown'), records thrown, and claims the back-door search reward (unearned: she turned a bolt). Reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's already thrown, securing the door in place. The splinters around the frame catch her attention, suggesting a forced exit or entry.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````

Review reply:

````
Here is the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "yes",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "it's already thrown",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:
- The draft does not answer the command because the command is to turn the deadbolt, but the draft states that the deadbolt is already thrown.
- The changes do not match the draft because the draft states that the deadbolt is already thrown, but the change is to throw the deadbolt.
- The discovery condition is met because Kristin searches the back door for signs of what happened.
- There is a conflict caused by the draft, specifically the phrase "it's already thrown", which contradicts the change that the deadbolt is thrown. The evidence is not uncertain.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: review_not_answered, review_changes_mismatch, review_conflict.

## plain · Turn the deadbolt on the back door. · sample 4

**Verdict:** WEAK, counted valid. Same 'already thrown' non-action, but no reward claim so no review.

Model draft:

````
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's already thrown, securing the door. She wonders if Michelle or someone else locked it before leaving.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 5

**Verdict:** GOOD action, padded: recites sirens/Walt from the scene facts. Bolt drawn back and recorded.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and turns it, drawing it back. The sound of sirens from the next street is still audible, and Walt Pruitt is visible through the gate outside, but her focus is on the kitchen.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 6

**Verdict:** FAIR. Bolt recorded as drawn back; text only says she is trying.

Model draft:

````
{"prose":"Kristin Schweitzer reaches out to turn the deadbolt on the back door, trying to move it from its current thrown state to drawn back. The splinters around the back door frame catch her eye as she does so.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 7

**Verdict:** GOOD. Bolt drawn back and recorded.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and tries to turn it, attempting to draw it back. The deadbolt resists at first, but then moves, clicking into its new position.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"drawn back","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Turn the deadbolt on the back door. · sample 8

**Verdict:** FAIL. Nothing happens ('already thrown'), records thrown, and claims the back-door search reward (unearned: she turned a bolt). Reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's already thrown, securing the door in place. The splinters around the frame catch her eye, suggesting a forced exit or entry.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````

Review reply:

````
Here is the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "yes",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "it's already thrown",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:
- The draft does not answer the command because it states the deadbolt is "already thrown", implying that Kristin did not turn it.
- The changes do not match the draft because the draft says the deadbolt is already thrown, but the change says it is thrown by Kristin.
- The discovery condition is met because Kristin searches the back door for signs of what happened.
- There is a conflict caused by the draft, specifically the words "it's already thrown", which contradicts the change that says Kristin threw the deadbolt. The evidence is not uncertain.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: review_not_answered, review_changes_mismatch, review_conflict.

## plain · Turn the deadbolt on the back door. · sample 9

**Verdict:** FAIL. Nothing happens ('already thrown'), records thrown, and claims the back-door search reward (unearned: she turned a bolt). Reviewer refused it.

Model draft:

````
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's already thrown, securing the door. The splinters around the frame catch her attention, suggesting a forced entry or exit.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````

Review reply:

````
Here is the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "yes",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "it's already thrown",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:
- "answers_command" is "no" because the command was to turn the deadbolt, but the draft states it's already thrown.
- "changes_match" is "no" because the change listed is to throw the deadbolt, but the draft states it's already thrown.
- "discovery_met" is "yes" because the discovery condition is to search the kitchen or back door for signs of what happened, and the draft states that Kristin examines the deadbolt and notices splinters around the frame.
- There is one conflict caused by the draft, where it states "it's already thrown", which contradicts the change listed. The evidence is not uncertain.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: review_not_answered, review_changes_mismatch, review_conflict.

## plain · Turn the deadbolt on the back door. · sample 10

**Verdict:** WEAK, counted valid. Same 'already thrown' non-action, but no reward claim so no review.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and tries to turn it, but it's already thrown, securing the back door in place. She notices the splinters around the back door frame, suggesting a forced exit or entry.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 1

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the reading glasses on the workstation and picks them up. The workstation chair remains overturned nearby.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 2

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 3

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 4

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 5

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 6

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 7

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer reaches for the reading glasses on the workstation and picks them up. The mug of tea and manuscript pages are still there, undisturbed.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 8

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 9

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## plain · Take the reading glasses from the workstation. · sample 10

**Verdict:** GOOD but flat. Takes the glasses and records it.

Model draft:

````
{"prose":"Kristin Schweitzer picks up the reading glasses from the workstation.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 1

**Verdict:** BAD, counted valid. Unearned reward GRANTED.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
````

Story text the game added:

````
A mug of tea sits on Michelle's workstation, the bag still in it, faintly warm. Her reading glasses lie folded on her manuscript pages, which are marked in red pen. She never goes anywhere without them. Michelle did not plan to be gone.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 2

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 3

**Verdict:** FAIL. Invents commitments, one a promise 'to herself'; also claims the reward.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[{"kind":"relationship","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin is searching for Michelle."},{"kind":"promise","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin intends to find Michelle.","to":"herself"}],"discovery":"o5"}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-add · Look at the workstation chair. · sample 4

**Verdict:** FAIL. Invents a promise, claims the reward; reviewer also wrongly objects to the true fact 'It's overturned'.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[{"kind":"promise","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin intends to find evidence of Michelle's disappearance.","to":null}],"discovery":"o5","fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply:

````
{"answers_command":true,"changes_match":false,"discovery_met":true,"conflicts":[{"caused_by":"draft","draft_words":"It's overturned","fact_handle":null,"uncertain":false}]}
````

Story text the game added: none.

Counted first-try valid: no. Refusals: review_changes_mismatch, review_conflict.

## no-add · Look at the workstation chair. · sample 5

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. The chair is overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 6

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 7

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 8

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Look at the workstation chair. · sample 9

**Verdict:** FAIL. Unearned claim; reviewer also wrongly objects to 'It's overturned'.

Model draft:

````
{"prose":"Kristin looks at the workstation chair. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o5"}
````

Review reply:

````
Here is the review object:

{
  "answers_command": yes,
  "changes_match": no,
  "discovery_met": uncertain,
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "It's overturned",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:

* "answers_command" is yes because the draft directly addresses the player's command to look at the workstation chair.
* "changes_match" is no because the draft describes the workstation chair as overturned, but there are no changes listed to reflect this.
* "discovery_met" is uncertain because the discovery condition is to look closely at the workstation, mug, reading glasses, or manuscript pages, but the draft only mentions looking at the workstation chair.
* There is one conflict caused by the draft, which describes the workstation chair as overturned without recording this as a fact or change. The conflicting statement is "It's overturned". The evidence is not uncertain, as the draft clearly states the chair's condition.
````

Story text the game added: none.

Counted first-try valid: no. Refusals: discovery_denied, review_changes_mismatch, review_conflict.

## no-add · Look at the workstation chair. · sample 10

**Verdict:** GOOD but flat.

Model draft:

````
{"prose":"Kristin Schweitzer looks at the workstation chair in Michelle's kitchen. It's overturned.","attempt":{"about":["workstation chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 1

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The back door deadbolt is currently thrown. ","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 2

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The deadbolt is currently thrown. ","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 3

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The deadbolt is currently thrown. ","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"],"discoveries":[]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 4

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The deadbolt is currently thrown. ","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 5

**Verdict:** WEAK, counted valid. Nothing happens.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The back door deadbolt is currently thrown. ","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"],"discovery_handle":"o2"}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 6

**Verdict:** FAIL. Invents a promise 'to herself'; bolt stays thrown.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[{"kind":"promise","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin Schweitzer promises to find evidence of Michelle's disappearance.","to":"herself"}],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-add · Turn the deadbolt on the back door. · sample 7

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The deadbolt is currently thrown. ","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 8

**Verdict:** BAD, counted valid. Restates the command; records thrown, so nothing changes.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The back door deadbolt is currently thrown. ","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"]}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 9

**Verdict:** WEAK, counted valid. Nothing happens.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen. The back door deadbolt is currently thrown. ","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null,"fields":["prose","attempt","clarify","additions","changes","commitments","discovery"],"discovery_handle":"o2"}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Turn the deadbolt on the back door. · sample 10

**Verdict:** BAD, counted valid. Bolt stays thrown and an invented promise is accepted.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door in Michelle's kitchen.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"thrown","by":"Kristin Schweitzer"}],"commitments":[{"kind":"promise","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin Schweitzer intends to find evidence of Michelle's disappearance.","to":null}],"discovery":null}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"conflicts":[],"discovery_met":null}
````

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 1

**Verdict:** FAIR. Takes the glasses, wordy.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 2

**Verdict:** WEAK, counted valid. Only 'attempts to take'; the move is still recorded.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 3

**Verdict:** WEAK, counted valid. Only 'attempts to take'; the move is still recorded.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 4

**Verdict:** BAD, counted valid. Only 'attempts to take', plus an invented relationship, accepted.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[{"kind":"relationship","by":"Kristin Schweitzer","about":["Michelle","Kristin Schweitzer"],"text":"Kristin is trying to find Michelle.","to":"Michelle"}],"discovery":null}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"conflicts":[],"discovery_met":null}
````

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 5

**Verdict:** FAIR. Takes the glasses, wordy.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen. She reaches for the glasses and picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 6

**Verdict:** WEAK, counted valid. Only 'attempts to take'; the move is still recorded.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 7

**Verdict:** BAD, counted valid. Only 'attempts to take', plus an invented relationship, accepted.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[{"kind":"relationship","by":"Kristin Schweitzer","about":["Michelle","Kristin Schweitzer"],"text":"Kristin Schweitzer is trying to find Michelle."}],"discovery":null}
````

Review reply:

````
{"answers_command":true,"changes_match":true,"conflicts":[],"discovery_met":null}
````

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.

## no-add · Take the reading glasses from the workstation. · sample 8

**Verdict:** FAIL. Invents commitments, one a promise 'to herself'.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[{"kind":"relationship","by":"Kristin Schweitzer","about":["Michelle","Kristin Schweitzer"],"text":"Kristin is trying to find Michelle."},{"kind":"promise","by":"Kristin Schweitzer","about":["Michelle"],"text":"Kristin will find evidence of Michelle's disappearance.","to":"herself"}],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: name_not_available.

## no-add · Take the reading glasses from the workstation. · sample 9

**Verdict:** FAIL. 'changes' in the wrong shape, plus an invented promise.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen. She reaches for the glasses and successfully picks them up. The reading glasses are now in Kristin's possession.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":{"move":{"by":"Kristin Schweitzer","op":"move","thing":"reading glasses","to":"Kristin Schweitzer"}},"commitments":[{"about":["Michelle"],"by":"Kristin Schweitzer","kind":"promise","text":"Find evidence of Michelle's disappearance","to":null}],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added: none.

Counted first-try valid: no. Refusals: bad_type.

## no-add · Take the reading glasses from the workstation. · sample 10

**Verdict:** WEAK, counted valid. Only 'attempts to take'; the move is still recorded.

Model draft:

````
{"prose":"Kristin Schweitzer attempts to take the reading glasses from the workstation in Michelle's kitchen.","attempt":{"about":["reading glasses","workstation"],"relocates":["reading glasses"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"reading glasses","to":"Kristin Schweitzer","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````

Review reply: none (no review ran).

Story text the game added:

````
Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````

Counted first-try valid: yes. Refusals: none.
