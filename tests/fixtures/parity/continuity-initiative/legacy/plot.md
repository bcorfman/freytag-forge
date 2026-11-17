# Story 1373

**Genre:** Adventure / Conspiracy Thriller

> **Story specification note:** This story package is one specification made of seven co-equal files: `plot.md`, `world.yaml`, `knowledge.yaml`, `pacing.yaml`, `storylets.md`, `storylet-routes.yaml`, and `handoffs.yaml`. Each carries a distinct part of the story. This file holds narrative canon, scene order, dramatic beats, protected revelations, and intended meaning. The others hold world truth, player knowledge, pressure, optional situations, durable consequences, and fallback delivery. Read them together.
>
> Story changes start here. Any change to what happens, in what order, or what it means is made in `plot.md` first, then propagated out to every other file it affects. A change made in another file must never leave this plot saying something different.
>
> When files conflict, the developer settles it. Decide the intended story, record it in `plot.md` first, then bring the other files into line with it. Do not resolve a conflict by quietly editing whichever file is closest. A purely mechanical change that does not alter the story, such as a turn number, a fact ID, or wiring between facts, can be made in the other files alone, as long as `plot.md` still describes the story correctly afterwards.
>
> `participant_ids` and `item_ids` identify entities and items that are narratively relevant to a scene; they do **not** imply mandatory runtime dependencies. Hard dependencies, when any are required, are declared only in the runtime YAML files.

## Premise

The sudden disappearance of millions of people across the United States throws Claire Donovan’s life into turmoil when her best friend, molecular biology and biotechnology researcher and author Dr. Josephine Castillo, vanishes. Her search leads her through a fractured, post-disappearance America and into a conspiracy involving government officials, private corporations, secret detention facilities, and a plan to reshape the country through fear and controlled reconstruction.

## Overall Setting

The story takes place in a near-future, post-disappearance United States. Major cities remain inhabited but unstable. Transportation networks are failing, emergency laws have replaced normal civil protections, and shortages have caused communities to become isolated and suspicious.

Los Angeles is under a federal emergency administration. Military checkpoints divide neighborhoods, abandoned vehicles remain on major roads, and official broadcasts repeatedly blame the disappearances on an unexplained national catastrophe.

Beyond public view, a network of government and corporate facilities operates beneath abandoned industrial sites, military installations, and emergency-management centers.

## Principal Characters

### Claire Donovan

A 47-year-old former assessment lead for the U.S. Army with a background in Army intelligence, infrastructure, and operations who initially wants only to find her best friend. She is practical, persistent, and reluctant to trust conspiracy theories. Her knowledge of infrastructure and operations eventually makes her essential to infiltrating the conspirators’ underground facilities.

### Dr. Josephine Castillo

A 48-year-old molecular biology and biotechnology researcher and author whose research into genetics led her into secret contracts that place her at the center of the conspiracy. Although initially treated as someone Claire must rescue, she possesses crucial information and has continued investigating from inside captivity. Claire, her closest friend, is the only person who calls her "Josie"; everyone else addresses her as Dr. Castillo.

### Daniel Voss

A 54-year-old former software developer who now lives as an isolated conspiracy researcher estranged from his family. His warnings about a shadow emergency program were widely dismissed before the disappearances. He helps Claire but conceals his own past involvement in the program: writing AI software to identify threats to the conspiracy.

### Preston Whitlock

A 58-year-old former senior government official and the principal architect of the conspiracy. Preston believes democracy has become incapable of responding to national crises, and he and his wife are the only ones with the fortitude to reshape the country properly. He intends to replace our democracy with a centralized system controlled by selected government and corporate leaders.

### Diana Whitlock

Preston’s 56-year-old wife and the chief executive of a biotechnology and defense contractor. She oversees the technical operation that made the disappearances possible. Unlike Preston, she is motivated less by ideology than by survival, influence, and the opportunity to control the rebuilding of the country.

### Imprisoned senior official

A senior government official whom Preston has publicly blamed for the catastrophe. He is exhausted, observant, and has kept one piece of emergency authority out of Preston's hands.

### Officer Delgado

A young, polite federal patrol officer who works from a printed list and does not like what the list asks of him.

# Expanded Scene Outline

## Interactive pacing contract

The story is built for a maximum of 122 accepted player turns. A scene should not advance merely because its next reveal exists. Each scene gives Claire time to investigate, test a relationship, make a plan, and react when pressure changes the situation. The player may move more quickly by pursuing the central objective, but fast play still has to earn the scene's major change.

| Scene | Turn ceiling | Player-facing dramatic rhythm |
|---|---:|---|
| 1A | 15 | Search Josephine's house and read what the kitchen shows; form a theory; recover and interpret the card; optionally test the broadcast and hear the neighbor; evade a widening patrol search. |
| 1B | 13 | Work the dead drop; decide what Daniel is; test the route; escape a closing park. |
| 1C | Choice closes at 5; recovery open until 8, then withdrawal | Inspect the terminal; observe the captives; choose copying the numbers or asking Daniel about the route; follow Daniel at greater risk if the window closes. |
| 2A | 11 | Face the supervisor at the gate; prove the cooling fault is real; get inside cleanly or under watch. |
| 2B | 15 | Learn she was bait; confront Daniel in whispers as the audit passes; decide whether he may erase his name; hear from Josephine. |
| 2C | 16 | Face Diana in person; watch the purge order land; commit to transmit or rescue by acting; learn Josephine's harder third path. |
| 3A | 13 | Reach Josephine; document the experiments; prepare prisoners and codes; launch before the lockdown wins. |
| 3B | 14 | Confuse JANUS; force Diana's reckoning; survive Preston's betrayal; hold the relay through failing power. |
| 3C | 14 | Win the broadcast contest; secure the archive; guide the evacuation; absorb the national consequences and Phase Two. |

# Scene 1 — The Search Begins

**Freytag Function:** Exposition, inciting incident, and the beginning of the rising action

**Central Plot:** Claire searches for Josephine in the chaotic aftermath of the disappearances. What begins as a personal search becomes evidence that the missing people were deliberately selected and removed.

**Primary Characters:**

* Claire Donovan
* Dr. Josephine Castillo
* Daniel Voss

## Scene 1A — Josephine’s Disappearance
---
scene_id: 1A
location_id: castillo_home
scripted_opening: true
freytag_phase: exposition
objective: Find evidence of Josephine's disappearance
participant_ids: [claire, josephine, patrol_officer, frank_tillman]
item_ids: [memory_card, josephine_phone, claire_laptop, josephine_drawer, workstation_chair, truck_driver_seat, truck_passenger_seat, claire_truck, josephine_workstation, back_door, house_gate, josephine_tea_mug, josephine_reading_glasses, manuscript_pages, kitchen_calendar, lake_photograph, back_door_splinters, back_door_deadbolt, truck_radio]
character_placements:
  claire: {parent: kitchen}
  frank_tillman: {parent: outside_house, text: "the elderly neighbor from next door, at the fence between the yards"}
item_placements:
  memory_card: {parent: josephine_drawer, under: true}
  josephine_phone: {parent: kitchen, text: on the kitchen floor}
  claire_laptop: {parent: truck_passenger_seat, text: on the passenger seat of Claire's truck}
  truck_driver_seat: {parent: claire_truck}
  truck_passenger_seat: {parent: claire_truck}
  claire_truck: {parent: outside_house}
  josephine_workstation: {parent: kitchen, text: across the kitchen from the back door}
  back_door: {parent: kitchen}
  house_gate: {parent: outside_house, text: at the front of the house}
  josephine_drawer: {parent: josephine_workstation, part_of: true, text: in Josephine's workstation}
  workstation_chair: {parent: kitchen, text: at Josephine's workstation}
  josephine_tea_mug: {parent: josephine_workstation, text: on Josephine's workstation}
  josephine_reading_glasses: {parent: josephine_workstation, text: folded on her manuscript pages}
  manuscript_pages: {parent: josephine_workstation, text: marked in red pen}
  kitchen_calendar: {parent: kitchen, text: a paper calendar hanging on the wall by the refrigerator}
  lake_photograph: {parent: kitchen, text: "held to the refrigerator by a pear-shaped magnet, showing Claire and Josephine at a lake"}
  back_door_splinters: {parent: kitchen, text: around the back door frame}
  back_door_deadbolt: {parent: kitchen, text: on the back door}
  truck_radio: {parent: claire_truck}
setting_facts:
- Sirens carry from the next street.
- A dog barks behind the empty house next door.
- The rest of the house is quiet. Josephine is not in it.
entry_text: "Josephine's text came in a little after 4:00am, lost among the emergency alerts while Claire finished a late-night shift. She missed it by minutes. When she read it, her stomach dropped. Every call back failed. Claire ran for her truck and drove as hard as the streets allowed, past sirens, ambulances, police cars, and intersections blocked for no reason anyone would explain. Was she hurt? Taken? Gone? Not knowing was the worst of it. She found the back door forced and let herself into the kitchen.\n\nThe kitchen was wrong at a glance. Josephine's chair lay tipped over at her workstation across the room, and her tablet and work bag were nowhere in sight. A mug sat on the workstation beside a stack of manuscript pages. The calendar and the lake photograph hung by the refrigerator, where they always had. Claire was too frantic to read any of it yet. She called Josephine's name.\n\n"
transition_ids: [t_1a_1b]
bridge_text:
  t_1a_1b: >-
    Claire starts the truck and heads for the park, avoiding checkpoints and emergency patrols.
---

**Setting:** Josephine’s house

**Characters:**

* Claire Donovan
* Dr. Josephine Castillo

**Plot:** Claire arrives at Josephine's house shortly after the mass disappearance and discovers that Josephine is missing. Evidence inside the house suggests that she could have been taken rather than simply vanishing with the others.

**Hidden canon:** Josephine hid a memory card for Claire, taped beneath the drawer in Josephine's workstation. It stays hidden until Claire finds it.

**Established timeline:** Around midnight, once she knew she was being watched, Josephine carved Claire's initials into the drawer with her letter opener and taped the card beneath it. At 4:07am she texted Claire ("Come to the house. Don't call.") and began a recording. The recording ends when intruders enter. They take her tablet and work bag and miss the card. The break-in was staged from inside. The patrol that arrives later is a second pass for one item their inventory lists as "removable media, not recovered."

### Scene 1A.1 — Josephine Is Gone

**Details:** missing tablet and work bag; splintered back door frame and thrown deadbolt; lukewarm mug of tea; folded reading glasses on manuscript pages; wall calendar and lake photograph; CJD initials carved in drawer

Claire reaches Josephine's neighborhood after navigating traffic jams, emergency vehicles and frightened people on a wide scale. Claire takes in the room at a glance on arrival but is too frantic to read it yet. A few turns in, once she steadies herself, she reads the back door properly. Josephine is missing, but the house does not read as a burglary. It reads as a person's last hour:

* Josephine's tablet and work bag are missing and not in their normal spots.
* The chair at Josie's workstation has been overturned.
* A mug of tea sits on the workstation with the bag still in it, faintly warm. Josephine made it near the end.
* Her reading glasses lie folded on a stack of manuscript pages marked in red pen. She never goes anywhere without them.
* The wall calendar has Saturday circled in her handwriting: *K — lemon cake.* It is Claire's birthday.
* On the refrigerator, held by a pear-shaped magnet, a photograph of the two of them at a lake.
* The back door shows signs of forced entry, but the splinters around the frame point outward, away from the house. It was broken from inside. The deadbolt is still thrown. The house is otherwise undisturbed, not burglarized.

The rest of the house is quiet and empty; Josephine is not in it.

Claire knows Josephine would not leave her kitchen like this.

Claire notices the drawer on Josephine's workstation has Claire's initials 'CJD' newly carved into it, making it worth looking at more closely. Claire did not carve them. In college they hid notes beneath desk drawers, and Josephine has always known where Claire would look.

When Claire opens the drawer, it slides out to reveal a stapler, spare batteries, pens, and binder clips. When she closes it again, it rides high in its frame, leaving a thin gap beneath its lower edge wide enough for Claire's fingers.

### Scene 1A.2 — Josephine’s Last Investigation

**Details:** Josephine's memory card; Claire's laptop in her truck; Continuity Initiative files; population stabilization centers; Josephine’s research notes

Josephine's phone uses a passcode. Claire knows it because Josephine is her best friend. Claire's own phone unlocks when it recognizes her face. It has no passcode. Claire's laptop needs no password.

On Josephine's phone, Claire finds the 4:07am text and then her own unanswered calls. If Officer Delgado is in the kitchen, his watching makes her uneasy.

Claire searches beneath the drawer and finds Josephine's memory card taped there. She takes the card out to her truck and opens it on her laptop.

The card contains fragments of Josephine’s research into a federal emergency program called the **Continuity Initiative**. Josephine titled the folders after their old dorm, so only Claire would read them as a message.

The files show that private contractors constructed dozens of enormous “population stabilization centers” before the disappearances. Officially, the centers were designed as shelters for natural disasters and biological attacks.

Josephine’s notes contain one alarming sentence:

> They are not preparing to protect people. They are preparing to choose who remains.

### Scene 1A.3 — The Interrupted Message

**Details:** voice recording; government tracking; imminent activation event; someone entering house; Josephine whispers; national catastrophe; radio and looping emergency broadcast

On the card, Claire finds a damaged voice recording Josephine attempted to send shortly before she disappeared. In it, Josephine says government officials have been tracking her and that a planned “activation event” is imminent.

Before naming her source, Josephine hears someone enter the house. The recording ends after she whispers:

> Claire, do not trust the emergency broadcasts.

This becomes the story’s **inciting incident**. Claire realizes Josephine’s disappearance may be connected to the national catastrophe.

Claire can test the warning with her own skills. The truck radio carries the same emergency statement every few minutes. If she listens and times two passes, it is the same ninety seconds, word for word. It is a loop, not a live voice. This is optional and costs two turns.

### Scene 1A.4 — The First Threat

**Details:** federal emergency patrol led by Officer Delgado; Josephine’s office search; Josephine's memory card; Frank Tillman at the fence; marked front gate; reflective tape

Frank Tillman, a retired bus driver in his seventies, stands at the fence between the yards. His wife is one of the missing. He saw county vans near 3:40 with no markings Claire can read, and two men with a clipboard checking the addresses on the street. They skipped the house next door. He is not sure what he saw, and he says so. He will not repeat it to the patrol.

An emergency patrol arrives at Josephine's home unusually quickly. Officer Delgado, young and polite, works from a printed list. He conducts a quick welfare check and a targeted look at Josephine's work area, asking specifically about her research and findings. He studies the lake photograph on the refrigerator a beat too long. He does not open the drawer. If Claire has not taken the card, or takes it out of his sight, he finds nothing. If she takes it while he is watching, he challenges her, and the patrol's suspicion follows her out of the house.

After the patrol leaves, Claire notices that one officer has quietly marked the front gate with a strip of reflective tape.

She understands that the authorities intend to return.

## Scene 1B — The Lead in the Park
---
scene_id: 1B
location_id: los_angeles_park
freytag_phase: rising_action
objective: Follow Josephines lead and survive the park
participant_ids: [claire, daniel, josephine]
character_placements:
  daniel: {parent: los_angeles_park, text: watching Claire in the park}
item_ids: [memory_card, transit_card, number_sequence, josephine_photograph, park_bench, service_gate, storm_drain, claire_truck, park_bicycle, picnic_blanket, picnic_thermos, picnic_cups, park_fence, dog_leash, park_loudspeaker, checkpoint_barrier, gate_keypad]
item_placements:
  park_bench: {parent: los_angeles_park}
  park_bicycle: {parent: los_angeles_park, text: on its kickstand beside the path}
  picnic_blanket: {parent: los_angeles_park, text: spread on the grass}
  picnic_thermos: {parent: picnic_blanket, text: beside the cups}
  picnic_cups: {parent: picnic_blanket, text: one tipped over and one still half full}
  park_fence: {parent: los_angeles_park, text: along the edge of the grass}
  dog_leash: {parent: park_fence, text: tied to the fence with its loop empty}
  park_loudspeaker: {parent: los_angeles_park, text: on a pole near the service path}
  checkpoint_barrier: {parent: los_angeles_park, text: at the park entrance}
  gate_keypad: {parent: los_angeles_park, text: beside the service gate}
  service_gate: {parent: los_angeles_park}
  storm_drain: {parent: los_angeles_park}
  transit_card: {parent: park_bench, under: true}
  number_sequence: {parent: park_bench, under: true}
  josephine_photograph: {parent: park_bench, under: true}
  claire_truck: {parent: los_angeles_park}
setting_facts:
- Dry leaves skitter across the empty paths.
entry_text: "The park was quieter than the streets around it. The clues led Claire to an ordinary bench near the service path. She crossed the damaged grounds, kept clear of the checkpoints, and knelt beside the bench.\n\n"
transition_ids: [t_1b_1c]
bridge_text:
  t_1b_1c: >-
    The park pursuit was behind them. Claire and Daniel headed for the freight terminal along the transport route.
---

**Setting:** Claire’s neighborhood and a damaged public park in Los Angeles

**Characters:**

* Claire Donovan
* Daniel Voss
* Dr. Josephine Castillo, through recordings and evidence

**Plot:** Claire follows clues left by Josephine and discovers that the disappearances were coordinated through disguised emergency operations.

**Hidden canon:** Josephine left a transit token, a handwritten number sequence and her photograph under the park bench. All three stay hidden until Claire searches beneath the bench. She retrieves them together and keeps them with her. Finding them does not identify the transport route or the man in the photograph.

**Established timeline:** For months Josephine used this bench to meet her confidential source, Daniel. She left the cache the night before she was taken, and she put Daniel's photograph in it so that Claire would know him on sight and not mistake him for the enemy. The loudspeaker on the pole by the service path has repeated one ninety-second emergency statement since the morning of the disappearances. The people who sat on the picnic blanket drank emergency water from a county distribution point, and only one of them was taken.

### Scene 1B.1 — Josephine’s Dead Drop

**Details:** ordinary park bench; damaged grounds; service path; checkpoints; emergency patrols; abandoned picnic and bicycle; loudspeaker on its pole

Josephine’s files reference an ordinary park bench where she exchanged information with a confidential source. Claire travels there while avoiding checkpoints and emergency patrols. The bench could be nothing, or it could hold the only lead Josephine prepared for her. Looking the bench over shows the shadowed space beneath it, deep enough for Claire to reach under.

Claire searches beneath the park bench and retrieves Josephine's transit token, handwritten number sequence and photograph. She keeps all three with her. Comparing the token with the sequence identifies a freight route out of the city. Studying the photograph reveals that it shows the man watching her. Showing it to him gives him a reason to identify himself.

The records suggest that the mass disappearance was preceded by years of secret tests.

The park reads as a moment cut short. A bicycle stands on its kickstand where no one will ride it. A dog leash is still tied to the fence, its loop empty. On a picnic blanket two cups sit beside a thermos: one cup is tipped over, and the other is still half full. A loudspeaker on a pole near the service path repeats the same emergency statement, and at the park entrance a checkpoint barrier stands with no one at it. Nothing here is a clue yet. It shows how many people were taken from ordinary afternoons, and that someone was left sitting beside each of them.

### Scene 1B.2 — The Man Following Her

**Details:** stranger in the park; abandoned service tunnels; emergency patrol; Daniel Voss; Continuity Initiative; the stranger mouthing the broadcast

Claire notices a man watching her from across the park. Believing the man works for the government, Claire attempts to escape through abandoned service tunnels beneath the park. If Claire speaks to him before he is identified, the man refuses to give his name and tells her to keep her voice down because patrols are nearby.

When the loudspeaker starts its statement again, the man mouths the words a half-beat ahead of it. He stops when he sees Claire watching. If she asks, he says that anyone made to repeat something long enough learns it.

The man watching Claire waits near the service path. Once Claire has recovered Josephine's photograph, she can show it to him. She can also question him about Josephine.

The man follows but saves Claire when an emergency patrol corners her. He identifies himself as Daniel Voss, the person in Josephine’s photograph.

Daniel says Josephine contacted him because he had once worked on the Continuity Initiative.

### Scene 1B.3 — Daniel’s Warning

**Details:** contaminated emergency water; disguised response teams; evacuation tunnels; missing registrations; communications outages; falsified casualty data; the thermos on the picnic blanket

Daniel explains that the disappearances were not instantaneous. During the hours before the public became aware of the event, selected people were:

* Drugged through contaminated emergency water supplies
* Removed by disguised response teams
* Transported through evacuation tunnels
* Registered as missing before local authorities understood what had occurred

The scale was hidden by communications outages, manufactured panic, and falsified casualty data.

Daniel claims the missing are still alive, but he refuses to explain how he knows.

The thermos on the picnic blanket carries a county emergency-water label, and a lot number is stamped on its cap. Its twin cup sits beside it, still half full. Someone sat here, drank, and was taken, and the person beside them was not.

### Scene 1B.4 — The Park Ambush

**Details:** tactical team; storm-drain system; specialized codes; secured service gate; government systems; Daniel’s hidden involvement; gate keypad

A tactical team arrives, proving Claire was tracked from Josephine's house. Claire and Daniel escape through a storm-drain system, but Daniel is forced to use specialized codes to unlock a secured service gate.

At the secured service gate Daniel does not look at the keypad. His fingers know it. The storm-drain grate lifts without a sound, its latch freshly oiled, as if someone prepared this way out ahead of time.

Claire realizes Daniel retains access to government systems and may be more deeply involved than he admits.

## Scene 1C — Discovery of the Facility
---
scene_id: 1C
location_id: freight_terminal
freytag_phase: rising_action
objective: Observe the transfer and choose what to secure
participant_ids: [claire, daniel, josephine]
companions: [daniel]
item_ids: [transit_card, claire_truck, service_entrance, prisoner_number_record, tire_tracks, air_vents, water_pallets, identification_numbers, overhead_speaker]
character_placements:
  captives: {parent: processing_line, text: moving through the processing line below}
item_placements:
  claire_truck: {parent: freight_terminal}
  service_entrance: {parent: freight_terminal}
  prisoner_number_record: {parent: processing_line}
  tire_tracks: {parent: loading_docks, text: crossing the loading docks}
  air_vents: {parent: loading_docks, text: humming along the dock wall}
  water_pallets: {parent: loading_docks, text: shrink-wrapped by the loading doors}
  identification_numbers: {parent: processing_line, text: inked on each forearm}
  overhead_speaker: {parent: processing_line, text: on a bracket above the line}
entry_text: >-
  Josephine's lead brought Claire and Daniel to the freight terminal.
  It was supposed to be abandoned. Fresh tire tracks crossed the loading docks.
  The air vents hummed. Daniel said, "Check the loading docks for signs of activity.
  The observation shaft gives us a view below. Let's find out what is happening
  before we try to get inside."
transition_ids: [t_1c_2a]
bridge_text:
  t_1c_2a: >-
    Claire and Daniel withdraw from the terminal to prepare a way inside.
---

**Setting:** The freight terminal, its loading docks, and the observation shaft above the processing line

**Characters:**

* Claire Donovan
* Daniel Voss
**Plot:** Claire and Daniel investigate an active freight terminal. Daniel points Claire toward the observation shaft. Once she has studied the captives, he offers a choice: copy their numbers or ask him about the transfer route. If the transfer leaves first, he offers a riskier attempt through the service entrance.

### Scene 1C.1 — Following the Transport Route

**Details:** abandoned freight terminal; structural modifications; fresh tire tracks; humming air vents; heavy electrical service; water pallets by the loading doors; the park's emergency statement from below

Josephine’s lead brings Claire and Daniel to a supposedly abandoned freight terminal. Claire recognizes that recent structural modifications conceal something larger below.

Fresh tire tracks, air vents, and unusually heavy electrical service confirm that the site remains active.

Pallets of bottled emergency water stand shrink-wrapped by the loading doors. If Claire read the thermos in the park, the lot numbers match: the water in the park came from here. Under the hum of the vents a speaker below plays the same emergency statement as the park loudspeaker, word for word. Nothing here is proof yet. It ties the park to the terminal.

Daniel points Claire toward the observation shaft. He asks her to study the people on the processing line before they try to enter.

### Scene 1C.2 — Proof of the Captives

**Details:** observation shaft; sedated prisoners; processing line; identification numbers; woman resembling Josephine; service entrance; Daniel at the top of the stairs with his back to the processing line, watching the door

Through the observation shaft, Claire can study the sedated prisoners moving along the processing line. Studying them confirms that they are alive. If she looks for Josephine, she spots someone in the line who looks like Josephine, but she can't be sure. The woman goes around the corner out of sight before Claire can be certain, and guards standing over the prisoners block her from investigating further. The transfer is still moving.

While Claire studies the line, Daniel stays at the top of the stairs with his back to it. He watches the door. If she looks at him, he says only, "Somebody has to watch the door." He does not say what he knows about the line.

Daniel offers two ways to use the remaining time. Claire can copy the prisoner numbers for stronger proof. She can instead ask him about the transfer route. His help gives them a service approach, but costs Claire the chance to copy the full number set. There is time for one choice.

Copying the numbers produces the prisoner number record. Asking Daniel earns the service approach. Either choice gives them a reason to pull back and prepare their entry into the facility.

If the window closes first, the view down the observation shaft goes dark. Daniel offers to lead Claire through the service entrance at greater risk. His offer does not open the entrance, establish the route, or move Claire. Following him earns the service approach. Claire loses the number set. The sweep closes in. They then withdraw to prepare their entry.

If Claire still does not act, Daniel urges her to take the service entrance. If she waits three turns after the window closes, the sweep reaches the loading docks and Daniel pulls her out. They leave with no numbers and no route, and they must find another way in. The withdrawal grants no proof, copied numbers, route or trust.

The closure alone grants no proof, confirmed sighting, copied numbers, route, or decision to infiltrate. Josephine's identity remains uncertain. Daniel says nothing about his past work or the wider conspiracy.

### Scene 1C.3 — Relocated

**Details:** transfer window; empty processing line; later-scene evidence

Scenes 1C.3 and 1C.4 await relocation to a later scene. Candidate homes are 2C.1 and 3B.2.

# Scene 2 — The Infiltration

**Freytag Function:** Rising action, progressive complications, midpoint revelation, and crisis

**Central Plot:** Claire and Daniel prepare to enter the facility, gather evidence, and locate Josephine. Their alliance is strained when Claire discovers Daniel’s connection to the conspiracy.

**Primary Characters:**

* Claire Donovan
* Daniel Voss
* Preston Whitlock
* Diana Whitlock
* Dr. Josephine Castillo

## Scene 2A — False Identities
---
scene_id: 2A
location_id: facility_perimeter
freytag_phase: rising_action
objective: Get inside by proving the cooling system is failing
participant_ids: [claire, daniel, shift_supervisor]
companions: [daniel]
item_ids: [transit_card, hideout_servers, inspection_console, facility_gate, cooling_manifold, cooling_service_archive_panel, inspector_badges, alarm_log, return_line, security_camera]
item_placements:
  hideout_servers: {parent: daniel_hideout}
  inspection_console: {parent: infrastructure_corridors}
  facility_gate: {parent: facility_perimeter, text: at the facility perimeter}
  cooling_manifold: {parent: facility_perimeter, text: just inside the facility gate}
  inspector_badges: {parent: claire, text: clipped to the front of each jacket}
  alarm_log: {parent: facility_perimeter, text: on the tablet the supervisor carries}
  return_line: {parent: facility_perimeter, text: carrying water back from the corridors into the cooling manifold}
  security_camera: {parent: facility_perimeter, text: on a pole above the cooling manifold with its lens turned toward the gate}
  cooling_service_archive_panel:
    parent: infrastructure_corridors
    text: beside the inspection console in the infrastructure corridors
setting_facts:
- The cooling-service archive panel has a slotted face.
- The cooling-service archive panel leads directly from the infrastructure corridors into the records archive.
- The cooling-service archive panel opens with a push.
- The cooling-service archive panel has no lock.
- The cooling-service archive panel has no keypad.
- The cooling-service archive panel has no screen.
- Using the cooling-service archive panel requires no further credentials.
character_placements:
  claire: {parent: facility_perimeter}
  daniel: {parent: facility_perimeter}
  shift_supervisor: {parent: facility_perimeter, text: walking out from the facility gate with a tablet and the work order}
entry_text: "One night in Daniel's hideout had turned years of leaked Continuity Initiative documents into two inspector badges and a work order for a cooling-water fault. Now the badges had to work. Claire and Daniel stood at the facility gate while a shift supervisor walked out to meet them, reading the work order with a frown. \"Nobody scheduled you,\" he said. \"If there is a fault, show me. The cooling manifold is just inside the gate. Put your hands on the lines, read the gauge, trace the vent, and tell me exactly what is failing.\" Daniel murmured, \"This is your field, Claire. Be precise.\"\n\n"
entry_variants:
- requires: [processing_numbers_copied]
  text: "Claire still has the copied prisoner numbers. The codes on the supervisor's work orders look like the same system."
- requires: [service_level_access_known]
  text: "Daniel knows the service approach. If they get past this man, he can take them around the second checkpoint."
transition_ids: [t_2a_2b]
bridge_text:
  t_2a_2b: >-
    The supervisor left them at the inspection console in the infrastructure corridors. Behind it, the cooling-service
    panel led into the records archive.
---

**Setting:** The facility gate, its cooling manifold, and the infrastructure corridors beyond

**Characters:**

* Claire Donovan
* Daniel Voss
* The shift supervisor

**Plot:** Claire and Daniel arrive at the facility as outside cooling-water inspectors. A doubtful shift supervisor will not accept their paperwork and makes Claire prove the fault. The fault is real. Claire's Army infrastructure experience, not the forged credentials, gets them inside. Unknown to them, a camera has already marked Daniel.

### Scene 2A.1 — Daniel’s Hideout

**Details:** abandoned communications center; leaked documents; inspector badges; forged work order; one night

The scene does not play in the hideout. Daniel's hideout sits inside an abandoned communications center, full of servers, salvaged hardware and years of leaked Continuity Initiative documents. He was preparing for this long before the disappearances, after he tried to expose the program and was dismissed as unstable. In one night there, he and Claire built two inspector badges and a work order for a cooling-water fault.

The hideout is backstory Claire can ask Daniel about. It is not a place the player must work through.

### Scene 2A.2 — The Infiltration Plan

**Details:** facility gate; shift supervisor; unscheduled inspection; cooling-water readings; ventilation readings; inspector badges; alarm log

The scene opens at the facility gate. The facility's cooling-water and ventilation readings have been unstable for weeks, which is why an outside inspection is believable. The plan is simple: get past the gate, reach the infrastructure corridors, and find the records.

A shift supervisor comes out to meet them. He has no record of the inspection and does not trust paperwork he did not ask for. He is the person in the way.

The badges are good work. If Claire asks how they got them right in one night, Daniel says, "The readers only check three things. I know which three." He says it too easily, and he does not say how he knows.

The supervisor carries a tablet with the alarm log. If Claire reads it, the cooling alarm has fired forty times in three weeks, and every one was closed from upstairs as a sensor fault. None carries his name. He reset the gauge himself each time, and each time the pressure came back down. That is why he is angry, and why he wants proof and not paperwork.

### Scene 2A.3 — Entering the Facility

**Details:** cooling manifold; real fault; Claire's expertise; supervisor's test; pumps and the heavy door; infrastructure corridors; inspection console

The supervisor will not argue at the gate. He walks them to the cooling manifold and says, "Show me."

The fault is real. A pressure problem in the cooling water is getting worse, and the ventilation is masking it. Claire finds it the way she would have in the Army, by feel, by gauge and by tracing the lines, and she explains in her own words what will fail if nobody fixes it. The supervisor has been blamed for alarms he could not explain. Hearing the real cause changes his manner.

The return line carries water back from the corridors into the manifold. Tracing it upstream shows where it comes from. It shares its feed with the pumps that keep the lower levels dry, and a heavy door across the corridor beyond holds water back. If the pressure fails, the pumps lose power first. This is a fact about the building and not a plan. Nothing here lets her touch either one.

If Claire has the copied prisoner numbers, she recognizes the processing-line codes on his work orders. If she knows the service approach, Daniel steers them around the second checkpoint, and the supervisor notices the shortcut.

A convincing explanation earns them restricted access to the infrastructure corridors. A vague or overlong one still gets them in, but the supervisor logs them for a follow-up audit and keeps an eye on them. If Claire stalls, his patience runs out and he escorts them in himself, to watch. Every path reaches the corridors.

The corridor inspection console accepts their temporary credentials long enough to show water-pressure, ventilation, door and lighting diagnostics. Claire notes its limits before they move on: it can report faults and cycle noncritical systems, but it cannot open detention cells or change the main flood controls.

### Scene 2A.4 — The First Complication

**Details:** security camera; facial recognition; former developer; quiet alert; Diana Whitlock

While Claire works the manifold, a security camera turns toward Daniel and stays on him. The narration may show the camera. Neither Claire nor Daniel remarks on it.

If Claire looks at the camera, she sees only that it has turned and stays on Daniel. Daniel does not look up. She learns nothing she can use from it.

Facial recognition has identified Daniel as a former Continuity Initiative developer and contractor. Instead of raising a general alarm, the system quietly alerts Diana Whitlock. Diana orders security to watch Daniel rather than arrest him. She wants to know why he has returned and whom he has brought.

Claire and Daniel do not know their infiltration has been compromised.

## Scene 2B — Evidence and Betrayal
---
scene_id: 2B
location_id: janus_archive
freytag_phase: rising_action
objective: Find the truth in the archive before the audit finds them
participant_ids: [claire, daniel, josephine, shift_supervisor]
companions: [daniel]
item_ids: [archive_terminals, medical_terminal, cooling_service_archive_panel, build_record, transfer_queue]
item_placements:
  archive_terminals: {parent: janus_archive}
  medical_terminal: {parent: janus_archive}
  build_record: {parent: janus_archive, text: below the personnel records on the archive terminals}
  transfer_queue: {parent: janus_archive, text: in the transfer listing on the archive terminals}
  cooling_service_archive_panel: {parent: infrastructure_corridors}
character_placements:
  shift_supervisor: {parent: janus_archive, text: leading the audit sweep between the archive stacks}
setting_facts:
- The cooling-service archive panel connects the infrastructure corridors to the records archive.
- The cooling-service archive panel opens with a push.
- Claire has already reached the records archive.
- The archive terminals are available for investigation.
entry_text: "Claire and Daniel came through the cooling-service panel into the records archive just as the lights came up at the far end. An audit sweep had started. Voices and footsteps were working their way down the aisles toward them. They had a few minutes among the archive terminals. Daniel whispered, \"Use the archive terminals. Pull your own file first. My name may be on whatever you find. If it is, let me delete it before we copy the files, or tell me to leave it. Your call.\"\n\n"
entry_variants:
- requires: [cover_suspected]
  text: "The supervisor had logged them at the gate, and the audit sweep had started early because of it. The voices were already close, working down the nearest aisle. Claire and Daniel had barely a minute among the archive terminals."
transition_ids: [t_2b_2c]
bridge_text:
  t_2b_2c: >-
    Claire and Daniel slipped out of the archive with the copied files. In the command corridor beyond, doors were
    already closing at both ends.
---

**Setting:** The facility’s records archive, its stacks and terminals, during an audit sweep

**Characters:**

* Claire Donovan
* Daniel Voss
* The shift supervisor, leading the audit
* Dr. Josephine Castillo, through the medical terminal

**Plot:** Claire and Daniel reach the archive as an audit sweep begins. One file tells Claire that she was left behind as bait and that Daniel built the system that chose the missing. She confronts him in whispers while the audit passes. Then Josephine answers her.

### Scene 2B.1 — The Selection Algorithm

**Details:** audit sweep; records archive; archive terminals; Claire's own file

The audit sweep is the pressure. The shift supervisor and his staff are working down the aisles. If he logged Claire and Daniel for a follow-up audit in 2A, the sweep starts closer and moves faster.

Claire does not have to search file after file. The first thing she pulls is her own record. It names the system that made it: an artificial-intelligence system called **JANUS**.

JANUS analyzed government, financial, medical, employment, education, and communications data to classify every American according to:

* Usefulness to national reconstruction
* Likelihood of organized resistance
* Political influence
* Psychological vulnerability
* Family and social connections
* Potential value as leverage over others

Josephine was taken because JANUS predicted that her research and public credibility could unite opposition after the disappearance.

### Scene 2B.2 — Claire Was Bait

**Details:** Claire's classification; RETAINED; predicted to lead investigators to Voss; anticipated journey; accessible evidence; held transfers

Claire's record is short. It reads: **RETAINED — predicted to lead investigators to VOSS.**

She was left behind on purpose. Preston expected her to look for Josephine, find Daniel and lead security to his hidden network. Security left parts of Josephine's evidence where Claire could find them.

The terminals also list the transfer queue. If Claire opens it, dozens of prisoner transfers are being held, each pushed back a week under a maintenance ticket, and every ticket is closed with the same code: sensor fault. It is the excuse the building uses for anything it does not want to look at, the same one that closed the supervisor's forty alarms. Someone is using it on purpose. Claire does not know who yet.

Claire realizes that every step she has taken may have been anticipated. Directly below her record is the JANUS build record. Its author is Daniel Voss.

### Scene 2B.3 — Daniel’s Role

**Details:** JANUS build record; whispered confrontation; the stacks; Daniel's request; his name; the badge readers' three checks

The audit is coming down the aisle. Claire confronts Daniel crouched between the shelves, in whispers, while footsteps pass on the other side. A raised voice or a sudden move could give them away.

Daniel admits that he helped write the AI software used to identify people at risk during national emergencies. When he learned that Preston meant to use it for mass detention and political control, he tried to destroy the project. He failed and fled. Josephine knew about his involvement and believed his access was the only way to expose the program.

Claire feels betrayed. She suspects he may still be manipulating her to erase evidence of his own guilt.

If she reads the access section of the build record, it lists the three things the badge readers check. They are the three Daniel said he knew at the gate. That is how two badges were forged in one night, and it is the sharpest thing she has to say to him. Daniel watches her read and says nothing.

Then Daniel asks for exactly that. Before they copy the files, he wants to delete his name from the build record. "Let me fix this one thing."

* If Claire refuses, Daniel complies, stung. The evidence stays intact, and trust between them is colder.
* If Claire lets him, trust warms, but his name is gone from the record. Only his own word can prove his role later.

Either way, Claire copies the JANUS files and keeps them with her. If the audit reaches them before she decides, Daniel's name stays.

### Scene 2B.4 — Josephine’s Hidden Resistance

**Details:** medical terminal; maintenance line; Josie; one reply; Josephine alive; the shift supervisor; the ticket header

As they move to leave, the medical terminal in the archive prints a maintenance line. It is in Josephine's private phrasing, and it ends with "Josie," the name only Claire uses for her. Josephine has been using her access to the medical terminal to alter prisoner classifications, delay transfers and send coded messages through maintenance reports.

Claire can type one reply. Josephine answers once. She is alive. She is working against the facility from inside. She will send a route when she can. She says nothing about an uprising or the broadcast system.

Josephine is not waiting to be rescued. That changes how Claire leaves the archive.

Claire has reason to doubt a message that finds her. She was left behind as bait. If she has seen the held transfers, she can check the maintenance line against them: it carries the same ticket header and the same closing code, sensor fault. Whoever held the transfers wrote it. This is also how Josephine's later messages travel, hidden among the maintenance reports nobody reads.

If the audit reaches them first, the shift supervisor sees them and does not raise the alarm. He lets them go. He is one of the workers Josephine has quietly recruited, though Claire does not learn that here.

## Scene 2C — The Trap Closes
---
scene_id: 2C
location_id: purge_chamber
freytag_phase: crisis
objective: Get free of Diana and commit to a move before the purge
participant_ids: [claire, daniel, josephine, diana]
companions: [daniel]
item_ids: [copied_janus_files, broadcast_uplink, transfer_carts, corridor_camera, monitor_light, cart_tags]
item_placements:
  copied_janus_files: {parent: claire}
  broadcast_uplink: {parent: purge_chamber, text: at the end of the command corridor}
  transfer_carts: {parent: purge_chamber, text: at the other end of the command corridor}
  corridor_camera: {parent: purge_chamber, text: "over the guards at the near end of the command corridor, its lens held on Daniel"}
  monitor_light: {parent: purge_chamber, text: burning steady amber beside the one outbound channel on the broadcast uplink}
  cart_tags: {parent: purge_chamber, text: on the rails of the transfer carts}
character_placements:
  diana: {parent: purge_chamber, text: standing between her guards in the command corridor}
  corridor_guards: {parent: purge_chamber, text: holding both ends of the command corridor}
entry_text: "Guards closed the command corridor at both ends. Then a woman in an executive's suit walked between them, unhurried, a tablet under her arm. She looked at Daniel first. \"I wondered when you'd come back,\" said Diana Whitlock. \"Preston means to kill everyone below us, my people too. Help me remove him, Daniel, and I will give you Josephine.\" Claire still carried the copied JANUS files.\n\n"
transition_ids: [t_2c_3a]
bridge_text:
  t_2c_3a: >-
    The purge clock was running. Josephine's route led down into the detention levels, and the plan was now one combined
    mission: broadcast the truth and free the captives.
---

**Setting:** A command corridor on the facility’s command levels, above the detention sectors

**Characters:**

* Claire Donovan
* Daniel Voss
* Diana Whitlock
* Dr. Josephine Castillo, through the maintenance network
* Preston Whitlock, through his orders

**Plot:** Diana corners Claire and Daniel in person and makes her offer face to face. Preston's purge order arrives in the middle of it. Daniel's apparent acceptance gets them free. Claire commits to sending the evidence or rescuing captives by acting on it, and Josephine then shows her a way to do both.

### Scene 2C.1 — Diana’s Offer

**Details:** command corridor; Diana in person; guards at both ends; offer to Daniel; Josephine's release

Diana has watched them since the camera turned toward Daniel in 2A. She comes herself. Guards hold both ends of the corridor. A camera over the guards has the same slow turn as the one at the manifold, and it stays on Daniel the whole time she talks.

She makes her offer to Daniel in front of Claire. Preston has become unstable, she says. He means to kill the prisoners and the lower-level conspirators once the new government is in place. If Daniel helps her remove Preston and take control of the Continuity Initiative, she will release Josephine.

Claire can speak, bluff, threaten or stay silent. Diana answers her, but she is negotiating with Daniel.

### Scene 2C.2 — The Purge Order

**Details:** Diana's tablet; purge order; corrupted JANUS records; her own people; Preston's broadcast; Daniel's yes

Mid-conversation, Diana's tablet chimes. Preston has learned that Josephine's network corrupted the JANUS records. He has ordered a full transfer of the most valuable captives and the destruction of everyone else. The purge begins within hours. The order includes Diana's own staff. Her face changes.

At the same time, Preston is preparing a national broadcast claiming he has found survivors of the catastrophe. He will release a few selected captives to give his new emergency government legitimacy.

Daniel says yes to Diana. The guards stand down, and the corridor camera, which has held on him through the whole offer, swings back to its slow sweep. Diana has called off the watch. If Claire looks up, she sees it let go; Daniel does not. Diana leaves for her office to move against Preston. Claire cannot tell whether Daniel means it. If she refused to let him erase his name in 2B, he says yes coldly and avoids her eyes. If she let him, he glances at her as he says it.

### Scene 2C.3 — Evidence or Rescue

**Details:** copied evidence; uplink; transfer carts; detention sectors; Claire's commitment

Free in the corridor, with the purge running, Claire has to act. There is no time to argue it out.

A player who looks first learns what each choice will cost. The uplink has one outbound channel, and a monitor light beside it burns steady amber: the facility's eye on its own traffic. Whatever goes out will be seen. Along the other wall the carts stand loaded and strapped, each with a tag on the rail. The tags carry a transfer date a week old and the closing code, sensor fault. If Claire has seen the held transfers, she knows the code: these are the transfers that were held, and Preston's order moves them first. If she also matched the ticket header in the archive, she knows who held them. Daniel says they must send the evidence now, even if that makes a rescue impossible. Claire will not abandon Josephine and thousands of captives.

Claire commits by doing one of these:

* **Transmit.** She heads for the uplink and starts sending the evidence. The outside world gets proof. The facility detects the transmission and seals the detention sectors.
* **Rescue.** She heads for the transfer carts and frees one cart of captives before the guards react. Those prisoners are free, but nothing has been sent; the outside world still knows nothing.

If she does neither before the purge alarm sounds, the alarm drives them from the corridor and nothing is gained or lost.

### Scene 2C.4 — Living With the Choice

**Details:** sealed detention sectors; freed captives; Daniel's guilt; Diana's offer; distrust

Whatever Claire chose stays chosen. If she transmitted, the sectors are sealed and the evidence is out. If she rescued, the freed captives are with them and the evidence is still only in Claire's hands.

Daniel's yes to Diana still hangs between them. He may be buying time for the captives, or protecting himself. Claire cannot know yet.

### Scene 2C.5 — Josephine Changes the Choice

**Details:** coded message; maintenance network; holding block route; emergency broadcast system; Diana’s secured office; combined mission

Josephine's second message arrives through the maintenance network, as she promised in the archive. It comes as a maintenance ticket on the nearest panel: the uplink's status panel if Claire went to the uplink, the cart's latch display if she went to the carts, a wall panel if the alarm drove them out first. It carries the same ticket header and the same closing code, sensor fault, as the held transfers. Claire, if she matched the header in the archive, knows whose it is. It marks a route into her partly unsecured holding block. It explains that the facility's emergency broadcast system can transmit the evidence and open the sealed detention sectors at the same time.

The broadcast system can only be activated by hand from Diana's secured office.

Josephine does not undo Claire's choice. Its cost and its gain carry forward. She widens the options into one far more dangerous combined mission.

# Scene 3 — The Captives

**Freytag Function:** Final rise, climax, falling action, and resolution

**Central Plot:** Claire, Daniel, and Josephine coordinate an uprising, expose the Continuity Initiative, and confront Preston and Diana as Preston turns a false emergency into a real flood.

**Primary Characters:**

* Claire Donovan
* Dr. Josephine Castillo
* Daniel Voss
* Preston Whitlock
* Diana Whitlock

## Scene 3A — Reaching Josephine
---
scene_id: 3A
location_id: detention_level
freytag_phase: crisis
objective: Join the uprising
participant_ids: [claire, josephine, daniel, senior_official, diana]
companions: [daniel]
item_ids: [copied_janus_files, override_codes, stolen_radio, gate_status_panel, emergency_surface_gates, wrist_tags, checkpoint_reader]
item_placements:
  copied_janus_files: {parent: claire}
  override_codes: {parent: senior_official}
  stolen_radio: {parent: detention_level, text: "tuned to the facility's own message, played on repeat"}
  gate_status_panel: {parent: detention_level}
  emergency_surface_gates: {parent: facility_escape}
  wrist_tags: {parent: detention_level, text: "on the wrists of the captives, each stamped with the same transfer date, a week old"}
  checkpoint_reader: {parent: detention_level, text: beside the checkpoint door at the top of the block}
character_placements:
  captives: {parent: detention_level}
  senior_official: {parent: captives}
  josephine: {parent: detention_level, text: beside the captives}
entry_text: "A partly unsecured detention sector opened onto rows of captives. Secret messages crackled through stolen radios, and the prisoners moved with a discipline no captor had taught them - someone inside had been organizing this long before rescue arrived.\n\n"
entry_variants:
- requires: [committed_to_rescue]
  text: "The captives Claire had freed from the transfer carts were already on this level. They stood among the organized rows as if they had always belonged there."
- requires: [detention_sectors_sealed]
  text: "The upload was still running. The other detention sectors had sealed the moment it started, and this was the one sector still open."
transition_ids: [t_3a_3b]
bridge_text:
  t_3a_3b: >-
    Josephine's uprising disabled cameras and seized checkpoints, while Preston sealed the primary exits and sent armed
    teams downward. Claire, Josephine, and Daniel fought upward through the security corridors.
---

**Setting:** Detention sectors and experimental laboratories within the facility

**Characters:**

* Claire Donovan
* Dr. Josephine Castillo
* Daniel Voss
* Imprisoned senior official

**Plot:** Claire and Daniel descend into the detention levels while Josephine organizes the prisoners for an uprising.

### Scene 3A.1 — The Detention Block

**Details:** detention sector; rows of captives; scattered radios; secret messages; tightening security

Claire follows Josephine's maintenance route into one partly unsecured detention sector, not a mass release. She expects rows of helpless captives. Instead, Josephine speaks into a stolen radio, coordinating prisoners through secret messages and sympathetic facility workers.

Josephine is beside the captives.

They are awake. The dose they were given is for the trip, and it wears off in the detention block. Josephine says waking them was the easy part. Getting them to trust the announcements took longer.

Each captive wears a plastic tag on the wrist, and every tag carries the same transfer date, a week old. They were all due out a week ago. They are alive because Josephine held them, one ticket at a time, from the medical terminal in the archive; she could reach nothing else. If Claire has seen the held transfers, she knows the closing code on the tags, and she knows who wrote the tickets she could not place in 2B. If she freed a cart in 2C, the tags on the cart's captives are the same.

The stolen radios are tuned to the facility's own loop, the same ninety seconds that played in the park and at the freight terminal. Josephine's secret messages ride inside it and change one word. The captives know the loop by heart, and the guards have stopped hearing it, so it is the one voice upstairs does not listen to. That is how she taught them to trust a voice they could not see. When the loop stops, Josephine says, everyone will know.

The reunion gets one unhurried moment before the purge countdown takes over again. Claire and Josephine can speak to each other before anyone asks either of them for anything.

Claire's choice in 2C shows here. If she freed a cart of captives, they came down with her, and they join Josephine's people. If she transmitted the evidence, the upload is still running, the other sectors are sealed, and Josephine's route was the only way in.

Josephine explains that the facility contains only a fraction of the missing millions. Freeing them will matter only if the broadcast reveals the locations of the remaining sites. Josephine points toward the medical level, where the experiment records wait.

### Scene 3A.2 — The Experiments

**Details:** medical level; neurological experiments; behavioral experiments; short-term memory; targeted stimulation; false recollections

Josephine leads Claire through a medical level where prisoners have been subjected to neurological and behavioral experiments.

Diana’s company has been testing methods for:

* Erasing short-term memory
* Increasing compliance through targeted stimulation
* Creating convincing false recollections
* Conditioning released captives to support official explanations
* Predicting resistance before it occurs

The people Preston intends to “rescue” during his broadcast have already been conditioned to endorse his version of events. The senior official waits among the government prisoners.

Claire has just seen what the program can do to a memory, and she cannot be sure what was done to Josephine. If she read the calendar in Josephine's kitchen, she can ask for something no record holds. Josephine answers without a pause: Saturday, circled, K, lemon cake. Then she says she is sorry she missed the birthday. The facility never saw that wall. Claire stops watching her for a flaw.

### Scene 3A.3 — The Unexpected Prisoner

**Details:** senior official; government prisoners; fabricated evidence; authorization codes; emergency surface gates; Preston’s broadcast

Among the captives is a senior official publicly blamed for causing the catastrophe. He reveals that Preston imprisoned members of his own government and fabricated evidence against them.

He possesses authorization codes that can release the facility's emergency surface gates once, but the codes will expire when Preston’s new authority is formally activated.

The rescue now has a strict deadline tied to Preston’s broadcast. Josephine turns toward the prisoners at the checkpoints.

### Scene 3A.4 — The Uprising Begins

**Details:** coordinated disturbances; disabled cameras; isolated guards; internal checkpoints; sealed primary exits; armed response teams

Josephine hands Claire the stolen radio. Claire gives the signal. Coordinated disturbances break out across the detention sectors. Prisoners disable cameras, overwhelm isolated guards, and seize control of several internal checkpoints.

The uprising succeeds initially, but Preston seals the primary exits and redirects armed response teams toward the detention levels.

At the first checkpoint the door still answers to a guard's badge. Daniel does not wait for one. He runs a card through the reader, and the door opens on the first pass. Josephine's people watch him instead of the door. It is the same ease he showed at the facility gate, when he said the readers check only three things.

Claire, Josephine, and Daniel must fight upward toward Diana’s office while the prisoners hold the lower levels.

## Scene 3B — The Battle for the Broadcast
---
scene_id: 3B
location_id: broadcast_relay
freytag_phase: climax
objective: Reach the broadcast controls
participant_ids: [claire, josephine, daniel, diana, preston]
companions: [daniel, josephine]
item_ids: [copied_janus_files, diana_desk, inspection_console, emergency_surface_gates]
item_placements:
  copied_janus_files: {parent: claire}
  diana_desk: {parent: executive_office}
  inspection_console: {parent: infrastructure_corridors}
  emergency_surface_gates: {parent: facility_escape}
character_placements:
  claire: {parent: security_corridors}
  diana: {parent: executive_office}
entry_text: "Alarms layered over alarms as the facility fought to predict its attackers. Water-pressure warnings flashed on the inspection console while doors opened and closed in empty service corridors that JANUS watched move by move.\n\n"
entry_variants:
- requires: [daniel_name_erased]
  text: "Daniel had deleted his name from the build record in the archive. Now only his own word could show what he had built, and he knew it."
- requires: [evidence_not_transmitted]
  text: "The evidence had never been sent. It was still with Claire, and the broadcast was the first chance to get it out."
transition_ids: [t_3b_3c]
bridge_text:
  t_3b_3c: >-
    Daniel disconnected the relay from JANUS and held it open while Claire and Josephine began the broadcast. The
    evidence was moving beyond Preston's control as water rose through the outer access level.
---

**Setting:** Security corridors, command center, and Diana Whitlock’s executive office

**Characters:**

* Claire Donovan
* Dr. Josephine Castillo
* Daniel Voss
* Diana Whitlock
* Preston Whitlock

**Plot:** The protagonists attempt to transmit the evidence while Preston and Diana turn against one another.

### Scene 3B.1 — The Facility Fights Back

**Details:** JANUS movement predictions; security corridors; cameras; doors; limited inspection console

JANUS begins predicting the resistance group’s movements by analyzing doors opened, cameras disabled, and power systems disrupted.

Claire realizes the only way to defeat the system is to feed it a convincing lie. Using the inspection console she accessed under the false cover, she creates false water-pressure and ventilation alarms in empty outer service corridors, then cycles unused doors and lights to support the deception. She does not damage the detention levels or the escape path.

These actions overload JANUS with conflicting emergencies and force human operators to take control. Diana’s executive office waits beyond the security corridors.

### Scene 3B.2 — Diana’s Office

**Details:** Diana’s office; security forces; false emergency reports; approved experiments; detention site locations

Claire and Josephine enter Diana’s office while Daniel holds off security forces.

Diana claims that she never supported Preston’s plan to kill the captives. She argues that surrendering to her is the only way to regain control before the false emergency exposes the breach.

Josephine reveals that Diana personally approved the experiments and selected which prisoners would be used.

Diana attempts to bargain by offering the locations of every detention site. Diana’s experiment approvals lie near the marked site list. The executive screen carries a remote channel marked Preston.

### Scene 3B.3 — Preston’s Betrayal

**Details:** Preston appears; locked office; national network; emergency deluge; anti-government terrorists; remote command site

Preston appears remotely and locks down Diana’s office. He reveals that he has already transferred control of the national network away from her.

He has already transferred national control away from Los Angeles. He intends to drown the local witnesses, captives, Diana, and infiltrators, then blame the catastrophe on anti-government terrorists who sabotaged the water system.

He turns Claire's false emergency into a real one, opening the emergency deluge into the outer access level and sealing the public exits. Water begins to force its way toward the command and detention routes.

Diana finally understands that Preston always considered her expendable.

### Scene 3B.4 — Daniel’s Sacrifice

**Details:** broadcast system; communications relay; relay chamber; security lockdown; JANUS confession; manual bypass

The broadcast system cannot operate while Preston controls the external communications relay. Daniel reaches the relay chamber and manually disconnects it from JANUS.

Doing so leaves him isolated in a relay chamber that security can lock down and flood once Preston understands what he has done.

Before completing the override, Daniel transmits a confession describing his role in creating JANUS. His statement authenticates Josephine’s evidence and prevents Preston from dismissing it as fabricated.

Claire's choice in 2B shapes this moment. If she refused to let him erase his name, the build record already proves his role, and his confession confirms it; he tells her she was right not to let him hide. If she let him erase it, his confession is the only proof of his role, and he tells her he is giving back what she let him take.

Daniel remains behind to keep the relay open while Claire and Josephine begin the broadcast. Daniel waits beside the broadcast controls.

## Scene 3C — Exposure and Escape
---
scene_id: 3C
location_id: facility_escape
freytag_phase: resolution
objective: Expose the network and escape
participant_ids: [claire, josephine, diana, daniel]
companions: [josephine]
item_ids: [copied_janus_files, portable_archive, drainage_pump_controls, emergency_surface_gates, emergency_speakers, watertight_barrier]
item_placements:
  copied_janus_files: {parent: claire}
  portable_archive: {parent: diana, text: with Diana in her hands}
  drainage_pump_controls: {parent: maintenance_network}
  emergency_surface_gates: {parent: facility_escape}
  emergency_speakers: {parent: maintenance_network}
  watertight_barrier: {parent: maintenance_network}
character_placements:
  claire: {parent: broadcast_chamber}
  diana: {parent: executive_office}
  daniel: {parent: broadcast_relay}
  captives: {parent: maintenance_network}
entry_text: "The broadcast chamber lights are steady. Daniel's relay is open. Josephine's evidence package is ready to send. Water is entering the outer access level.\n\n"
transition_ids: []
---

**Setting:** Diana’s office, the collapsing facility, and the surface of post-disappearance Los Angeles

**Characters:**

* Claire Donovan
* Dr. Josephine Castillo
* Daniel Voss
* Diana Whitlock
* Preston Whitlock

**Plot:** The conspiracy is exposed, the captives escape, and the protagonists achieve a meaningful but incomplete victory.

### Scene 3C.1 — The National Transmission

**Details:** national broadcast controls; JANUS selection records; detention network locations; behavioral-experiment records; Daniel’s confession

A portable data case holding the archive is with Diana in the executive office.

Josephine has the evidence package ready at the national broadcast controls.

Josephine broadcasts:

* Video of the captives
* JANUS selection records
* Locations of the national detention network
* Preston and Diana’s planning sessions
* Evidence of the behavioral experiments
* Daniel’s confession
* Instructions for local authorities to verify nearby facilities

Preston interrupts the transmission and claims Josephine is part of a terrorist organization.

Josephine counters by displaying live images from multiple facilities where prisoners and sympathetic workers have begun revolting.

The truth can no longer be contained by controlling a single broadcast.

### Scene 3C.2 — The Final Confrontation

**Details:** portable archive; corporate conspirators; prisoner locations; independent networks; captured Diana; remote command site

Diana attempts to escape with a portable archive containing the identities of corporate and political conspirators.

Diana leaves the executive office with the portable data case in her hands.

Claire stops her, but she warns that destroying or surrendering the archive may leave innocent people trapped because it also contains prisoner locations.

Rather than destroy it, Josephine transmits copies to several independent networks.

Diana is captured by the prisoners she authorized for experimentation.

Preston escapes from his remote command site before authorities can locate him, preserving an ongoing threat.

### Scene 3C.3 — The Deluge

**Details:** emergency deluge; sealed public exits; rising water; pump controls; maintenance tunnel; surface-gate codes

Preston's deluge is already running, and water is forcing people out of the outer access level. Claire uses the same inspection access that created the false alarms to restore power to the drainage pumps and hold one watertight barrier long enough for the captives to pass. She cannot keep every route open.

Water rises around the drainage pump controls.

Josephine leads the prisoners through the maintenance tunnel while Claire keeps the pumps and barrier working.

This is the last hard thing the night asks of Claire, and it is finite. If she restores the pump power and holds the barrier until the last captive is through, everyone reaches the surface gates and the lower levels still stand. If she cannot hold both, she gives up the lower levels to the water so the captives can pass. Everyone still gets out, but the lower levels are lost. If she does nothing in time, the surge pushes the captives to the surface without her hand on the barrier, the lower levels are lost, and she has earned nothing. The evacuation is complete when the last captive is through the gates, and the story goes straight to dawn.

The surface gates remain shut above the waiting captives as the senior official's authorization nears expiry.

From Diana's office, Josephine uses the senior official's expiring authorization to release the emergency surface gates once. Daniel remains at the relay so the broadcast stays live. His fate is initially uncertain.

Thousands of captives emerge into Los Angeles as news drones, civilians, and local responders begin arriving.

### Scene 3C.4 — Resolution and New Direction

**Details:** surrendered facilities; released prisoners; Preston’s control; rogue officials; rescue efforts; partially recovered JANUS file

The story ends at dawn, as soon as the evacuation is complete. The ending says plainly what is known. Josephine is alive, the captives are out, and Daniel's fate is uncertain; he was last seen holding the relay. It changes with what Claire did: whether she held the barrier or gave up the lower levels, whether Diana was captured, whether the archive copies went out, and whether Daniel's name was kept or erased from the build record. Preston is still out there, and the ending says so before it teases anything else.

The national detention network begins to fracture:

* Some facilities surrender.
* Others release their prisoners.
* Several remain under Preston’s control.
* Government agencies deny involvement and blame rogue officials.
* Communities begin organizing independent rescue efforts.
* Families learn that many of the missing may still be alive.

Reports from other detention sites reach the broadcast chamber as families of the missing call for news.

Claire’s personal goal is fulfilled when she and Josephine are reunited, but neither can return to their former life.

Josephine begins publishing the complete Continuity Initiative archive. Claire joins teams locating and opening the remaining facilities. Preston's last remote channel still carries a signal.

One recovered document in the archive remains unopened.

If Claire opens it, the final revelation comes from a partially recovered JANUS file. This is an optional epilogue. It never decides whether the rescue counts as finished. The disappearance operation was labeled **Phase One**.

Phase Two was designed not to remove people, but to provoke conflict among those who remained.

The story closes with Preston observing the growing unrest from an unknown location. Although his conspiracy has been exposed, he believes the country is still moving toward the collapse he intended—and that frightened people may yet ask him to restore order.

# Freytag Structure Summary

## Exposition

Claire and Josephine’s relationship, the post-disappearance crisis, Josephine’s investigation, and the unstable condition of Los Angeles are established.

## Inciting Incident

Claire discovers evidence that Josephine was abducted and that her disappearance is connected to the Continuity Initiative.

## Rising Action

Claire meets Daniel, discovers the secret facility, learns the missing are alive, infiltrates the installation, uncovers JANUS, and discovers both Daniel’s guilt and Josephine’s resistance network.

## Crisis

Claire must seemingly choose between transmitting evidence and rescuing the captives. Josephine reveals a dangerous plan capable of accomplishing both.

## Climax

Claire, Josephine, and Daniel seize the emergency broadcast system while the prisoners revolt. Claire defeats the facility’s predictive security system, Daniel holds open the communications relay, and Josephine begins the national exposure of the conspiracy; the transmission’s public contest and consequences continue into Scene 3C.

## Falling Action

The captives escape, Diana is captured, the flooded Los Angeles facility is exposed, and detention centers across the country begin responding to the broadcast.

## Resolution

Claire and Josephine reunite and commit themselves to freeing the remaining captives. Preston escapes, while the discovery of “Phase Two” creates a larger unresolved threat.
