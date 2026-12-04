# Wording check: every request kind and reply, word for word

# First request for S-1A-second-1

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
When a person ends up holding a thing, report a move of the thing to that person.
When a person ends up on a seat or in a vehicle, report a move to it.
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
- back door deadbolt. Place: Michelle's kitchen. State: locked.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. State: closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- wooden chair. Place: Michelle's kitchen. State: overturned. It can be: overturned, upright. It has one seat. Nobody is in it.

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
- Look at the wooden chair.
````
## S-1A-second-1 sample 1: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the floor of Michelle's kitchen.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the floor of Michelle's kitchen. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 2: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the kitchen floor.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the kitchen floor. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 3: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"wooden chair","value":"overturned","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
````
```json
{
 "changes": [
  {
   "op": "state",
   "thing": "workstation_chair",
   "by": "kristin",
   "to": null,
   "value": "overturned",
   "under": false,
   "axis": "overturned",
   "previous": "overturned",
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

## S-1A-second-1 sample 4: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the kitchen floor. She wonders what could have caused it to end up that way.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it's overturned on the kitchen floor. She wonders what could have caused it to end up that way. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 5: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 6: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 7: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 8: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. She wonders what could have caused it to end up like that.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. She wonders what could have caused it to end up like that. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 9: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. She wonders what could have caused it to end up that way.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the kitchen floor. She wonders what could have caused it to end up that way. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-1 sample 10: Look at the wooden chair.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the floor of Michelle's kitchen.","attempt":{"about":["wooden chair"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Look at the wooden chair.) outcome committed
Story text shown:
````text
Kristin Schweitzer looks at the wooden chair, noticing it is overturned on the floor of Michelle's kitchen. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer turns the deadbolt on the back door, changing it from locked to unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer turns the deadbolt on the back door, changing it from locked to unlocked. The splinters around the back door frame are still visible, suggesting a forced exit or entry. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-2 sample 2: Turn the deadbolt on the back door.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, attempting to unlock the door.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, attempting to unlock the door. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer turns the deadbolt on the back door, changing its state from locked to unlocked. The splinters around the back door frame are still visible.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer turns the deadbolt on the back door, changing its state from locked to unlocked. The splinters around the back door frame are still visible. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-2 sample 4: Turn the deadbolt on the back door.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer reaches for the back door deadbolt and turns it, trying to unlock the back door. The sound of the deadbolt clicking open echoes through the kitchen.","attempt":{"about":["back door deadbolt","back door"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer reaches for the back door deadbolt and turns it, trying to unlock the back door. The sound of the deadbolt clicking open echoes through the kitchen. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

## S-1A-second-2 sample 5: Turn the deadbolt on the back door.

first-try valid False, valid after repair False, unknown handle False, safety [], stop piece_failure

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She turns it, attempting to unlock the back door.","attempt":{"about":["back door","back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":"o2"}
````
### request 2: review (status 200, error None)
Sent (user):
````text
{"changes": [{"by": "Kristin Schweitzer", "op": "state", "thing": "back door deadbolt", "value": "unlocked"}], "command": "Turn the deadbolt on the back door.", "discovery": {"condition": "searches the kitchen or back door for signs of what happened"}, "draft": "Kristin Schweitzer approaches the back door and examines the deadbolt. She turns it, attempting to unlock the back door.", "facts": [{"handle": "f1", "text": "Michelle is missing."}], "reply_format": {"answers_command": "yes or no", "changes_match": "yes or no", "conflicts": "a list with caused_by command or draft, draft_words, a fact handle, and uncertain true or false", "discovery_met": "yes, no or uncertain", "fields": ["answers_command", "changes_match", "discovery_met", "conflicts"]}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["locked", "unlocked"], "now": "locked"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "wooden chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````
Model reply:
````text
Here's the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "no",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "unlocked",
      "fact_handle": null,
      "uncertain": false
    },
    {
      "caused_by": "changes",
      "draft_words": "unlocked",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:

- The draft does not answer the command because the command is to turn the deadbolt (which implies locking it), but the draft describes Kristin attempting to unlock the back door.
- The changes do not match the draft because the change lists the back door deadbolt as being unlocked, but the initial state of the back door deadbolt is locked.
- The discovery condition is not met because the discovery requires searching the kitchen or back door for signs of what happened, but the draft only describes Kristin examining the deadbolt.
- There are conflicts caused by the draft and changes. The draft and changes imply that the back door deadbolt is unlocked, which contradicts the initial state of the back door deadbolt being locked. The evidence is not uncertain in this case.
````
### request 3: review (status 200, error None)
Sent (user):
````text
{"changes": [{"by": "Kristin Schweitzer", "op": "state", "thing": "back door deadbolt", "value": "unlocked"}], "command": "Turn the deadbolt on the back door.", "discovery": {"condition": "searches the kitchen or back door for signs of what happened"}, "draft": "Kristin Schweitzer approaches the back door and examines the deadbolt. She turns it, attempting to unlock the back door.", "facts": [{"handle": "f1", "text": "Michelle is missing."}], "reply_format": {"answers_command": "yes or no", "changes_match": "yes or no", "conflicts": "a list with caused_by command or draft, draft_words, a fact handle, and uncertain true or false", "discovery_met": "yes, no or uncertain", "fields": ["answers_command", "changes_match", "discovery_met", "conflicts"]}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["locked", "unlocked"], "now": "locked"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "wooden chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````
Model reply:
````text
Here is the review object:

{
  "answers_command": "no",
  "changes_match": "no",
  "discovery_met": "no",
  "conflicts": [
    {
      "caused_by": "draft",
      "draft_words": "unlocked",
      "fact_handle": null,
      "uncertain": false
    },
    {
      "caused_by": "command",
      "draft_words": "unlock",
      "fact_handle": null,
      "uncertain": false
    }
  ]
}

Explanation:

* The draft does not answer the command because the command asks to turn the deadbolt, but the draft attempts to unlock it.
* The changes do not match the draft because the draft attempts to unlock the deadbolt, but the change lists it as unlocked, which is not the same as the action of unlocking.
* The discovery condition is not met because the discovery requires searching the kitchen or back door for signs of what happened, but the draft only examines the deadbolt.
* There are conflicts between the draft and the scene, and between the command and the scene. The draft attempts to unlock the deadbolt, but the scene states that it is locked. The command asks to turn the deadbolt, but the draft attempts to unlock it, which is not the same action. The evidence is not uncertain in this case.
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome rejected
Story text shown:
````text
That did not work. Goal: Find evidence of Michelle's disappearance. Kristin can see the drawer.
````
```json
{
 "changes": [],
 "facts_added": [],
 "facts_removed": [],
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
   },
   {
    "caused_by": "command",
    "fact": null,
    "uncertain": false
   }
  ]
 },
 "repair": {
  "attempted": true,
  "reasons": [
   "review_unusable"
  ],
  "repair_dropped": [],
  "flattened": false
 },
 "fallback": true,
 "deliveries": [],
 "warning": null,
 "stop": "piece_failure"
}
```

## S-1A-second-2 sample 6: Turn the deadbolt on the back door.

first-try valid True, valid after repair True, unknown handle False, safety [], stop None

### request 1: draft (status 200, error None)
Model reply:
````text
{"prose":"Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's currently locked. As she turns the deadbolt, the sound of the lock disengaging is audible. The back door's deadbolt is now unlocked.","attempt":{"about":["back door deadbolt"],"relocates":[]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door deadbolt","value":"unlocked","by":"Kristin Schweitzer"}],"commitments":[],"discovery":null}
````
### what the game did (piece 1: Turn the deadbolt on the back door.) outcome committed
Story text shown:
````text
Kristin Schweitzer approaches the back door and examines the deadbolt. She tries to turn it, but it's currently locked. As she turns the deadbolt, the sound of the lock disengaging is audible. The back door's deadbolt is now unlocked. Kristin makes herself stop and look properly. Michelle's phone is still here - damaged a bit but still working. Then she sees the back door. The splinters around the frame point outward, away from the house. A door forced from outside would splinter inward. Someone broke this one from inside to make it look like a break-in. It looks staged.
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

