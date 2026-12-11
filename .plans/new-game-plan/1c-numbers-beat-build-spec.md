# Build spec: 1C "The Watch"

Approved design: `1c-numbers-beat-redesign.md`, revision 4, with the single
ungated $theorist line. Every player-facing string below is final and
verbatim. Workers copy it; they do not write prose. Sources are edited only
with `.venv/bin/python -m storygame.story_cli` (`--story continuity-initiative`
is the default), then `python -m storygame.runtime.entry_snapshots write`.

## 0. Design changes made in this spec (with reasons)

1. **Individual number, not group.** $friend's sequence (1B) ends with one
   underlined designation, `$friend_designation` = `C-118-07`. (Revised after
   D3.) Each blanket is stenciled across the upper back, and the raised hood
   folds down over the stencil, so no number on the ramp can be read. The one
   exception: at the top of the ramp, the captive just ahead of the hooded woman
   stumbles. Her hood slides off, and her blanket spreads flat across her
   shoulders under the floodlight. It reads `$designation_group-06`. The hooded
   woman walks right behind her, and her own number stays under her hood. Nothing
   on the page says the blankets run in order: not $theorist, not narration,
   not the stall line. $player must risk the guess that 07 follows 06. 1C
   stays uncertain because the face is never
   seen.
2. **The dispatch board and `friend_group_matched` are dropped.** The van
   unloading is the urgency. The clue's importance comes from 1B: the last line
   is underlined twice and "fits nothing on the token". A new small storylet,
   SL-1C-H, lets her re-read the line at the ramp.
3. **The van arrives; it does not depart.** It backs up to the top of the dock
   ramp, and guards walk the captives *down* into the service level. The window
   closes when the last captive is down and the ramp-door motor rolls it shut.
   The van leaving afterwards is only scenery. $friend is never carried away
   from the facility.
4. **2B held list = onward trips.** The 1C arrivals are the people whose onward
   transfer is held. 2B's "pushed back a week" stays; it is a delay forward.
5. **Any reach = the watch.** Crossing to her, touching her, calling to her or
   handing her something all earn one realization, and its narration has
   $player press her watch into the woman's hand. This removes a third 1C
   variant, a fact, and a 3A branch. The narrator doing more than the command
   asked is allowed (memory: narrator initiative). *Owner decision D1.*
6. **Watch declared in 1A,** where it is first narrated (SL-1A-H), with its owner
   at first mention.
7. **Hidden canon:** the card's program files list each taken person's assigned
   designation, and $friend found her own. This goes only in the 1A, 1B and 1C
   `brief` hidden-canon text, which the runtime does not send to the narrator.
   Runtime sends outline-beat `prose` (`storygame/runtime/cloudflare.py`
   ~1276), so no outline prose below mentions assignment or selection. No
   player-facing text before 2B reveals a selection system: blanket numbers
   and the clue's last line are shown, never explained.

## 1. CLI capability (checked with `--help` and `storygame/story_cmds/`)

- `set <kind:id.field> <yaml>` replaces one value. It may create a missing
  *last* key. `--add/--drop` work on lists. Every write re-validates the whole
  tree and rolls back on error, so each step must leave the tree valid. Kinds:
  `scene`, `fact`, `delivery`, `claim`, `entity`, `beat`, `outline`, `bridge`,
  `exit`, `reveal`, `storylet`, `variant` (`variant:<reveal>/<key>`), `part`,
  `outcome` (`outcome:<incident>/<outcome>`), `ending`.
  - Outline ids contain dots (`1C.2`), so address outlines by index:
    `scene:1C.outline[1].prose`.
  - Claim match fields (`aliases`, `action_evidence`, `must_convey`,
    `leak_terms`) route to the `.match.yaml` file *only if the key already
    exists there*. A missing key falls through to the scene file. Verify with
    `git diff` after each such set.
- `rename <kind:id> <new_id>` renames an id and every reference, across files.
  No save-identity fixtures exist, so `--retire` is not needed.
- `new fact|beat|claim|item`. `new item` needs `--kind`; base kinds include
  `thing` and `vehicle`. Scenes are given as `--scene 1C=<parent>` and
  `--text 1C=<text>`. `new beat` requires `--say`, so a beat with no `say` is
  added with `set scene:<S>.beats --add '<yaml>'`. `new claim` gives an
  existing *claim-less* variant its claim and creates the match entry.
- `add-name <id> <name>` adds a catalog `names` entry (`$id`).
- **CLI gaps (no command can do these):** (a) delete a map key (a catalog
  fact, a match-file delivery entry, a delivery's `scene:` key); (b) set a match
  claim key that does not yet exist. Rule: add the missing command rather than
  hand-edit. Task T0 adds `story_cli drop <address>`. *Owner decision D2*: T0,
  or allow those three hand edits.

## 2. Checklist source

`grep -rIn -i -E "observation shaft|processing line|prisoner number|identification_numbers|prisoner_number_record|processing_numbers_copied|evidence_gap_processing" data/stories/continuity-initiative/source`
must return **nothing** after T4. Every hit today is covered below. The catalog
fact `processing_numbers_used_in_confrontation` (`catalog.yaml:681`, read
nowhere) is dropped in T4.

## 3. Changes, in run order

### 3.1 T1: ids, names, new records (catalog, 1C, 1C.match, 2A, 2A.match, 3A, 3C)

Renames (each also rewrites references):

```
rename entity:prisoner_number_record player_watch
rename entity:observation_shaft dock_ramp
rename entity:processing_line intake_bay
rename entity:identification_numbers blanket_stencils
rename fact:processing_numbers_copied possible_friend_reached
rename fact:evidence_gap_processing_numbers possible_friend_unreached
rename claim:k_sl_1c_c_copy_numbers k_sl_1c_c_reach_her
rename outcome:i_1c_freight_transfer/copy_numbers reach_her
```

Names:

```
add-name designation_group "C-118"
add-name friend_designation "$designation_group-07"
```

If `add-name` rejects a `$` reference, use the literal `C-118-07` and note it.

Catalog fields:

```
set entity:player_watch.name "$player's watch"
set entity:player_watch.scoped_aliases '[watch]'
set entity:player_watch.hidden false
set entity:dock_ramp.name "dock ramp"
set entity:dock_ramp.scoped_aliases '[ramp, ramp door]'
set entity:intake_bay.name "intake bay"
set entity:blanket_stencils.name "stenciled numbers"
set entity:blanket_stencils.scoped_aliases '[stencils, blanket numbers, numbers]'
```

New item and facts:

```
new item transfer_van --name "transfer van" --kind vehicle --fixed --scoped-alias van --scene "1C=loading_docks" --text "1C=backed up to the top of the dock ramp, engine idling"
new fact 1C designation_compared --purpose "$player compared the blanket numbers on the ramp with the last line of $friend's sequence."
new fact 1C ramp_closing_warned --purpose "The last captives are on the ramp and the ramp door is about to close."
new fact 3A watch_with_friend --purpose "$player's watch is on $friend's wrist."
```

T1 check: `story_cli fmt --check`; `story_cli names --check`; and
`grep -rIn -E "prisoner_number_record|observation_shaft|processing_line|identification_numbers|processing_numbers_copied|evidence_gap_processing_numbers|k_sl_1c_c_copy_numbers" data/stories/continuity-initiative/source`
returns nothing. Budget: 60 s.

### 3.2 T2: 1A and 1B (files `scenes/1A.yaml`, `scenes/1B.yaml`)

**1A, watch first mention** — `variant:sl_1a_h/r1.text`.
- OLD: `... The emergency statement ends, and a few minutes later it begins again. She times two passes on her watch. It is the same ninety seconds, word for word, down to the same breath before the last line. ...`
- NEW (whole field):
  > $player turns up the truck radio. The emergency statement ends, and a few minutes later it begins again. Two passes by $player's watch: the same ninety seconds, word for word, down to the same breath before the last line. This is a recording on a loop, not a live voice. $friend was right not to trust it.

```
set variant:sl_1a_h/r1.entities --add player_watch
set scene:1A.items --add player_watch
set scene:1A.placements.player_watch '{parent: player, text: "on $player''s wrist"}'
```

**1A brief, hidden canon** — `scene:1A.brief`.
- OLD sentence: `**Hidden canon:** $friend hid $key_evidence.noun.a for $player, taped beneath the drawer in $friend's workstation. It stays hidden until $player finds it.`
- NEW sentence (rest of the brief unchanged):
  > **Hidden canon:** $friend hid $key_evidence.noun.a for $player, taped beneath the drawer in $friend's workstation. It stays hidden until $player finds it. The program files on the card list the designation assigned to each person taken. $friend found her own, $friend_designation, and wrote it at the end of the sequence she left under the park bench.

**1B route match** — `variant:sl_1b_a/r1.text`.
- OLD: `$player matches the $route_clue.noun and handwritten $coded_clue.noun to a freight route out of the city.`
- NEW:
  > $player matches the $route_clue.noun and handwritten $coded_clue.noun to a freight route out of the city. One line at the bottom, $friend_designation, is underlined twice, and it fits nothing on the token.

`variant:sl_1b_a/r1.says`:
- OLD: `$player matches the $route_clue.noun and $coded_clue.noun to a freight route leading out of the city.`
- NEW:
  > $player matches the $route_clue.noun and $coded_clue.noun to a freight route leading out of the city; one underlined line, $friend_designation, fits nothing on the token.

**1B outline 1B.1** — `scene:1B.outline[0].prose`. Sentence replacement:
- OLD: `Comparing the token with the sequence identifies a freight route out of the city.`
- NEW:
  > Comparing the token with the sequence identifies a freight route out of the city. The sequence's last line, $friend_designation, is underlined twice and fits nothing on the token.

**1B brief** — `scene:1B.brief`. Sentence replacement:
- OLD: `Finding them does not identify the transport route or the man in the photograph.`
- NEW:
  > Finding them does not identify the transport route or the man in the photograph. The last line of the sequence is $friend's own assigned designation, $friend_designation; nothing in 1B or 1C explains it.

T2 check: fmt `--check`, names `--check`, and
`.venv/bin/python -m pytest -n 0 tests/test_kitchen_photograph.py tests/test_audit_unbound_item.py`
(1A neighbours). Budget: 90 s.

### 3.3 T3: 1C (files `scenes/1C.yaml`, `scenes/1C.match.yaml`)

**Scene fields**
- `scene:1C.situation` NEW:
  > The freight terminal has loading docks above a service level. A dock ramp runs down from the loading docks to the service level, with a roll-up door at the bottom. Water pallets stand about ten metres from the top of the ramp. The service entrance is at the freight terminal.
- `scene:1C.entry` NEW:
  > $friend's lead has brought $player and $theorist to the freight terminal. It is supposed to be abandoned. Fresh tire tracks cross the loading docks. The air vents hum. $theorist says, "Check the loading docks for signs of activity. If anything comes or goes, it uses that ramp. Let's find out what is happening before we try to get inside."
- `scene:1C.brief` NEW (whole field):
  > **Setting:** The freight terminal, its loading docks, and the dock ramp down to the service level\n\n**Characters:**\n\n* $player.first $player.last\n* $theorist.first $theorist.last\n**Plot:** $player and $theorist investigate an active freight terminal. A transfer van arrives at the dock ramp, and guards walk captives down it. $theorist argues for slipping through the service entrance while every guard is busy. $player can instead try to reach one hooded captive whose blanket number may match the last line of $friend's sequence. If the ramp door closes first, he offers a riskier attempt through the service entrance.\n\n**Hidden canon:** The hooded woman is $friend. Her blanket is stenciled $friend_designation. 1C never confirms it; 3A does.
- `scene:1C.items`: `--add coded_clue`.
  - `player_watch`, `blanket_stencils` and `transfer_van` are already listed by
    T1.

**Placements** (each a `set scene:1C.placements.<id> '<yaml>'`):
- `player_watch`: `{parent: player, text: "on $player's wrist"}`
- `blanket_stencils`: `{parent: dock_ramp, text: "stenciled a hand high across the upper back of each captive's blanket, where the raised hood folds down over it"}`
- `overhead_speaker`: `{parent: dock_ramp, text: on a bracket above the ramp}`
- `captives`: `{parent: dock_ramp, text: "in long-sleeved grey uniforms and grey blankets, hoods up, walked down the ramp by guards"}`

**Outline**
- `scene:1C.outline[0].prose`, last paragraph:
  - OLD: `$theorist points $player toward the observation shaft. He asks her to study the people on the processing line before they try to enter.`
  - NEW:
    > $theorist points $player toward the dock ramp. Whatever comes or goes, he says, comes that way.
- `scene:1C.outline[1].details` NEW:
  ```
  [transfer van at the dock ramp, sedated captives in grey blankets, stenciled numbers hidden under raised hoods, a stumbling captive whose blanket reads $designation_group-06, a hooded woman right behind her, water pallets as cover, service entrance, "$theorist with his back to the ramp, watching the door"]
  ```
- `scene:1C.outline[1].prose` NEW (whole field):
  > A transfer van backs up to the top of the dock ramp. Guards walk sedated captives out of it and down the ramp to the service level. The captives wear long-sleeved grey uniforms and grey blankets with the hoods up. They are groggy, but they are alive and walking. Each blanket has a number stenciled a hand high across the upper back, and the raised hood folds down over it, so from behind the water pallets, about ten metres away, $player can read none of them. At the top of the ramp one captive stumbles. Her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: $designation_group-06. A guard hauls her up and the hood goes back over it. Right behind her walks a hooded woman with her head down. Her own number stays under her hood, and her face never shows.\n\nIf $player compares what she saw with the sequence $friend left under the park bench, its last line, underlined twice, reads $friend_designation. Nothing on the ramp tells her whether the numbers run in order, and nothing may: not $theorist, not narration. Whether the woman behind 06 is 07 is $player's own guess. $player cannot be sure.\n\nWhile the guards work the ramp, $theorist keeps his back to it and watches the door. He argues for the service entrance now, while every guard is on the ramp. He allows that something of $player's might reach a captive's hand unseen, and he says plainly that a seen crossing costs them the entrance. There is time for one choice before the last captive is down and the ramp door closes.\n\nIf $player goes to the hooded woman, she presses her watch into the woman's hand. The fingers close on it, and it slides up the long sleeve. A guard sees movement, and the entrance is lost. If she follows $theorist instead, he shows her the service approach, and the woman goes down the ramp unreached. Either choice gives them a reason to pull back and prepare their entry into the facility.\n\nIf the ramp door closes first, $theorist offers to lead $player through the service entrance at greater risk. His offer does not open the entrance, establish the route, or move $player. Following him earns the service approach. The sweep closes in. They then withdraw to prepare their entry.\n\nIf $player still does not act, $theorist urges her to take the service entrance. If she waits three turns after the door closes, the sweep reaches the loading docks and $theorist pulls her out. They leave with no route, and they must find another way in. The withdrawal grants no route or trust.\n\nThe closure alone grants no confirmed sighting, route, or decision to infiltrate. $friend's identity remains uncertain. $theorist says nothing about his past work or the wider conspiracy.
- `scene:1C.outline[2].details`: replace `empty processing line` with
  `empty dock ramp`.

**Facts and deliveries**
- `fact:possible_friend_reached.purpose`:
  > $player reached the hooded woman on the ramp and pressed her watch into the woman's hand.
- `fact:possible_friend_reached.on_assert`:
  ```
  [{move: player_watch, parent: captives, text: "in the hand of a hooded captive on the ramp"}]
  ```
- `delivery:possible_friend_reached.fallback_text`:
  > $player crosses the open dock while the guards' backs are turned and presses her watch into the hooded woman's hand. The fingers close on it, and it slides up the long grey sleeve. Behind her, a guard shouts.
- `delivery:possible_friend_reached`: remove `nudge_text` and `scene: 2A` (T0
  `drop`, or hand edit per D2). Note that `drop` on `scene` makes it a 1C
  delivery.
- `delivery:possible_friend_reached.must_convey` (1C.match) NEW:
  `[[watch], [hooded woman, woman on the ramp, her hand]]`
- `fact:possible_friend_unreached.purpose`:
  > $player took the service route, and the hooded woman went down the ramp unreached.
- `fact:transfer_window_missed.purpose`: `The ramp door closed before $player resolved the incident.`
- `fact:friend_possible_sighting.purpose`: `$player has an unconfirmed possible match between a hooded captive and $friend.`
- `fact:theorist_watches_door.purpose`: `$player has noticed $theorist watching the door and not the ramp.`
- `fact:line_broadcast_heard.purpose`: `$player has heard the park's emergency statement played over the dock ramp.`
- `delivery:captives_confirmed_alive.fallback_text`:
  > A transfer van backs up to the dock ramp, and guards walk sedated captives down it to the service level. The captives are groggy in their grey blankets, but they are alive.
- `delivery:captives_confirmed_alive.cue_text`:
  > $theorist says, "Get down behind the pallets. Something is backing up to the ramp."
- `delivery:captives_confirmed_alive.nudge_text`:
  > An engine idles near the top of the dock ramp, past the water pallets.
- `delivery:captives_confirmed_alive.must_convey` (1C.match) NEW:
  `[[dock ramp, the ramp, transfer van, the van], [captives are alive, prisoners are alive, living captives, alive and walking]]`
- `delivery:service_level_access_known.nudge_text`:
  > $theorist keeps glancing at the service entrance while every guard works the ramp.

**Beats**
- `beat:transfer_window_1c.say[0].text`:
  > The last captive goes down the ramp, and the ramp door rolls shut behind the line. $theorist says, "That chance is gone. We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep."
- `beat:transfer_nudge_1c`: unchanged.
- `beat:transfer_withdrawal_1c.say[0].text`:
  > The sweep reaches the loading docks. $theorist pulls $player back from the pallets. "We are leaving. Now," he says. They slip out the way they came, with no route. $theorist says, "We will have to find another way in."
- NEW stall beat: `set scene:1C.beats --add` with:
  ```
  {id: ramp_closing_1c, at_turn: 4, when: {captives_confirmed_alive: true, possible_friend_reached: false, service_level_access_known: false, transfer_window_missed: false}, sets: {ramp_closing_warned: true}, say: [{text: "The van's driver starts the engine for the drive out. Only a few captives are left at the top of the ramp, and the nearer guard turns toward the pallets before he looks away.", verbatim: true}]}
  ```

**SL-1C-A** — `variant:sl_1c_a/r1.text`. Replace the final $theorist sentence.
- OLD: `$theorist says, "Study the people through the observation shaft. We need to know what is happening on the processing line."`
- NEW:
  > $theorist says, "Get down behind the pallets. Something is backing up to the ramp."

**SL-1C-B** (`reveal:sl_1c_b`)
- `.title`: `The Van at the Ramp`
- `.guidance.pressure_role`: `Show living captives on the dock ramp, one stenciled number laid bare by a stumble, and $theorist's case for the service entrance.`
- `.notes.participants`: `- $player.first $player.last\n- $theorist.first $theorist.last\n- Sedated captives on the dock ramp\n- The stumbling captive and the hooded woman behind her`
- `.notes.possible_realizations`: `- $player watches the van unload from behind the water pallets.\n- A captive stumbles and one blanket number shows.\n- She searches the ramp for $friend.\n- $theorist argues for the service entrance and allows that something of hers might reach a captive's hand unseen.`
- Narration rule (add to `.guidance` as `boundaries` text or to
  `.notes.protected_boundary`): `- Narrate only what $player can see: one readable blanket, $designation_group-06. Never read the hooded woman's number, never say the blankets run in order, and never show her face.`
- `.notes.available_when`: `- The active underground facility has been credibly confirmed.\n- The van is unloading at the dock ramp.\n- $friend's status remains unconfirmed.\n- The ramp door is still open.`

The $theorist line (identical in r1 and r2, ungated):
> $theorist says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance."

- `variant:sl_1c_b/r1.intent`: `Watch the van unload and confirm the captives are alive.`
- `variant:sl_1c_b/r1.earn_when`: `watches the van, the ramp or the captives`
- `variant:sl_1c_b/r1.text`:
  > A transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number under the fold. $player checks her watch without thinking. $theorist says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance."
- `variant:sl_1c_b/r2.intent`: `Search the ramp for $friend and confirm the captives are alive.`
- `variant:sl_1c_b/r2.says`: `$player searches the captives on the ramp for $friend; one stumbling captive's blanket reads $designation_group-06, and a hooded woman walks right behind her.`
- `variant:sl_1c_b/r1.says`: `Guards walk living, sedated captives down the dock ramp; one stumbling captive's blanket reads $designation_group-06.`- Leak guard: `set claim:k_sl_1c_b_r1.leak_terms '[$friend_designation, in order, in sequence]'`.
  Do the same for `k_sl_1c_b_r2` and `k_sl_1c_c_reach_her`. Then a narration
  that reads her number or claims the order fails the check. The SL-1C-H
  claim may name `$friend_designation`, because it is the clue's own line.
- `variant:sl_1c_b/r2.earn_when`: `searches the ramp or the captives for $friend`
- `variant:sl_1c_b/r2.text`:
  > $player searches the ramp for $friend. The captives come down it in long grey sleeves and grey blankets, hoods up, groggy but alive, every face turned to the concrete. Their stenciled numbers sit under the folds of their hoods. Near the top one captive stumbles, and for a moment her blanket lies flat under the floodlight: $designation_group-06. The woman right behind her keeps her hood up and her head down. $player's hand goes to her watch. $theorist says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance."
- 1C.match `claim:k_sl_1c_b_r1.action_evidence`:
  `[[study, watch, observe, look at, inspect, examine], [prisoners, captives, van, ramp, dock ramp, blankets, guards]]`
- `claim:k_sl_1c_b_r2.action_evidence`:
  `[[search, watch, look for, look at, study, scan], [$friend, $friend.nickname, woman, hooded woman], [ramp, captives, prisoners, van]]`

**SL-1C-C** (`reveal:sl_1c_c`)
- `.guidance.pressure_role`: `Put the player under a closing ramp door and let a deliberate choice shape the next phase.`
- `.notes.available_when`: `- The active facility and living captives have been credibly confirmed.\n- The ramp door is still open.`
- `.notes.participants`: `- $player.first $player.last\n- $theorist.first $theorist.last\n- The hooded woman on the ramp\n- Service entrance`
- `.notes.dramatic_purpose`: `- Force a meaningful choice before the ramp door closes.`
- `.notes.possible_realizations`: `- $player crosses to the hooded woman and presses her watch into her hand.\n- $player asks $theorist about the transfer route or has him open the service entrance with the $route_clue.noun.`
- `.notes.effects`: ``- The reach outcome establishes `possible_friend_reached` and `facility_infiltration_needed`.\n- The route outcome establishes `service_level_access_known`, `possible_friend_unreached`, `facility_infiltration_needed`, and `trust_theorist`.``
- `.notes.abort`: `- The ramp door closes.`
- `variant:sl_1c_c/r1.intent`: `Reach the hooded woman on the ramp and press $player's watch into her hand.`
- `variant:sl_1c_c/r1.commits`: `{possible_friend_reached: true, facility_infiltration_needed: true, friend_possible_sighting: true}`
- `variant:sl_1c_c/r1.says`: `$player reaches the hooded woman on the ramp and presses her watch into the woman's hand.`
- `variant:sl_1c_c/r1.earn_when`: `crosses to the hooded woman, reaches or touches her, calls to her, or hands her something`
- `variant:sl_1c_c/r1.text`:
  > $player waits for the nearer guard to turn, then crosses the open dock low and fast. She pulls off her watch and presses it into the hooded woman's hand. The fingers close around it, and it slides up the long grey sleeve. The hood never turns. A shout goes up behind $player as she drops back behind the pallets. $theorist says, "They saw something. The entrance is gone. We pull back and find another way in."
- `variant:sl_1c_c/r2.text`:
  > $theorist explains the transfer route and opens the service entrance with the $route_clue.noun. Behind them the last captives go down the ramp, and $player never sees where the hooded woman goes. $theorist says, "We have an approach. Now we need to prepare."
- 1C.match `claim:k_sl_1c_c_reach_her.aliases`:
  `[reach the hooded woman, give her my watch, cross to the ramp]`
- `claim:k_sl_1c_c_reach_her.action_evidence`:
  `[[cross to, go to, run to, reach, approach, hand, give, press, slip, touch, call to, whisper to], [woman, hooded woman, her, captive, ramp, $friend, $friend.nickname]]`
- `claim:k_sl_1c_c_reach_her.must_convey`: `[[watch], [hand, sleeve]]`

**SL-1C-D** (`reveal:sl_1c_d`)
- `.guidance.pressure_role`: `Let a closed ramp door create one last dangerous chance to enter through $theorist's route.`
- `.notes.available_when`: `- The ramp door has closed.`
- `.notes.dramatic_purpose`: `- Turn the closed door into a costly final chance to enter.`
- `variant:sl_1c_d/r1.text`:
  > $theorist leads $player through the service entrance. He shows her the service approach. The ramp door is shut, and the hooded woman is somewhere behind it. The sweep closes in. $theorist says, "We have to pull back. We can prepare now that we know the approach."

**SL-1C-F** (`reveal:sl_1c_f`)
- `.guidance.pressure_role` and `.notes.dramatic_purpose`: `Show $theorist keeping watch while $player watches the ramp.` (keep the
  `- ` prefix on `dramatic_purpose`).
- `.notes.possible_realizations`: `- $player watches $theorist while the guards work the ramp.`
- `variant:sl_1c_f/r1.intent`: `Notice $theorist watching the door instead of the ramp.`
- `variant:sl_1c_f/r1.says`: `$theorist keeps his back to the ramp and watches the door.`
- `variant:sl_1c_f/r1.earn_when`: `watches $theorist while the guards work the ramp`

**SL-1C-G** (`reveal:sl_1c_g`)
- `.notes.completion`: `- $player has heard the park's emergency statement over the dock ramp.`
- `variant:sl_1c_g/r1.intent`: `Hear the park's emergency statement played over the dock ramp.`

**NEW SL-1C-H, "The Last Line".** `set scene:1C.reveals --add`, *without*
`claim_id`/`says`:

```
{id: sl_1c_h, storylet_id: SL-1C-H, title: The Last Line,
 guidance: {pressure_role: Let $player compare the one number she saw with the last line of $friend's sequence., window: {earliest_turn: 0, target_turn: 3, latest_turn: 4}, available_while: {captives_confirmed_alive: true, transfer_window_missed: false, designation_compared: false}, boundaries: [secret_system_selection_system, theorist_history, secret_system_phase_two]},
 from_outline: [1C.2],
 notes: {available_when: "- The captives are on the ramp and the ramp door is still open.", participants: "- $player.first $player.last\n- $friend's sequence\n- The one readable blanket number", dramatic_purpose: "- Let $player do the matching herself.", possible_realizations: "- $player rereads $friend's sequence against the blankets.", effects: "- Sets `designation_compared` and `friend_possible_sighting`.", completion: "- $player has read the sequence's last line at the ramp.", abort: "- The ramp door closes.", protected_boundary: "- Does not say what the designation means, whether the blankets run in order, or who the woman is."},
 variants: {r1: {realization_id: SL-1C-H-R1, intent: Compare the number on the stumbling captive's blanket with the last line of $friend's sequence., commits: {designation_compared: true, friend_possible_sighting: true}, helps_exit: [], from_outline: [1C.2], entities: [player, coded_clue, blanket_stencils], reach: [coded_clue, blanket_stencils], relevance: {entity_ids: [coded_clue], priority: -1}, audience: {kind: public, character_ids: [], player_visible: true}, voiceable: false, repeatable: false, when: {captives_confirmed_alive: true, transfer_window_missed: false},
   text: "$player unfolds $friend's sequence. Its last line, underlined twice, reads $friend_designation.",
   earn_when: "compares the number she saw on the ramp with $friend's number sequence, or reads the sequence again at the ramp"}}}
```

Then:

```
new claim 1C sl_1c_h r1 k_sl_1c_h_r1 --says "The last line of $friend's sequence, underlined twice, reads $friend_designation."
set claim:k_sl_1c_h_r1.action_evidence '[[compare, check, match, read, reread], [sequence, $coded_clue.noun, blanket numbers, numbers, stencils]]'
set scene:1C.order.knowledge --add k_sl_1c_h_r1
```

If the action_evidence set lands in the scene file, that is CLI gap (b): use
T0's tool or a hand edit.

T3 check: fmt `--check`, names `--check`, the section 2 grep limited to
`scenes/1C*.yaml`, and
`.venv/bin/python -m storygame.story_cli impact fact:possible_friend_reached`.
Budget: 90 s.

### 3.4 T4: downstream (2A, 2A.match, 2B, 2C, 3A, 3C, catalog drop); needs T0

**2A**
- `scene:2A.entry_additions[0].text` (when `possible_friend_reached`):
  - OLD: `$player still has the copied prisoner numbers. The codes on the supervisor's work orders look like the same system.`
  - NEW:
    > $player's wrist is bare where her watch used to be. Somewhere past this gate is the hooded woman who has it.
- `scene:2A.outline[2].prose`: delete the sentence
  `If $player has the copied prisoner numbers, she recognizes the processing-line codes on his work orders. ` (including the trailing space).
- `scene:2A.order.deliveries --drop possible_friend_reached`
- `drop` the 2A.match `deliveries.possible_friend_reached` entry (gap a).
- `drop` the catalog fact `processing_numbers_used_in_confrontation` (gap a).

**2B** — `set variant:sl_2b_f/r1.text_when`:

```
[{when: [designation_compared], text: "Dozens of onward transfers sit held in the transfer queue, each pushed back a week under a maintenance ticket. One is for group $designation_group, the group $player watched go down the ramp at the freight terminal; it has not moved since. Every ticket is closed with the same code, sensor fault. It is the excuse the building uses for anything it does not want to look at, and someone is using it on purpose."}]
```

It is neutral: it names a group, not a person.

**2C** (tag date)
- `scene:2C.outline[2].prose` (2C.3), sentence:
  - OLD: `The tags carry a transfer date a week old and the closing code, sensor fault.`
  - NEW: `The tags carry an onward transfer date already past and the closing code, sensor fault.`
- `variant:sl_2c_g/r1.says` NEW: `The cart tags carry a transfer date already past and the code sensor fault.`
- `variant:sl_2c_g/r1.text`, sentence:
  - OLD: `The tags on the carts carry a transfer date a week old and the closing code, sensor fault.`
  - NEW: `The tags on the carts carry a transfer date already past and the closing code, sensor fault.`

**3A**
- `scene:3A.placements.wrist_tags.text` NEW: `on the captives' wrists under their long sleeves, each stamped with a designation and the same transfer date, already past`
- `scene:3A.outline[0].prose`, sentences:
  - OLD: `Each captive wears a plastic tag on the wrist, and every tag carries the same transfer date, a week old. They were all due out a week ago.`
  - NEW:
    > Each captive wears a plastic intake tag on the wrist, under the long sleeve, put on when they came down the ramp at the freight terminal. Every tag carries a designation and the same onward transfer date, already past. They were all due out before now.
- `fact:wrist_tags_read.purpose`: `$player has read the wrist tags showing the captives' onward transfer date has already passed.`
- `variant:sl_3a_f/r1.says`: `The wrist tags show every captive's onward transfer date has already passed.`
- `scene:3A.items --add player_watch`
- `fact:watch_with_friend.on_assert`:
  `[{move: player_watch, parent: friend, text: "on $friend's wrist, under her sleeve"}]`
- `set scene:3A.beats --add`:
  `{id: watch_with_friend_3a, at_turn: 0, when: {possible_friend_reached: true}, sets: {watch_with_friend: true}}`
- `set variant:sl_3a_a/r1.text_when`:

```
[{when: [possible_friend_reached], text: "$player joins $friend beside the captives. They are awake: the dose they were given is for the trip, and it wears off in the detention block. $friend looks up, goes completely still, and then pulls $player into a tight embrace. \"You're here,\" she says, her voice breaking. \"You're really here.\" When they step apart, $friend's sleeve rides up. $player's watch is on her wrist, above an intake tag stamped $friend_designation. For one unhurried moment nobody asks anything of either of them. Then $friend wipes her eyes and turns back to her secret messages. The prisoners here are ready to move, she says, and they will go on $player's word once there is a way out. She points toward the medical level, where the experiment records wait."},
 {when: [possible_friend_unreached], text: "$player joins $friend beside the captives. They are awake: the dose they were given is for the trip, and it wears off in the detention block. $friend looks up, goes completely still, and then pulls $player into a tight embrace. \"You're here,\" she says, her voice breaking. \"You're really here.\" When they step apart, $player sees the intake tag on $friend's wrist. It is stamped $friend_designation. For one unhurried moment nobody asks anything of either of them. Then $friend wipes her eyes and turns back to her secret messages. The prisoners here are ready to move, she says, and they will go on $player's word once there is a way out. She points toward the medical level, where the experiment records wait."}]
```

- `set variant:sl_3a_a/r2.text_when`:

```
[{when: [possible_friend_reached], text: "$friend looks up, goes completely still, and pulls $player into a tight embrace. \"You're really here,\" she says, her voice breaking. When they step apart, $friend's sleeve rides up. $player's watch is on her wrist, above an intake tag stamped $friend_designation. For one unhurried moment nobody asks anything of either of them. Then she wipes her eyes and explains that freeing this block means little without exposing the other sites. The prisoners here are ready to move, she says, and they will go on $player's word once there is a way out. $friend points toward the medical level, where the experiment records wait."},
 {when: [possible_friend_unreached], text: "$friend looks up, goes completely still, and pulls $player into a tight embrace. \"You're really here,\" she says, her voice breaking. When they step apart, $player sees the intake tag on $friend's wrist. It is stamped $friend_designation. For one unhurried moment nobody asks anything of either of them. Then she wipes her eyes and explains that freeing this block means little without exposing the other sites. The prisoners here are ready to move, she says, and they will go on $player's word once there is a way out. $friend points toward the medical level, where the experiment records wait."}]
```

  Every one of the four entries above already carries the setup sentence the owner approved on 2026-12-09 ("The prisoners here are ready to move, ..."); the current `text` fields in `3A.yaml` already have it too, so do not drop it.
  Check the `text_when` entry shape against SL-3A-F (`3A.yaml` ~639). If
  `when` there is a list of fact ids, match it exactly. $friend gets no new
  speech, and the existing crying is not repeated.

**3C** — `set beat:collapse_3c.say` to the list without its first element:

```
[{when: {evidence_gap_development_record: true}, text: "Water seeps under the outer doors. $player left without a copy of the development record bearing $theorist's name.", verbatim: true}, {text: "Water seeps under the outer doors. $antagonist.first's emergency deluge is becoming real.", verbatim: false}]
```

**3C recovered file** (owner approved the strings 2026-12-09; see `nudge-line-edits-pending.md`)
- New catalog item `$secret_system program file` (id `phase_file`), short alias `file`, parent `copied_secret_system_files`, text `among the archive copies`, not hidden; add it to `scene:3C.items` and `scene:3C.placements`.
- `delivery:phase_two_conflict_plan_known.cue_text`: `One $secret_system file in the archive copies has not been opened yet.`
- `delivery:phase_two_conflict_plan_known.fallback_text`: `One $secret_system file in the archive copies remains unopened.`
- `fact:phase_two_conflict_plan_known.purpose`: `The $secret_system file in the archive copies states Phase Two was designed to provoke conflict among those who remained.`
- `variant:<the sl_3c storylet at 3C.yaml ~770>/r1.earn_when`: `opens the $secret_system file in the archive copies`
- In every revealed text that begins "A recovered $secret_system file" or "A partially recovered $secret_system file" (3C.yaml about lines 753, 770, 797, 957, 997): replace those words with `The $secret_system file from the archive copies`; the rest of each text stays.
- Check: `grep -n -i "recovered" 3C.yaml` shows no player-facing text still saying a recovered file.

T4 check: fmt `--check`, names `--check`, and the section 2 grep over the whole
source returns nothing. Budget: 90 s.

## 4. Test impact

Frozen fixtures: **leave.**
- `tests/fixtures/parity/continuity-initiative/legacy/*`, `world.reviewed.yaml`
  and `tests/fixtures/continuity_initiative_pre_3c_adoption/*` are converted
  or loaded on their own. `test_parity_default` converts the legacy tree into a
  temp dir; `test_3c_families_offer`, `test_3c_recall_live`,
  `test_voiceable_knowledge` and `test_authoring_view` load them directly. None
  compares against live source.
- `tests/fixtures/narration_corpus.json` is recorded model output. Leave it
  unless a test asserts it against live 1C text.
- `scripts/ringer/*` and `bench/frozen/*` are run records. Leave them.

Update (they assert old ids or strings against the live package):
- `tests/test_1c_offers.py`: offer text and fact names.
- `tests/test_1c_reading_pointer.py`: shaft and processing-line strings,
  `k_sl_1c_c_copy_numbers`.
- `tests/test_1c_stall_exit.py`: beat texts, old facts, "prisoner numbers".
- `tests/test_1c_closeout.py`: "processing line" strings (8).
- `tests/test_continuity_1c_incident.py`: outcome, fact and item names and
  strings.
- `tests/test_incident_characterization.py`: shaft, numbers, outcome names.
- `tests/test_richer_1c.py`: `identification_numbers`, shaft and line strings. Add guards for the D3 redesign: SL-1C-B r1/r2 text contains `$designation_group-06` and no other designation; no 1C text outside SL-1C-H contains `$friend_designation`; and no 1C text contains "in order" or "in sequence".
- `tests/test_richer_1c_voice.py`: "processing line" strings, claim id.
- `tests/test_scene_1c_grounding.py`: `observation_shaft` place.
- `tests/test_seating.py`: `observation_shaft` (3).
- `tests/test_affordance_map.py`: `observation_shaft`, `processing_line`.
- `tests/test_world_placements.py`: `processing_line` placement text.
- `tests/test_delivery_echo.py`: shaft and line delivery text.
- `tests/test_judge_input.py`, `tests/test_late_scene_repro.py`,
  `tests/test_scene_2a_grounding.py`: "processing line" strings. Check each
  for a live-source assert; update or leave.
- `tests/test_entry_variants.py`, `tests/test_scene_2a_advantages.py`: 2A
  entry text and fact.
- `tests/test_cue_spent_reveal.py`, `tests/test_stall_exit_audit.py`,
  `tests/test_world_model.py`: `processing_numbers_copied` becomes
  `possible_friend_reached`.
- `tests/test_bench_seeding.py`, `tests/test_evidence_penalty.py`,
  `tests/test_verbatim_complication.py`, `tests/test_evidence_gap_journeys.py`:
  `evidence_gap_processing_numbers`. These may test the 3C gap variant that is
  removed. Rename the fact where the test is generic. Delete the case where it
  is about the removed 3C line.
- `tests/test_2c_ledger_guard.py`, `tests/test_canon_journey.py`,
  `tests/test_cloudflare_transport.py`, `tests/test_recovery_after_choice.py`,
  `tests/test_spine_expected_reveals.py`, `tests/test_voiceable_knowledge.py`
  (the live part), `tests/test_markdown_story_package.py`: claim id rename and
  `processing_numbers_used`.
- `tests/story_source/test_convert_facts.py`: names
  `processing_numbers_used...`. It works on the legacy fixture, so most
  likely leave it; confirm.
- `tests/test_richer_3a.py:531-535`: the "week" asserts move to "already
  past". Add twin pairs for the SL-3A-A `text_when` (with/without
  `possible_friend_reached`).
- `tests/test_richer_2c.py:115`: the "week" term moves to "already past".
- `tests/test_richer_2b.py:114`: leave (2B keeps "a week"). Add one twin pair
  for the SL-2B-F `text_when`: the line appears only with
  `designation_compared`, and it never names $friend.
- `tests/fixtures/scene_commands.json`:
  - Line 3 stays ("Study the prisoners." still matches r1).
  - Line 5 becomes: command `"Give the hooded woman my watch."`, expected
    `"k_sl_1c_c_reach_her"`.
  - Add `{"scene": "1C", "true_facts": ["facility_proof", "captives_confirmed_alive"], "command": "Compare the blanket number with my sequence.", "expected": "k_sl_1c_h_r1", "turn_index": 0}`.
- Tests that only name the unchanged ids `k_sl_1c_b_r1/r2` or
  `k_sl_3a_a_r1/r2`: `test_2c_paths_repro`, `test_3ab_spine_prompts`,
  `test_frozen_prompts`, `test_knowledge_narrated_gate`,
  `test_knowledge_projection`, `test_speaker_lines`, `test_speaker_text`,
  `test_scene_progression_phase4`, `test_incident_handoff_guard`,
  `test_pacing_links_story`, `test_package_validation_refusals`,
  `test_drawer_avoidance_repro`. Run them; update only if they pin changed
  text. `test_frozen_prompts` probably pins rendered prompts; expect updates.

## 5. Task split for Ringer

Disjoint files; run in this order. Each spec says "your current directory".
Check rules: one gate per line, no pipes into `tail`, `check_timeout_s` set,
pytest `-n` = 16 ÷ concurrent runs.

- **T0, CLI drop command** (code). Files: `storygame/story_cmds/cmd_drop.py`
  (new), `tests/test_story_cli_drop.py` (new), `tests/shard_durations.json`.
  Command: `story_cli drop <address>` removes a map key or a match-file
  delivery or claim entry, then re-validates and rolls back on error. It also
  closes gap (b): `set` must create a missing match-claim key in the match
  file. Checks: the new tests; `ruff` on the `.py` files. Budget 120 s. *Skip
  only if the owner approves the three hand edits (D2).*
- **T1, ids and records** (after T0). Files: `source/catalog.yaml`, `1C.yaml`,
  `1C.match.yaml`, `2A.yaml`, `2A.match.yaml`, `3A.yaml`, `3C.yaml`. Only the
  renames, names, new item and new facts in §3.1. Checks: §3.1.
- **T2, 1A and 1B text** (after T1, parallel with T3/T4). Files: `1A.yaml`,
  `1B.yaml`. Checks: §3.2.
- **T3, 1C content** (after T1, parallel). Files: `1C.yaml`, `1C.match.yaml`.
  Checks: §3.3.
- **T4, downstream** (after T1, parallel). Files: `2A.yaml`, `2A.match.yaml`,
  `2B.yaml`, `2C.yaml`, `3A.yaml`, `3C.yaml`, `catalog.yaml` (drop only).
  Checks: §3.4.
- **T5, snapshots and tests** (after T2-T4 merge). Files: `entry/*.json` and
  the tests and fixtures in §4. Steps: `entry_snapshots write`, then update
  tests. Checks: `story_cli fmt --check`; `names --check`; `pytest -n 4` on
  exactly the §4 update list. Budget 300 s. The full suite runs once, at the
  end, outside Ringer.

## 6. Storylet ordering check (1C)

Existing windows (target/latest): A 2/3, B 2/3, C 3/4, D 6/10, E 2/4, F 2/4,
G 2/4. New SL-1C-H is 3/4. That is ≥ B's target (it needs
`captives_confirmed_alive`, which B sets), equal to C's target, and its latest
(4) is before the window beat (turn 5). The stall beat is at turn 4. It is a
beat, not a storylet, and it is gated off once either outcome is set. **Pass.**

## 7. 1C nudge_text lines that disappear or change

- Removed with the old delivery: `The prisoner numbers on the board look familiar. $player wonders whether they match the missing-person lists if she copies them down.`
- Replaced: `Shapes move slowly in the processing area below the observation shaft. $player needs a longer look to be sure what she is seeing.` becomes the new `captives_confirmed_alive` nudge (§3.3).
- Replaced: `$theorist seems to know the way into the service level. $player wonders what he is waiting for.` becomes the new `service_level_access_known` nudge (§3.3).
- `possible_friend_reached` gets **no** `nudge_text`. The turn-4 stall beat
  does that job.

## 8. Owner decisions

- **D1.** Any reach counts as handing over the watch (one realization). The
  alternative is a separate empty-handed variant with its own 3A line, which
  costs more.
- **D2.** Add the `drop` command (T0), or allow three hand edits: the 2A.match
  delivery, the delivery's `scene:` key, and the catalog fact.
- **D3.** Designation literals: `C-118` and `C-118-07`.
- **D4.** Route-branch players also see the tag number in 3A. This is a
  bittersweet payoff: it was her on the ramp.

## Owner answers (2026-12-08)

- D1: yes, any reach counts as handing over the watch (one realization).
- D2: add the `drop` command (T0, Ringer run `story-drop`, started 2026-12-08).
- D3: rejected as written, then redesigned (this spec, §0.1). C-118-07 stays as the clue. At the ramp the only readable blanket is C-118-06: a stumble pulls back its hood. The hooded woman right behind it is unreadable, and nothing confirms that the blankets run in order. $player takes that risk herself.
- T0 (`drop`) is approved and running as Ringer run `story-drop`. T1 waits only on it for the drop steps in T4; T1 itself needs no `drop` and can start now.
- D4: accepted. Route-branch players also see the tag number in 3A; it is bittersweet, and $friend is still found later.

## Status (2026-12-09)

- T0 `drop`, T1 ids: applied. The two names `designation_group` and `friend_designation` were missed by T1 (the CLI's `add-name` was broken); fixed and added by Ringer `add-name-fix`.
- T2 applied directly through the CLI and verified. In T2's section above, the placement command used `''` in a shell string and would have lost the apostrophe; it was set through a script instead and reads `on $player's wrist`.
- 3B voice-channel gap: fixed (cue, earn condition, matcher).
- T3, T4 (with the 3C file strings above), T5: not started.
