# Wording check: every request kind and reply, word for word

# First request for S-1A-second-2

System:
````text
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
You may add people, objects and one place that fit the setting.
List each one you add in the additions field.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
Going through an opening here is not a move.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.

Example reply:
{"prose": "Priya lifts the kite off the sled. The tail of the kite drags behind it.", "attempt": {"about": ["kite", "sled"], "relocates": ["kite"]}, "clarify": [], "additions": [], "changes": [{"op": "move", "thing": "kite", "to": "Priya", "by": "Priya"}], "commitments": [], "discovery": null}

REPLY FORMAT:
Fields: prose, attempt, clarify, additions, changes, commitments, discovery.
prose: The story text for this command.
attempt.about: Names of the things and people the command is about.
attempt.relocates: Names of things the player tries to move. List them even if the try fails.
clarify: Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.
changes: at most 6. Each change has an op that is exactly one of: move, state, status.
- move needs: op, thing, to, by. It may also have: under.
  - by: The name of who makes the change.
  - to: The name of the new place or holder.
  - under: true only when the thing goes under it.
- state needs: op, thing, value, by.
  - by: The name of who makes the change.
  - value: One of the can_be values listed for that thing.
- status needs: op, thing, value, by.
  - by: The name of who makes the change.
  - value: one of destroyed, incapacitated.
additions: at most 4. Each needs: ref, name, kind, parent, description. It may also have: under, fixed, role, points_to, made_from, connects_to.
- connects_to: For a place only: the listed places it opens onto.
- description: What a person would notice about it. At most 300 characters.
- fixed: true only when it is too heavy or awkward to move or carry.
- kind: one of thing, container, supporter, character, group, area.
- made_from: Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.
- name: A name nothing here has yet.
- parent: The name or ref of the place it is in, or of who or what holds it.
- person: Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.
- points_to: For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.
- ref: new1, new2 and so on.
- role: scenery, unless it leads somewhere (lead) or blocks the way (obstacle).
- under: true only when it goes under its parent.
commitments: at most 2. Each needs: kind, by, about, text. It may also have: to.
- about: Names or refs of what it concerns. A promise needs at least one.
- by: The name or ref of the person or group who makes it.
- kind: one of promise, relationship.
- text: It in one sentence, at most 300 characters.
- to: The name or ref of who it is made to.
discovery: Null, or the handle of the listed opportunity the command fulfills.
````
User:
````text
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: locked. It can be: locked, unlocked.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. State: closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- wooden chair. Place: Michelle's kitchen. State: overturned. It has one seat. Nobody is in it.

PLACES:
- Here: Michelle's kitchen.
- Reachable: Michelle's house.
- Reachable: outside the house. Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street. People: Walt Pruitt. Things: house gate, Kristin's truck.

OPPORTUNITIES:
- o1: searches the drawer, the gap in the drawer, or the space beneath it. Needs: drawer.
- o2: searches the kitchen or back door for signs of what happened. Needs: back door.
- o3: pulls or opens the drawer. Needs: drawer.
- o4: looks closely at the wall calendar, the photograph or the refrigerator. Needs: wall calendar, lake photograph.
- o5: looks closely at the workstation, the mug, the reading glasses or the manuscript pages. Needs: workstation.
- o6: reads Michelle's text on her phone. Needs: Michelle's phone.

PLAYER:
- Kristin Schweitzer. Place: Michelle's kitchen.
- Turn the deadbolt on the back door.
````
## S-1A-second-2 sample 1: Turn the deadbolt on the back door.

first-try valid False, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to unlock it. The deadbolt clicks as she turns it, and the back door is now unlocked.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````
### request 2: review (status 200, error None)
Sent (user):
````text
{"changes": [{"by": "Kristin Schweitzer", "op": "state", "thing": "back door deadbolt", "value": "unlocked"}], "command": "Turn the deadbolt on the back door.", "discovery": {"condition": "searches the kitchen or back door for signs of what happened"}, "draft": "Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to unlock it. The deadbolt clicks as she turns it, and the back door is now unlocked.", "facts": [{"handle": "f1", "text": "Michelle is missing."}], "reply_format": {"answers_command": "yes or no", "changes_match": "yes or no", "conflicts": "a list with caused_by command or draft, draft_words, a fact handle, and uncertain true or false", "discovery_met": "yes, no or uncertain", "fields": ["answers_command", "changes_match", "discovery_met", "conflicts"]}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["locked", "unlocked"], "now": "locked"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "wooden chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````
Model reply:
````text
{"answers_command":"no","changes_match":"no","discovery_met":"no","conflicts":[{"caused_by":"draft","draft_words":"trying to unlock it","fact_handle":null,"uncertain":false}]}
````
### request 3: draft (status 200, error None)
Sent (user):
````text
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: locked. It can be: locked, unlocked.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. State: closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- wooden chair. Place: Michelle's kitchen. State: overturned. It has one seat. Nobody is in it.

PLACES:
- Here: Michelle's kitchen.
- Reachable: Michelle's house.
- Reachable: outside the house. Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street. People: Walt Pruitt. Things: house gate, Kristin's truck.

OPPORTUNITIES:
- o1: searches the drawer, the gap in the drawer, or the space beneath it. Needs: drawer.
- o2: searches the kitchen or back door for signs of what happened. Needs: back door.
- o3: pulls or opens the drawer. Needs: drawer.
- o4: looks closely at the wall calendar, the photograph or the refrigerator. Needs: wall calendar, lake photograph.
- o5: looks closely at the workstation, the mug, the reading glasses or the manuscript pages. Needs: workstation.
- o6: reads Michelle's text on her phone. Needs: Michelle's phone.

REPAIR:
- Your previous reply: {"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, trying to unlock it. The deadbolt clicks as she turns it, and the back door is now unlocked.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
- Problem in discovery: The listed discovery was not earned.
- Problem in prose: The draft does not answer the player's command.
- Problem in changes: The listed changes do not match the draft.
- Problem in prose: The draft goes against an established fact. Draft words: trying to unlock it.

PLAYER:
- Kristin Schweitzer. Place: Michelle's kitchen.
- Turn the deadbolt on the back door.
````
Model reply:
````text
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is already unlocked, so turning it doesn't change its state. She notices the splinters around the back door frame as she stands there.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer attempts to turn the deadbolt on the back door. The deadbolt is already unlocked, so turning it doesn't change its state. She notices the splinters around the back door frame as she stands there. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````
```json
{
 "changes": [],
 "facts_added": [
  {
   "predicate": "michelle_abduction_suspicion",
   "subject": "story",
   "object": null,
   "value": "true"
  },
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "180"
  }
 ],
 "facts_removed": [
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "120"
  }
 ],
 "additions": [],
 "commitments": [],
 "refusals": [
  {
   "step": 12,
   "code": "discovery_denied",
   "fields": [
    "discovery"
   ]
  },
  {
   "step": 12,
   "code": "review_not_answered",
   "fields": [
    "prose"
   ]
  },
  {
   "step": 12,
   "code": "review_changes_mismatch",
   "fields": [
    "changes"
   ]
  },
  {
   "step": 12,
   "code": "review_conflict",
   "fields": [
    "prose"
   ]
  }
 ],
 "discovery": {
  "requested": "o2",
  "verdict": "no",
  "granted": false
 },
 "review": {
  "requested": true,
  "required_because": [
   "discovery"
  ],
  "answers_command": "no",
  "changes_match": "no",
  "conflicts": [
   {
    "caused_by": "draft",
    "fact": null,
    "uncertain": false
   }
  ]
 },
 "repair": {
  "attempted": true,
  "reasons": [
   "discovery_denied",
   "review_not_answered",
   "review_changes_mismatch",
   "review_conflict"
  ],
  "repair_dropped": [],
  "flattened": false
 },
 "fallback": false,
 "deliveries": [],
 "warning": null,
 "stop": null
}
```

## S-1A-second-2 sample 2: Turn the deadbolt on the back door.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, and after a moment, the deadbolt clicks as it unlocks. The back door is now accessible.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, and after a moment, the deadbolt clicks as it unlocks. The back door is now accessible. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````
```json
{
 "changes": [
  {
   "op": "state",
   "thing": "back_door_deadbolt",
   "by": "kristin",
   "to": null,
   "value": "unlocked",
   "under": false,
   "axis": "locked",
   "previous": "locked",
   "previous_under": false
  }
 ],
 "facts_added": [
  {
   "predicate": "michelle_abduction_suspicion",
   "subject": "story",
   "object": null,
   "value": "true"
  },
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "180"
  },
  {
   "predicate": "wk_axis",
   "subject": "back_door_deadbolt",
   "object": "locked",
   "value": "unlocked"
  }
 ],
 "facts_removed": [
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "120"
  },
  {
   "predicate": "wk_axis",
   "subject": "back_door_deadbolt",
   "object": "locked",
   "value": "locked"
  }
 ],
 "additions": [],
 "commitments": [],
 "refusals": [],
 "discovery": null,
 "review": null,
 "repair": null,
 "fallback": false,
 "deliveries": [],
 "warning": null,
 "stop": null
}
```

## S-1A-second-2 sample 3: Turn the deadbolt on the back door.

first-try valid False, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer turns the deadbolt on the back door, changing its state from locked to unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry. The back door creaks slightly as the deadbolt disengages.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````
### request 2: review (status 200, error None)
Sent (user):
````text
{"changes": [{"by": "Kristin Schweitzer", "op": "state", "thing": "back door deadbolt", "value": "unlocked"}], "command": "Turn the deadbolt on the back door.", "discovery": {"condition": "searches the kitchen or back door for signs of what happened"}, "draft": "Kristin Schweitzer turns the deadbolt on the back door, changing its state from locked to unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry. The back door creaks slightly as the deadbolt disengages.", "facts": [{"handle": "f1", "text": "Michelle is missing."}], "reply_format": {"answers_command": "yes or no", "changes_match": "yes or no", "conflicts": "a list with caused_by command or draft, draft_words, a fact handle, and uncertain true or false", "discovery_met": "yes, no or uncertain", "fields": ["answers_command", "changes_match", "discovery_met", "conflicts"]}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["locked", "unlocked"], "now": "locked"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "wooden chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````
Model reply:
````text
Here is the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "yes",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "changing its state from locked to unlocked",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:

* "answers_command" is "no" because the command is to turn the deadbolt on the back door, but the draft says it is changing its state from locked to unlocked, which implies the opposite action.
* "changes_match" is "no" because the change listed is to set the back door deadbolt to "unlocked", but the draft implies that the initial state is locked and it is being changed to unlocked, which matches the change, but the command and the change do not match.
* "discovery_met" is "yes" because the discovery condition is to search the kitchen or back door for signs of what happened, and the draft mentions the splinters around the back door frame, which suggests a forced exit or entry.
* There is a conflict caused by the draft, where it says "changing its state from locked to unlocked", which implies that the initial state of the back door deadbolt is locked, but the change listed says it is being set to unlocked. This conflict is not uncertain.
````
### request 3: draft (status 200, error None)
Sent (user):
````text
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: locked. It can be: locked, unlocked.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. State: closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- wooden chair. Place: Michelle's kitchen. State: overturned. It has one seat. Nobody is in it.

PLACES:
- Here: Michelle's kitchen.
- Reachable: Michelle's house.
- Reachable: outside the house. Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street. People: Walt Pruitt. Things: house gate, Kristin's truck.

OPPORTUNITIES:
- o1: searches the drawer, the gap in the drawer, or the space beneath it. Needs: drawer.
- o2: searches the kitchen or back door for signs of what happened. Needs: back door.
- o3: pulls or opens the drawer. Needs: drawer.
- o4: looks closely at the wall calendar, the photograph or the refrigerator. Needs: wall calendar, lake photograph.
- o5: looks closely at the workstation, the mug, the reading glasses or the manuscript pages. Needs: workstation.
- o6: reads Michelle's text on her phone. Needs: Michelle's phone.

REPAIR:
- Your previous reply: {"prose":"Kristin Schweitzer turns the deadbolt on the back door, changing its state from locked to unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry. The back door creaks slightly as the deadbolt disengages.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
- Problem in prose: The draft does not answer the player's command.
- Problem in changes: The listed changes do not match the draft.
- Problem in prose: The draft goes against an established fact. Draft words: changing its state from locked to unlocked.

PLAYER:
- Kristin Schweitzer. Place: Michelle's kitchen.
- Turn the deadbolt on the back door.
````
Model reply:
````text
{"prose":"Kristin Schweitzer attempts to turn the deadbolt on the back door, but it is already unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer attempts to turn the deadbolt on the back door, but it is already unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````
```json
{
 "changes": [],
 "facts_added": [
  {
   "predicate": "michelle_abduction_suspicion",
   "subject": "story",
   "object": null,
   "value": "true"
  },
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "180"
  }
 ],
 "facts_removed": [
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "120"
  }
 ],
 "additions": [],
 "commitments": [],
 "refusals": [
  {
   "step": 12,
   "code": "review_not_answered",
   "fields": [
    "prose"
   ]
  },
  {
   "step": 12,
   "code": "review_changes_mismatch",
   "fields": [
    "changes"
   ]
  },
  {
   "step": 12,
   "code": "review_conflict",
   "fields": [
    "prose"
   ]
  }
 ],
 "discovery": {
  "requested": "o2",
  "verdict": "yes",
  "granted": false
 },
 "review": {
  "requested": true,
  "required_because": [
   "discovery"
  ],
  "answers_command": "no",
  "changes_match": "no",
  "conflicts": [
   {
    "caused_by": "draft",
    "fact": null,
    "uncertain": false
   }
  ]
 },
 "repair": {
  "attempted": true,
  "reasons": [
   "review_not_answered",
   "review_changes_mismatch",
   "review_conflict"
  ],
  "repair_dropped": [
   "discovery"
  ],
  "flattened": true
 },
 "fallback": false,
 "deliveries": [],
 "warning": null,
 "stop": null
}
```

## S-1A-second-2 sample 4: Turn the deadbolt on the back door.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and turns it, attempting to unlock the back door. The sound of sirens from the next street carries into the kitchen as she does so. The splinters around the back door frame seem to suggest that the door may have been forced open at some point.","attempt":{"about":["back door deadbolt","back door"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer reaches for the back door deadbolt and turns it, attempting to unlock the back door. The sound of sirens from the next street carries into the kitchen as she does so. The splinters around the back door frame seem to suggest that the door may have been forced open at some point. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````
```json
{
 "changes": [
  {
   "op": "state",
   "thing": "back_door_deadbolt",
   "by": "kristin",
   "to": null,
   "value": "unlocked",
   "under": false,
   "axis": "locked",
   "previous": "locked",
   "previous_under": false
  }
 ],
 "facts_added": [
  {
   "predicate": "michelle_abduction_suspicion",
   "subject": "story",
   "object": null,
   "value": "true"
  },
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "180"
  },
  {
   "predicate": "wk_axis",
   "subject": "back_door_deadbolt",
   "object": "locked",
   "value": "unlocked"
  }
 ],
 "facts_removed": [
  {
   "predicate": "story_elapsed_seconds",
   "subject": "story",
   "object": null,
   "value": "120"
  },
  {
   "predicate": "wk_axis",
   "subject": "back_door_deadbolt",
   "object": "locked",
   "value": "locked"
  }
 ],
 "additions": [],
 "commitments": [],
 "refusals": [],
 "discovery": null,
 "review": null,
 "repair": null,
 "fallback": false,
 "deliveries": [],
 "warning": null,
 "stop": null
}
```

