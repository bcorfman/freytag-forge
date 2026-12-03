# Prompts that worked and failed here before (2026-12-02)

Part of [the new game plan](../new-game-plan.md). Free: Git history and saved records only. All prompt text is copied by script.

## Findings

- **The old narrator prompt that worked was not short.** It had 28 text lines against 18 now. It differed in shape: plain-text sections, one filled example of a reply, and a smaller job.
- **The current request is JSON.** The user message is 5407 characters, of which the reply format description is about 2729 (50%). The working one was 3396 characters of plain text.
- **Fixes that won mostly removed or added material.** Added rules mostly lost.
- **Line count alone did not track gate S.** Lighthouse requests carried 15-16 lines at 3/6 and 5/6 first-try, and 16-18 lines at 6/6; parser and scorer changes between rounds confound this.

## Single changes, from the record

| Change | Kind | Result |
|---|---|---|
| `09e1d981` removed "If a thing is overturned, show someone set it upright." and "Only then show them sit on it or use it." | removal | seating steps narrated in order 12/12, was 6/8 |
| 3A captives talk line sent only when someone addresses them | removal | hijacked turns 20/20 to 0/20 (my 2026-09-30 note) |
| 2B closing sentence dropped from appended text | removal | doubled sentence 8/8 to 0/8 |
| 3A: "Michelle is beside the captives." added to the scene (the plot's own sentence) | material | invented woman 11/12 to 0/12 |
| 3B.2 plot sentence added to SCENE | material | 15/15, was 4/15 (my 2026-09-30 note) |
| `d4f02256` rules rewritten in plain words, naming the actual owner | wording | openings naming the owner 8/10 to 20/20 |
| "When the player talks to someone, that person answers." | rule | won: 10/15 against 5/15 |
| go-into-a-place, plain-corridor, copy-refers rules | rules | lost (go-into-a-place 1/15 against 4/15) |
| Outcome screen 4: added "- Michelle's phone. Held by: Kristin." | material that names a thing | the model brought the phone up unasked 18/24, was 0/24 |
| "A hand or pocket is not a new thing. ..." (this step) | rule that names the thing | invented hand or pocket on the kitchen glasses 4/6, was 2/6 (small samples) |
| `75f3fd0b` simplified **judge** prompt | simplification | "steadier but more lenient, not adopted": simpler is not free |

## The current request against these

| Part | Precedent says |
|---|---|
| Hand or pocket line | Remove it. It names the thing, two demands in one line, and did not help. |
| "You may add people, objects and one place..." plus the additions format, sent on a plain take | Likely pull toward inventing a hand. No trigger limits it. Limiting it touches your rule that the model may invent: your call. |
| Discovery: two lines and the field text | Said three times. The chair reward is the trade the R2 risk note predicted. |
| Reply format as a schema description | The old narrator prompts showed one filled example reply instead. |
| "End on something already here that the player could try." next to the visible reward conditions | Guess, untested: may cause drafts to read a reward condition back to the player. |
| Reviewer shown the reward text | Fix by removing it from the "was it earned" question. |
| Deadbolt state not sent | Fix by adding material. |

## Example 1, worked: old narrator, 3A, 2026-11-04 (`richer-3a-probe/candidate-run2`)

That run: scene left by the earned route 4/4, no rejected turns; one echo defect remained (2/4).

System:

````
You are the narrator of an interactive Adventure / Conspiracy Thriller roleplay. Follow the CHARACTERS, SCENE and CONSTRAINTS sections in the message that follows.
Make the roleplay realistic, with realistic character behaviors, personalities and motivations.
The player is Kristin.
Show what happens right after the player acts.
Use only what the SCENE section tells you.
Use the places and details the story gives you.
Each thing starts at the place THINGS gives it.
Finish each action the player gives.
A thing the player holds is in their hand until the story puts it away.
When the player gives a thing to someone, that person takes it.
When the player talks to someone, that person answers.
Only show Kristin doing what the player said.
Do not make up new objects, clues, or things inside containers.
Everything in the SCENE section is true, but the player finds a clue only when their action reaches it.
A character may only say what you were told that character can say.
Never write IDs or story bookkeeping into the prose.
Do not copy sentences from the SCENE section.
Do not say anything that goes against the SCENE section.
Do not repeat the request's labels back.
Describe each scene in 2-3 paragraphs of 2-3 short sentences, then stop immediately.
Every paragraph uses the kind narration. Put spoken words inside the paragraph, in quotation marks. Do not use any other kind.
Write each paragraph as one segment and return only JSON in this form:
{"segments":[{"kind":"narration","text":"She picks up the lantern. She carries it out to the porch."},{"kind":"narration","text":"She lights it with a match, and it glows with a warm light."}],"selected_knowledge_ids":[],"item_facts":{"lantern":{"held_by":"Kristin","condition":["lit"]},"Kristin":{"place":"porch"}}}
Every time your story moves or changes a thing, or puts a new thing in a place, add that thing to item_facts. Use where it is when the story ends.
When Kristin goes to a new place, add Kristin to item_facts with the place where Kristin is when the story ends.
Kristin starts this turn at the place PLAYER gives. Do not have Kristin walk there again.
Give only what changed. For "place", give the name of the thing or place where it is now. If a person holds it, give "held_by" with that person's name. Use "condition" for up to two short phrases.
Example: if Kristin picks up a lantern and lights it, the lantern is {"held_by": "Kristin", "condition": ["lit"]}.
If a thing is under something, add "under": true, like {"place": "table", "under": true}.
````

User:

````
CHARACTERS:
- Kristin Schweitzer is a 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories. She wants to find her best friend, Michelle.
- Dr. Michelle McGehee is a 48-year-old molecular biology and biotechnology researcher and author who is thoughtful, determined, and private. She is Kristin's closest friend; Kristin alone calls her "Shelly", while everyone else addresses her as Dr. McGehee.
- Brandon Corfman is a 54-year-old former software developer who now lives as an isolated conspiracy researcher estranged from his family. His warnings about a shadow emergency program were widely dismissed before the disappearances. He helps Kristin, though he is guarded about his own past.
- Rebecca Jenkins: Charles's 56-year-old wife and the chief executive of a biotechnology and defense contractor. She is exacting and technically capable.

SCENE:
- The detention sector: rows of holding blocks, scattered stolen radios, and captives who are alert rather than passive. Security is tightening around the lower levels.
- What presses on Kristin now: Reach Michelle and join the uprising
- medical level
- neurological experiments
- behavioral experiments
- short-term memory
- targeted stimulation
- false recollections
- Kristin reaches Michelle alive, and the two share one unhurried moment before Michelle returns to directing prisoners through stolen radios and coded announcements.
- Michelle shares one unhurried moment with Kristin, then explains that freeing this block means little without exposing the other sites.
- Reaching Michelle and supporting the uprising are immediate priorities.

THINGS:
- Kristin. Place: detention level. With Kristin: Brandon.
- medical level. This is a place.

CONSTRAINTS:
- Dr. Michelle McGehee may say this aloud: Kristin reaches Michelle alive, and the two share one unhurried moment before Michelle returns to directing prisoners through stolen radios and coded announcements.
- Dr. Michelle McGehee may say this aloud: Michelle shares one unhurried moment with Kristin, then explains that freeing this block means little without exposing the other sites.
- Brandon Corfman may say this aloud: Kristin reaches Michelle alive, and the two share one unhurried moment before Michelle returns to directing prisoners through stolen radios and coded announcements.
- Brandon Corfman may say this aloud: Michelle shares one unhurried moment with Kristin, then explains that freeing this block means little without exposing the other sites.
- Imprisoned senior official may say this aloud: Kristin reaches Michelle alive, and the two share one unhurried moment before Michelle returns to directing prisoners through stolen radios and coded announcements.
- Imprisoned senior official may say this aloud: Michelle shares one unhurried moment with Kristin, then explains that freeing this block means little without exposing the other sites.
- Right after your story, the game will add this: Michelle shows Kristin the medical level. The prisoners were subjected to memory, compliance, and resistance experiments. The senior official waits among the government prisoners.
- Write only what leads up to it. Do not have Kristin find anything else.

PLAYER:
- Kristin. Place: detention level.
- Enter the medical level.
````

## Example 2, replaced: tagged format before `f0f7caa0` (a bench fixture; the commit measured no before/after)

System:

````
<rule>Narrate the concrete immediate consequence of the player's action.</rule>
<rule>Ground narration in the scene and knowledge context.</rule>
<rule>Use the authored place, texture, and physical detail.</rule>
<rule>Answer what the player actually did.</rule>
<rule>Never invent durable evidence, physical objects, items, or container contents.</rule>
<rule>Treat the authored entry_text and beat details as already true.</rule>
<rule>A grounding ID may name only committed knowledge or the selected candidate.</rule>
<rule>Never ground on a candidate you did not select.</rule>
<rule>Dialogue may use only its speaker's sayable knowledge.</rule>
<rule>Select at most one candidate ID in selected_knowledge_ids.</rule>
<rule>A selected candidate must be conveyed by one readable segment, and that segment must carry its ID in grounding_ids.</rule>
<rule>A candidate with neither a statement nor a must_convey group cannot be selected.</rule>
<rule>Leave selected_knowledge_ids empty when no candidate fits what just happened.</rule>
<rule>Narrating a reveal without selecting it stalls the story.</rule>
<rule>Never write source IDs, events, operations, facts, or transitions as prose.</rule>
<rule>Return one paragraph per segment, roughly 30 to 55 words, with at most 5 segments.</rule>
<rule>Never reuse a beat's sentences.</rule>
<rule>Never contradict authored text.</rule>
<rule>Never echo the request fields.</rule>
<output_example>{"segments":[{"kind":"narration","text":"The drawer sticks, then gives. Inside, under a curl of packing tape, her fingers find the flat edge of something that was never meant to be seen from above, and the kitchen behind her goes very quiet."},{"kind":"narration","text":"She works it loose and turns it over in the light from the window. The plastic is scuffed at one corner, as though it had been pressed into place in a hurry, and the initials carved into the drawer front suddenly read less like affection than instruction."}],"selected_knowledge_ids":[]}</output_example>
````

User:

````
<scene_id>1A</scene_id>
<phase>exposition</phase>
<situation>Kristin has reached Michelle’s house after a slow, emergency-clogged drive. Michelle has not answered her calls or her early-morning text, and her undamaged phone is lying on the kitchen floor. Her laptop and work bag are gone, while the back door frame shows recent damage. Kristin needs to find out where her friend went. Her work area - the desk, the drawers, the places she kept her research - has not been searched yet.</situation>
<pressure>Find evidence of Michelle's disappearance</pressure>
<entry_text>Michelle's text came in a little after 4:00am. It came in during all the other emergency alerts, and Kristin had missed it by minutes. Trying to call Michelle back was hopeless - calls stopped going through. Kristin jumped in her truck with the idea of getting to her best friend's house quickly, but that proved impossible. Police cars, ambulances, and fire trucks were deployed everywhere, causing traffic jams that made her drive take forever.</entry_text>
<beat_title>Michelle Is Gone</beat_title>
<beat_detail>kitchen floor phone</beat_detail>
<beat_detail>missing laptop and work bag</beat_detail>
<beat_detail>overturned workstation chair</beat_detail>
<beat_detail>forced back door</beat_detail>
<beat_detail>KMS initials in drawer</beat_detail>
<beat_job>Dramatize this world state only as far as the player's action reaches; never reproduce its wording.</beat_job>
<known id="k_scene_1a_entry">The house is quiet, Michelle is missing, and her phone remains on the kitchen floor.</known>
<candidate id="k_sl_1a_a_r1">Kristin traces the forced entry, overturned chair, missing laptop and work bag, and undamaged phone to a removal too deliberate to be looting.</candidate>
<candidate id="k_sl_1a_a_r2">A hurried search leaves Kristin uncertain, but the broken door and overturned chair make Michelle’s absence feel staged.</candidate>
<speaker id="kristin">The house is quiet, Michelle is missing, and her phone remains on the kitchen floor.</speaker>
<player_input>I search the kitchen and the back door for concrete signs of what happened here - the overturned chair, the forced lock, her phone left on the floor.</player_input>
````

## Example 3, failed: outcome screens interpreter, 2026-11-28 (four of five screens failed)

````
You read one command that a player typed in a story game.
Your job is to say what the command would change in the story world.
You do not tell the story.

Reply with one JSON object. Write nothing before it or after it.
Use exactly these keys: "status", "targets", "choices", "changes", "opportunity", "reason".

- "status" is "resolved", "ambiguous" or "impossible".
- "targets" lists the handles of the things the command is about.
- "choices" is an empty list unless "status" is "ambiguous".
- "changes" lists zero to four changes, in the order they happen.
- "opportunity" is one handle from OPPORTUNITIES, or null.
- "reason" is null unless "status" is "impossible". Then it is one plain sentence.

A handle is the short code for a person, a thing or a place, such as t1 or p1.
Use only handles that appear in the message.

Each change is one of these six objects:
- {"change": "move", "thing": handle, "destination": handle, "relation": "in", "on", "under" or "held"} puts a thing somewhere. For "held", the destination is the person who ends up holding the thing.
- {"change": "travel", "place": handle} takes the player to another place.
- {"change": "set_state", "thing": handle, "value": text} changes a thing to another state that is listed for it.
- {"change": "set_status", "thing": handle, "value": "destroyed", "missing" or "incapacitated"} records lasting harm or loss.
- {"change": "introduce", "name": text, "parent": handle} adds a small everyday object that is not listed.
- {"change": "address", "character": handle} means the player speaks to a person.

CONSTRAINTS
- List each change the player is trying to make. The game checks whether it is allowed. List it even if the game may refuse it.
- Many commands change nothing in the world. For those, "changes" is an empty list.
- List only changes that the command asks for. Leave out what might happen next.
- Use "impossible" only when the attempt cannot happen here and none of the six changes can describe it.
- Use "ambiguous" only when two or more listed things fit the command equally well. Put their handles in "choices". Keep "changes" empty and "opportunity" null.
- A thing that the command names comes first. For a word like "it" or "them", use EARLIER IN THIS LINE first. Then use JUST SHOWN.
- Choose an opportunity only when the command does what its sentence describes. A command that only comes close does not count. Choose at most one.
````

## Example 4, current: gate S, "Take the reading glasses from the workstation." (second visit)

System:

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

User, as sent:

````
{"PLACES": {"WITH": [], "here": {"name": "Michelle's kitchen"}, "reachable": [{"name": "Michelle's house", "people": [], "things": []}, {"description": "Michelle's house stands behind a low gate. Kristin's truck is parked at the curb, and sirens carry from the next street.", "name": "outside the house", "people": ["Walt Pruitt"], "things": ["house gate", "Kristin's truck"]}], "shut": []}, "command": "Take the reading glasses from the workstation.", "just_shown": "Kristin Schweitzer goes to Michelle's kitchen.", "known": ["Michelle is missing."], "opportunities": [{"earn_when": "searches the drawer, the gap in the drawer, or the space beneath it", "handle": "o1", "needs": ["drawer"]}, {"earn_when": "searches the kitchen or back door for signs of what happened", "handle": "o2", "needs": ["back door"]}, {"earn_when": "pulls or opens the drawer", "handle": "o3", "needs": ["drawer"]}, {"earn_when": "looks closely at the wall calendar, the photograph or the refrigerator", "handle": "o4", "needs": ["wall calendar", "lake photograph"]}, {"earn_when": "looks closely at the workstation, the mug, the reading glasses or the manuscript pages", "handle": "o5", "needs": ["workstation"]}, {"earn_when": "reads Michelle's text on her phone", "handle": "o6", "needs": ["Michelle's phone"]}], "outline": {"goal": "Find evidence of Michelle's disappearance"}, "reply_format": {"additions": {"connects_to": "For a place only: the listed places it opens onto.", "description": "What a person would notice about it. At most 300 characters.", "fixed": "true only when it is too heavy or awkward to move or carry.", "kind": ["thing", "container", "supporter", "character", "group", "area"], "made_from": "Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.", "max": 4, "name": "A name nothing here has yet.", "optional": ["under", "fixed", "role", "points_to", "made_from", "connects_to"], "parent": "The name or ref of the place it is in, or of who or what holds it.", "person": "Required for a character only: part, who they are here, and motivation, what they want. At most 200 characters each.", "points_to": "For a lead: goal, a listed discovery, or the name or ref of what it leads to. For an obstacle: the name or ref of what gets past it.", "ref": "new1, new2 and so on.", "required": ["ref", "name", "kind", "parent", "description"], "role": "scenery, unless it leads somewhere (lead) or blocks the way (obstacle).", "under": "true only when it goes under its parent."}, "attempt": {"about": "Names of the things and people the command is about.", "relocates": "Names of things the player tries to move. List them even if the try fails."}, "changes": {"max": 6, "move": {"by": "The name of who makes the change.", "optional": ["under"], "required": ["op", "thing", "to", "by"], "to": "The name of the new place or holder.", "under": "true only when the thing goes under it."}, "op": "Each change has an op that is exactly one of: move, state, status.", "state": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": "One of the can_be values listed for that thing."}, "status": {"by": "The name of who makes the change.", "required": ["op", "thing", "value", "by"], "value": ["destroyed", "incapacitated"]}}, "clarify": "Always include this field. Use [] unless the command could mean more than one thing. Then list two or more of their names.", "commitments": {"about": "Names or refs of what it concerns. A promise needs at least one.", "by": "The name or ref of the person or group who makes it.", "kind": ["promise", "relationship"], "max": 2, "optional": ["to"], "required": ["kind", "by", "about", "text"], "text": "It in one sentence, at most 300 characters.", "to": "The name or ref of who it is made to."}, "discovery": "Null, or the handle of the listed opportunity the command fulfills.", "fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"], "prose": "The story text for this command."}, "scene": {"custody": [], "people": [{"bio": "A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who is practical, persistent, and reluctant to trust conspiracy theories.", "conditions": [{"now": "free"}], "name": "Kristin Schweitzer", "place": "Michelle's kitchen"}], "place": "Michelle's kitchen", "protagonist": "Kristin Schweitzer", "things": [{"name": "back door", "place": "Michelle's kitchen"}, {"name": "back door deadbolt", "place": "Michelle's kitchen"}, {"name": "splinters around the back door frame", "place": "Michelle's kitchen"}, {"name": "wall calendar", "place": "Michelle's kitchen"}, {"name": "lake photograph", "place": "Michelle's kitchen"}, {"name": "manuscript pages", "place": "workstation"}, {"conditions": [{"can_be": ["flush", "gapped"], "now": "flush"}, {"can_be": ["open", "closed"], "now": "closed"}], "name": "drawer", "place": "workstation"}, {"name": "Michelle's phone", "place": "Michelle's kitchen"}, {"name": "reading glasses", "place": "workstation"}, {"name": "mug of tea", "place": "workstation"}, {"name": "workstation", "place": "Michelle's kitchen"}, {"conditions": [{"now": "overturned"}], "name": "workstation chair", "place": "Michelle's kitchen", "seats": [{"taken_by": null}]}]}}
````

## Proposed probe (not run)

Replay the three second-visit requests, 10 samples each per arm, every reply read:

1. Control: as sent.
2. Control without the hand line.
3. Same facts as plain-text sections like Example 1, one filled example reply in place of the schema, hand line removed, no new rules.

90 requests, about $0.10, under Ringer. Risk for arm 3: the model may copy the example's content. Adopting arm 3 changes every request, so M3 to M8 run on the new text.
