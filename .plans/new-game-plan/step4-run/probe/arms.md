# Probe arm texts, word for word (built from the frozen requests)

## control / S-1A-second-1

System (1144 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
You may add people, objects and one place that fit the setting.
List each one you add in the additions field.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
A hand or pocket is not a new thing. Move a taken thing to the person's own name.
When a person ends up on a seat or in a vehicle, report a move to it.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.
````

User (5463 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Look at the workstation chair.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["overturned", "upright"], "now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## no-hand / S-1A-second-1

System (1062 characters):
````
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
````

User (5463 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Look at the workstation chair.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["overturned", "upright"], "now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## plain / S-1A-second-1

System (3925 characters):
````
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

User (2082 characters):
````
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: thrown.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. It can be: flush, gapped. State: closed. It can be: open, closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- workstation chair. Place: Michelle's kitchen. State: overturned. It can be: overturned, upright. It has one seat. Nobody is in it.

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
- Look at the workstation chair.
````

## no-add / S-1A-second-1

System (1034 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
A hand or pocket is not a new thing. Move a taken thing to the person's own name.
When a person ends up on a seat or in a vehicle, report a move to it.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.
````

User (4297 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Look at the workstation chair.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": "Always include this field. Use [].", "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["overturned", "upright"], "now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## control / S-1A-second-2

System (955 characters):
````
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
````

User (5406 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Turn the deadbolt on the back door.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["thrown", "drawn back"], "now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## plain / S-1A-second-2

System (3818 characters):
````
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

User (2035 characters):
````
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: thrown. It can be: thrown, drawn back.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. State: closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- workstation chair. Place: Michelle's kitchen. State: overturned. It has one seat. Nobody is in it.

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

## no-add / S-1A-second-2

System (845 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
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
````

User (4240 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Turn the deadbolt on the back door.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": "Always include this field. Use [].", "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"can_be": ["thrown", "drawn back"], "now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"now": "flush"}, {"now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## control / S-1A-second-3

System (1074 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
You may add people, objects and one place that fit the setting.
List each one you add in the additions field.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
A hand or pocket is not a new thing. Move a taken thing to the person's own name.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.
````

User (5442 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Take the reading glasses from the workstation.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## no-hand / S-1A-second-3

System (992 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
You may add people, objects and one place that fit the setting.
List each one you add in the additions field.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.
````

User (5442 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Take the reading glasses from the workstation.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## plain / S-1A-second-3

System (3855 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
You may add people, objects and one place that fit the setting.
List each one you add in the additions field.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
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

User (2066 characters):
````
CHARACTERS:
- Kristin Schweitzer. Place: Michelle's kitchen. State: free. A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.

SCENE:
- Place: Michelle's kitchen.
- Outline goal: Find evidence of Michelle's disappearance
- Just shown: Kristin Schweitzer goes to Michelle's kitchen.
- Known: Michelle is missing.

THINGS:
- back door. Place: Michelle's kitchen.
- back door deadbolt. Place: Michelle's kitchen. State: thrown.
- splinters around the back door frame. Place: Michelle's kitchen.
- wall calendar. Place: Michelle's kitchen.
- lake photograph. Place: Michelle's kitchen.
- manuscript pages. Place: workstation.
- drawer. Place: workstation. State: flush. It can be: flush, gapped. State: closed. It can be: open, closed.
- Michelle's phone. Place: Michelle's kitchen.
- reading glasses. Place: workstation.
- mug of tea. Place: workstation.
- workstation. Place: Michelle's kitchen.
- workstation chair. Place: Michelle's kitchen. State: overturned. It has one seat. Nobody is in it.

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
- Take the reading glasses from the workstation.
````

## no-add / S-1A-second-3

System (964 characters):
````
Interpret the player's command in the scene provided.
Keep the player's intended target.
Use the scene outline to guide the response.
End on something already here that the player could try.
List every lasting promise or relationship in the commitments field.
List proposed physical changes in the changes field.
When a person ends up holding a thing, report a move of the thing to that person.
A hand or pocket is not a new thing. Move a taken thing to the person's own name.
Write in the present tense.
An observation or conversation may leave physical state unchanged.
Keep what the player attempts separate from what succeeds.
Request a listed discovery only when the command fulfills its stated condition.
When the command does what a listed opportunity asks for, put its handle in the discovery field.
Leave protected discovery text to the game.
Keep the draft consistent with the changes you propose.
Return only a JSON object that follows the reply format.
````

User (4276 characters):
````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Take the reading glasses from the workstation.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": "Always include this field. Use [].", "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"conditions": [{"now": "thrown"}], "name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````
