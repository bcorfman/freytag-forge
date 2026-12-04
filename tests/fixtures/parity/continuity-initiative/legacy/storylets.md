# Continuity Initiative Storylets

> Companion storylet pool for [`plot.md`](plot.md).
>
> **Design contract:** Storylets are optional, bounded situations attached to a playable scene. They may reveal already-permitted context, change pressure, move a scene-local NPC/item, or help satisfy a scene trigger. They are **not** hidden mandatory actions and do not replace free-form LLM roleplay. The player is always Claire Donovan.
>
> **ID scheme:** `SL-<scene>-<letter>`. For example, `SL-1A-B` is the second optional storylet associated with **Scene 1A**.

## Runtime interpretation

Each entry below is authoring data, not a player action menu.

- **Allowed scene** identifies the only playable scene in which the storylet may become active.
- **Source beats** link the storylet to the more detailed outline beats in `plot.md`.
- **Available when** is a semantic state condition; exact runtime predicates should be declared in the compiled story package rather than inferred from this prose.
- **Participants / items** are intentionally limited to entities already established or locally implied by the source scene.
- **Dramatic purpose** explains why the situation exists.
- **Possible realizations** are examples for the narration model, not fixed commands or required branches.
- **Effects** are bounded state changes the storylet may propose if realized and validated.
- **Canonical fact operations live in `storylet-routes.yaml`.** Backticked effect/quality names in this prose source are semantic authoring shorthand unless they also appear as declared fact operations in the compiled route document; do not compile them implicitly.
- **Completion / abort** keep the situation finite.
- **Protected boundary** prevents optional content from leaking later revelations.

---

# Scene 1 — The Search Begins

## Storylets for [Scene 1A — Josephine’s Disappearance](plot.md#scene-1a--josephines-disappearance)

### SL-1A-A — The House Does Not Look Abandoned

**Source beats:** [1A.1 — Josephine Is Gone](plot.md#scene-1a1--josephine-is-gone), [1A.2 — Josephine’s Last Investigation](plot.md#scene-1a2--josephines-last-investigation)

**Allowed scene:** `1A`

**Available when**
- Claire is at the house.
- The forced entry, missing work materials, or overturned chair have not yet been meaningfully reconciled.
- The federal patrol has not made the house unsafe.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo, only through her possessions and prior presence
- Josephine’s phone
- Hidden memory card
- Josephine’s missing tablet/work bag as absence evidence

**Dramatic purpose**
- Turn the house from a generic post-disappearance loss into a physical crime scene.
- Let player curiosity accumulate toward the authored conclusion that Josephine was probably taken.

**Possible realizations**
- Claire notices that the disorder is too localized to fit ordinary looting.
- Handling Josephine’s phone makes the missing tablet and work bag stand out.
- Inspecting the back door changes Claire’s working theory.
- A failed or hurried search can leave uncertainty while still increasing suspicion.

**Effects**
- May increase `friend_abduction_suspicion`.
- May establish one or more already-authored evidence facts as noticed.
- May make the memory card easier to discover without making this storylet the only route to it.

**Completion**
- Claire has enough physical evidence to treat forced removal as a serious possibility.

**Abort**
- Claire leaves the house after the scene transition becomes valid.
- The federal patrol forces the immediate threat situation to dominate.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1A-G — What the Kitchen Kept

**Source beats:** [1A.1 — Josephine Is Gone](plot.md#scene-1a1--josephine-is-gone)

**Allowed scene:** `1A`

**Available when**
- Claire is at the house.
- The patrol is not in the house.

**Participants / items**
- Claire Donovan
- Josephine's workstation
- Mug of tea, reading glasses, manuscript pages, wall calendar, and lake photograph

**Dramatic purpose**
- Let the kitchen read as a person's last hour so Josephine's disappearance feels like a loss.

**Possible realizations**
- Claire reads the workstation as Josephine's last hour: a faintly warm mug of tea and her reading glasses folded on red-penned manuscript pages.
- Claire reads the kitchen walls as a life interrupted: the calendar with Saturday circled and the photograph of the two of them at a lake.

**Effects**
- Sets `kitchen_last_hour_read` and preserves the existing abduction suspicion.

**Completion**
- Claire has read the kitchen as Josephine's last hour.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 4`
- latest: `turn 11`

---

### SL-1A-H — The Same Ninety Seconds

**Source beats:** [1A.3 — The Interrupted Message](plot.md#scene-1a3--the-interrupted-message)

**Allowed scene:** `1A`

**Available when**
- `friend_warning_known` is true.
- Claire is at or near her truck.

**Participants / items**
- Claire Donovan
- Truck radio

**Dramatic purpose**
- Let Claire test Josephine's warning with her own skills.

**Possible realizations**
- Claire turns up the truck radio, times two passes, and confirms the same ninety seconds repeat word for word.

**Effects**
- Sets `broadcast_loop_confirmed`.

**Completion**
- Claire has timed the repeating broadcast.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 2`
- target: `turn 6`
- latest: `turn 11`

---

### SL-1A-I — The Neighbor at the Fence

**Source beats:** [1A.4 — The First Threat](plot.md#scene-1a4--the-first-threat)

**Allowed scene:** `1A`

**Available when**
- Claire is outside the house.
- Claire has not yet heard the neighbor.

**Participants / items**
- Claire Donovan
- Frank Tillman

**Dramatic purpose**
- Give the player a human witness who is unsure and frightened, and plant the sense that something went door to door.

**Possible realizations**
- Frank Tillman recounts what he saw when Claire talks to Frank Tillman or asks the neighbor, while admitting he is not sure what he saw.

**Effects**
- Sets `neighbor_account_heard`.

**Completion**
- Claire has heard Frank Tillman's account.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 4`
- target: `turn 5`
- latest: `turn 10`

### SL-1A-J — What Josephine's Phone Kept

**Source beats:** [1A.2 — Josephine’s Last Investigation](plot.md#scene-1a2--josephines-last-investigation)

**Allowed scene:** `1A`

**Available when**
- No additional condition beyond being in scene 1A.

**Participants / items**
- Claire Donovan
- Josephine's phone
- Officer Delgado, if the patrol is in the house

**Dramatic purpose**
- Let Josephine's phone preserve a private warning and Claire's unanswered attempts to reach her, while an officer's watching makes the discovery uneasy.

**Possible realizations**
- Claire enters Josephine's passcode and reads the 4:07am text while the patrol is not in the house.
- Claire enters Josephine's passcode and reads the 4:07am text while Officer Delgado watches from the kitchen.
- Claire scrolls below the text and sees her own unanswered calls to Josephine.

**Effects**
- Sets `friend_text_read` when Claire reads the text.
- Sets `player_calls_read` when Claire sees her unanswered calls.
- Preserves the existing abduction suspicion without revealing what happened to Josephine.

**Completion**
- Claire has seen her own unanswered calls to Josephine on the phone.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 11`

### SL-2C-F — The Camera Lets Go

**Source beats:** [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is false.
- `executive_offer_heard` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Corridor camera

**Dramatic purpose**
- Let Claire notice when the corridor camera stops watching Daniel.

**Possible realizations**
- Claire looks up at or watches the corridor camera.

**Effects**
- Sets `corridor_watch_lifted`.

**Completion**
- The corridor camera has returned to its sweep.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

### SL-2C-G — The Cart Tags

**Source beats:** [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is false.
- `held_transfers_seen` is true.

**Participants / items**
- Claire Donovan
- Cart tags
- Transfer carts

**Dramatic purpose**
- Let Claire connect the held transfer records to the carts in the chamber.

**Possible realizations**
- Claire reads the tags on the transfer carts.

**Effects**
- Sets `held_carts_known`.

**Completion**
- Claire knows the carts carry held transfers.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

### SL-2C-H — The Monitor Light

**Source beats:** [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is false.

**Participants / items**
- Claire Donovan
- Monitor light
- Broadcast uplink

**Dramatic purpose**
- Let Claire read the uplink’s visible warning about its outbound channel.

**Possible realizations**
- Claire checks the monitor light on the uplink.

**Effects**
- Sets `uplink_eye_seen`.

**Completion**
- Claire has seen the uplink’s monitor light.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-1A-E — The CJD Mark

**Source beats:** [1A.1 — Josephine Is Gone](plot.md#scene-1a1--josephine-is-gone)

**Allowed scene:** `1A`

**Available when**
- Claire does not yet have Josephine's memory card.

**Participants / items**
- Claire Donovan
- Josephine's workstation drawer carved CJD
- Hidden memory card

**Dramatic purpose**
- Let the CJD mark reward a careful search of Josephine's workstation before the patrol closes in.

**Possible realizations**
- Claire searches beneath the CJD drawer, finds Josephine's hidden memory card, and keeps it with her.
- While a patrol officer is in the house, Claire finds the card in plain sight of the officer, who challenges her.

**Effects**
- May set `memory_card_recovered` when Claire finds the card.
- May set `card_challenged` and `player_marked_by_patrol` when an officer sees Claire take the card.
- The officer then demands the card (`officer_demanded_card`), and the departure line acknowledges the demand; custody remains the player's choice.

**Completion**
- Claire has Josephine's memory card.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 1`
- target: `turn 3`
- latest: `turn 12`

---

### SL-1A-F — Opening and Closing the Drawer

**Source beats:** [1A.1 — Josephine Is Gone](plot.md#scene-1a1--josephine-is-gone)

**Allowed scene:** `1A`

**Available when**
- Claire does not yet have Josephine's memory card.

**Participants / items**
- Claire Donovan
- Josephine's workstation drawer carved CJD
- Hidden memory card

**Dramatic purpose**
- Let opening the drawer show its contents without revealing the gap.
- Let closing the opened drawer point Claire toward the thin gap without recovering the memory card.

**Possible realizations**
- Claire pulls or opens the drawer and sees a stapler, spare batteries, pens, and binder clips.
- Claire examines the carved initials after the gap has been found and repeats what she sees beneath the drawer.
- Claire closes the opened drawer and finds the thin gap beneath its lower edge.

**Effects**
- Opening the drawer sets `drawer_opened`.
- Closing the opened drawer sets `drawer_gap_pointed_out`.
- Does not recover the memory card.

**Completion**
- Claire has been pointed toward the thin gap beneath the drawer.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal who took Josephine, JANUS, Daniel’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

**Non-coercion note:** Offer as a consequence of free-text investigation. Do not present it as a choice or required command; equivalent drawer searches may validate the same operation.

---

### SL-1A-B — Josephine Hid Something for Claire

**Source beats:** [1A.2 — Josephine’s Last Investigation](plot.md#scene-1a2--josephines-last-investigation), [1A.3 — The Interrupted Message](plot.md#scene-1a3--the-interrupted-message)

**Allowed scene:** `1A`

**Available when**
- Claire remains able to search Josephine’s work area.
- The memory card has not been destroyed or permanently lost.
- Josephine’s investigation is not yet understood.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo through research notes, author drafts, and recordings
- Hidden memory card
- Damaged voice recording

**Dramatic purpose**
- Provide a compact investigative situation in which Josephine’s own preparation gives her best friend Claire direction.
- Reinforce Josephine as an active researcher rather than merely a missing objective.

**Possible realizations**
- Claire discovers and secures the memory card through careful searching before reading its files.
- Claire then reads the damaged recording and card files in either authored order, but the recording is never heard before the card is secured.
- Claire may initially mistrust the material and only later connect it to the forced entry.
- The recording can emotionally sharpen the danger without adding facts beyond Josephine’s authored warning.

**Effects**
- May set `memory_card_recovered` when Claire secures the card.
- May set `continuity_initiative_known`.
- May establish Claire's distrust of the emergency broadcasts as part of the warning's emotional force.
- May deepen the context for Josephine's investigation.
- May set `friend_lead_actionable` once Claire has a concrete lead she can follow away from the house.

**Completion**
- Claire possesses or has securely copied the relevant evidence and understands that Josephine expected danger.

**Abort**
- The evidence becomes inaccessible through a player-caused destructive proposal; if it is a required future dependency with no fallback, normal game-break handling applies.

**Protected boundary**
- “Continuity Initiative” may be known as Josephine’s suspicious emergency program, but its actual national purpose remains protected.

**Pacing window**
- earliest: `turn 2`
- target: `turn 5`
- latest: `turn 6`

---

### SL-1A-D — The Rest of Josephine's Files

**Source beats:** [1A.2 — Josephine’s Last Investigation](plot.md#scene-1a2--josephines-last-investigation)

**Allowed scene:** `1A`

**Available when**
- Claire has recovered Josephine’s damaged warning but not yet read all of her research files.
- Claire is already carrying the recovered memory card.
- Claire remains able to search Josephine’s work area.
- The memory card has not been destroyed or permanently lost.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo through her research notes
- Recovered memory card in Claire's custody

**Dramatic purpose**
- Guarantee that the concrete lead away from the house stays earnable when Claire reads the damaged recording before the remaining research files.
- Keep the already-recovered memory card's remaining files, not the damaged recording alone, as the thing that names where Josephine was working.

**Possible realizations**
- Claire reads enough of the remaining files on the card she is carrying to know where Josephine was pointing.
- Claire reads only fragments of the research on the card she is carrying, but they still name the exchange point Josephine used.

**Effects**
- Sets `continuity_initiative_known`.
- Sets `friend_lead_actionable` once Claire has a concrete lead she can follow away from the house.
- May set `friend_abduction_suspicion`.

**Completion**
- Claire holds or has copied Josephine’s research and knows where to go next.

**Abort**
- The card becomes inaccessible through a player-caused destructive proposal; if it is a required future dependency with no fallback, normal game-break handling applies.

**Protected boundary**
- “Continuity Initiative” may be known as Josephine’s suspicious emergency program, but its actual national purpose remains protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

---

### SL-1A-C — The Welfare Check Feels Like a Search

**Source beats:** [1A.4 — The First Threat](plot.md#scene-1a4--the-first-threat)

**Allowed scene:** `1A`

**Available when**
- Claire is still at or immediately around the house.
- The federal emergency patrol has arrived.
- Josephine's recovered warning has established the immediate danger.
- Claire has not openly surrendered Josephine’s investigation materials.

**Participants / items**
- Claire Donovan
- Federal emergency patrol officers
- Josephine’s office/work materials
- Hidden memory card, if currently carried or concealed
- Reflective gate tape

**Dramatic purpose**
- Add pressure and force Claire to interpret official behavior without requiring a scripted confrontation.
- Establish that the search is dangerous before the park sequence.

**Possible realizations**
- Claire deflects questions while observing what the officers care about.
- An officer’s attention to Josephine’s research becomes more revealing than the stated welfare-check purpose.
- Claire notices the reflective marker only after the patrol leaves.
- Open defiance may raise pressure without automatically forcing combat.

**Effects**
- May establish `house_marked_for_return` through the marked gate.
- May set `house_marked_for_return`.
- May make the official story less credible.
- May create immediate pressure to leave the house.

**Completion**
- The patrol departs or the interaction otherwise resolves without ending the authored story.

**Abort**
- Claire is no longer at the house.
- A larger validated game-break consequence supersedes the storylet.

**Protected boundary**
- Patrol officers do not know or disclose the later JANUS bait revelation.

**Pacing window**
- earliest: `turn 6`
- target: `turn 8`
- latest: `turn 9`

---

### SL-1A-K — The Street Is Not Clear

**Source beats:** [1A.4 — The First Threat](plot.md#scene-1a4--the-first-threat)

**Allowed scene:** `1A`

**Available when**
- Josephine's lead is actionable.

**Participants / items**
- Claire Donovan
- Claire's truck
- Park bench

**Dramatic purpose**
- When Claire tries to drive to the park before the street is clear, answer in the fiction and hold her for a moment instead of ignoring the command.

**Possible realizations**
- Claire tries to leave for the park, but holds back when the street is not clear.

**Effects**
- Sets `departure_held`.
- Does not change pacing, transition, or the scene floor.

**Completion**
- Claire has held back from driving to the park while the street is not clear.

**Abort**
- Claire leaves scene 1A.

**Protected boundary**
- Does not reveal JANUS, Daniel, detention, or dead-drop contents.
- Does not set `memory_card_recovered`, `friend_lead_actionable`, `patrol_return_pressure`, `patrol_departed`, or any transition trigger.

**Pacing window**
- earliest: `turn 4`
- target: `turn 10`
- latest: `turn 12`

## Storylets for [Scene 1B — The Lead in the Park](plot.md#scene-1b--the-lead-in-the-park)

### SL-1B-D — Beneath the Park Bench

**Source beats:** [1B.1 — Josephine’s Dead Drop](plot.md#scene-1b1--josephines-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Claire has not recovered the clues under the park bench.

**Participants / items**
- Claire Donovan
- Park bench
- Transit token
- Handwritten number sequence
- Josephine's photograph

**Dramatic purpose**
- Reward an underside search with the clues Josephine left for Claire.

**Possible realizations**
- Claire searches beneath the bench, retrieves all three clues, and keeps them with her.

**Effects**
- Sets `bench_clues_recovered`.

**Completion**
- Claire has recovered the three clues.

**Abort**
- Claire leaves scene 1B.

**Protected boundary**
- Finding the clues does not identify the route or the photographed man.
- It does not identify Daniel, establish trust, or reveal the fate of the missing.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 12`

---

### SL-1B-A — The Dead Drop Has More Than One Meaning

**Source beats:** [1B.1 — Josephine’s Dead Drop](plot.md#scene-1b1--josephines-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Claire has recovered the three clues beneath the park bench.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo through the dead drop
- Transit token
- Handwritten number sequence
- Photograph of Josephine with Daniel

**Dramatic purpose**
- Let the player decide which clue feels most important while all clues still point toward the authored transport/test history.
- Build a quality-based investigative texture rather than a single “correct” inspection.

**Possible realizations**
- The dates lead Claire to suspect earlier tests.
- The photograph makes the unknown man personally important.
- The transit token and handwritten sequence can be correlated into routing information that points toward a freight/industrial destination, rather than merely suggesting physical infrastructure.
- The number sequence remains unresolved context for later interpretation.

**Effects**
- May reveal evidence of earlier secret tests.
- May set `theorist_face_known`.
- May make the transport route more compelling to investigate.

**Completion**
- Claire has identified the transport route or recognized the man in the photograph.

**Abort**
- The park situation is overtaken by the pursuit/ambush.

**Protected boundary**
- Daniel is not yet established as trustworthy or as a JANUS developer.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1B-E — The Bench Points Beneath

**Source beats:** [1B.1 — Josephine’s Dead Drop](plot.md#scene-1b1--josephines-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Claire has not recovered the clues under the park bench.

**Participants / items**
- Claire Donovan
- Park bench

**Dramatic purpose**
- Give a plain look at the bench a short authored reply.
- Point Claire toward the space beneath the bench without recovering the clues.

**Possible realizations**
- Claire looks the bench over and notices the shadowed space beneath it.

**Effects**
- Sets `bench_underside_pointed_out`.
- Does not recover the clues.

**Completion**
- Claire has been pointed toward the space beneath the park bench.

**Abort**
- Claire leaves scene 1B.

**Protected boundary**
- Does not name or reveal what is beneath the bench, and does not identify Daniel, trust, or the fate of the missing.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

**Non-coercion note:** Offer as a consequence of free-text investigation. Do not present it as a choice or required command; equivalent careful looks at the bench may validate the same operation.

---

### SL-1B-F — Left Behind

**Source beats:** [1B.1 — Josephine’s Dead Drop](plot.md#scene-1b1--josephines-dead-drop)

**Allowed scene:** `1B`

**Available when**
- No conditions.

**Participants / items**
- Claire Donovan
- Picnic blanket
- Bicycle
- Dog leash

**Dramatic purpose**
- Let Claire read the abandoned park as a moment cut short.

**Possible realizations**
- The park is abandoned: a bicycle and a picnic were left behind.

**Effects**
- Sets `park_left_behind_read`.

**Completion**
- Claire has read the abandoned park as a moment cut short.

**Abort**
- Claire leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Daniel's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

---

### SL-1B-G — The Stranger Knows the Words

**Source beats:** [1B.2 — The Man Following Her](plot.md#scene-1b2--the-man-following-her)

**Allowed scene:** `1B`

**Available when**
- Daniel has not yet been identified.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Park loudspeaker

**Dramatic purpose**
- Let Claire notice that the stranger knows the looping emergency statement.

**Possible realizations**
- The stranger mouths the loudspeaker's emergency statement along with it.

**Effects**
- Sets `stranger_knows_script`.

**Completion**
- Claire has seen the stranger mouth the emergency statement ahead of the loudspeaker.

**Abort**
- Claire leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Daniel's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 4`
- latest: `turn 8`

---

### SL-1B-H — The Emergency Water

**Source beats:** [1B.3 — Daniel’s Warning](plot.md#scene-1b3--daniels-warning)

**Allowed scene:** `1B`

**Available when**
- Claire has credible reason to believe at least some missing people are alive.

**Participants / items**
- Claire Donovan
- Picnic thermos

**Dramatic purpose**
- Let Claire connect the picnic's emergency water to Daniel's warning.

**Possible realizations**
- The thermos carries a county emergency-water label.

**Effects**
- Sets `emergency_water_label_read`.

**Completion**
- Claire has read the emergency-water label on the picnic thermos.

**Abort**
- Claire leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Daniel's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 12`

---

### SL-1B-B — Is Daniel Hunter or Rescuer?

**Source beats:** [1B.2 — The Man Following Her](plot.md#scene-1b2--the-man-following-her), [1B.3 — Daniel’s Warning](plot.md#scene-1b3--daniels-warning)

**Allowed scene:** `1B`

**Available when**
- Daniel is following or has just contacted Claire.
- Claire has not yet reached a stable judgment about Daniel.

**Participants / items**
- Claire Donovan, former assessment lead for the U.S. Army with Army intelligence, infrastructure, and operations experience
- Daniel Voss
- Photograph from the dead drop

**Dramatic purpose**
- Create an early trust problem without forcing the player to accept Daniel immediately.
- Give Daniel a reason to earn provisional credibility through behavior and limited disclosure.

**Possible realizations**
- Claire confronts Daniel with the photograph.
- Claire tries to evade him and sees Daniel intervene against the patrol.
- Claire questions how Daniel knows the missing are alive.
- Daniel refuses full disclosure, preserving suspicion.

**Effects**
- May change `trust_theorist` within an early bounded range.
- May set `theorist_identified`.
- May set `missing_may_be_alive`.
- May set `transport_route_identified` when Daniel can credibly connect Josephine’s transit clue to the removal operation.
- May leave Daniel suspicious even as trust increases.

**Completion**
- Claire has enough reason to continue with Daniel, even if he remains distrustful.

**Abort**
- Daniel becomes unavailable through a validated destructive branch.
- The park escape forces immediate movement into the next situation.

**Protected boundary**
- Daniel may admit prior Continuity Initiative work, but not yet the full JANUS-development history.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 7`

---

### SL-1B-C — The Gate Code Gives Daniel Away

**Source beats:** [1B.4 — The Park Ambush](plot.md#scene-1b4--the-park-ambush)

**Allowed scene:** `1B`

**Available when**
- A tactical/emergency team has closed on Claire and Daniel.
- The secured maintenance route is relevant.
- Daniel remains capable of helping.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Tactical/emergency patrol
- Secured service gate

**Dramatic purpose**
- Turn escape pressure into character evidence.
- Let Daniel solve an immediate problem in a way that creates a larger trust problem.

**Possible realizations**
- Daniel opens a secured service gate without looking at its keypad.
- Claire notices how practiced Daniel is with the system.
- Daniel minimizes the significance of his access.
- The escape succeeds but the player can press him afterward.

**Effects**
- May increase immediate danger.
- May leave Daniel more suspicious.
- May set `theorist_retains_system_access`.
- May establish `transport_route_identified` when Daniel’s retained access and the escape route make the physical removal route followable.

**Completion**
- Claire and Daniel escape the immediate park pursuit.

**Abort**
- The maintenance route is no longer relevant or the scene has advanced.

**Protected boundary**
- The access proves deeper involvement, not the exact nature of Daniel’s guilt.

**Pacing window**
- earliest: `turn 0`
- target: `turn 10`
- latest: `turn 11`

---

## Storylets for [Scene 1C — Discovery of the Facility](plot.md#scene-1c--discovery-of-the-facility)

### SL-1C-A — The “Abandoned” Terminal Is Working Too Hard

**Source beats:** [1C.1 — Following the Transport Route](plot.md#scene-1c1--following-the-transport-route)

**Allowed scene:** `1C`

**Available when**
- Claire and Daniel are at the freight terminal/industrial site.
- The underground complex has not yet been fully confirmed.
- The transfer window remains open.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Transit token
- Freight-terminal infrastructure

**Dramatic purpose**
- Give Claire’s Army infrastructure and operations background real investigative weight.
- Make discovery of the facility emerge from physical contradictions in the site.

**Possible realizations**
- Claire compares declared abandonment with electrical load, ventilation, and recent infrastructure work.
- Daniel supplies operational context while Claire supplies infrastructure and operations analysis.

**Effects**
- May set `facility_proof`.
- May reveal evidence of continuing facility activity.

**Completion**
- Claire and Daniel have proof that the terminal is active.

**Abort**
- The facility becomes openly alerted and the subtle-entry situation ends.

**Protected boundary**
- Does not reveal the full national network before the logistics evidence is reached.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1C-B — One Face in the Processing Line

**Source beats:** [1C.2 — Proof of the Captives](plot.md#scene-1c2--proof-of-the-captives)

**Allowed scene:** `1C`

**Available when**
- The active underground facility has been credibly confirmed.
- Claire can observe the captive-processing area.
- Josephine’s status remains unconfirmed.
- The transfer window remains open.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Sedated prisoners
- Dr. Josephine Castillo only as a possible, obscured sighting
- Josephine’s missing-person evidence/identification records, if available

**Dramatic purpose**
- Convert abstract conspiracy evidence into immediate human stakes.
- Intensify Claire’s rescue impulse while preserving uncertainty about Josephine.

**Possible realizations**
- Claire studies the prisoners through the observation shaft.
- She watches a woman who might be Josephine but cannot obtain certainty.
- Daniel offers copying the prisoner numbers for stronger proof.
- Daniel offers help with the transfer route at the cost of the full number set.

**Effects**
- May set `captives_confirmed_alive`.
- May make rescue more urgent.
- May set `friend_possible_sighting` without confirming Josephine's location.

**Completion**
- Claire accepts that living captives are being held here.

**Abort**
- Observation becomes impossible because of security movement or scene progression.

**Protected boundary**
- Josephine’s exact position and resistance network remain protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1C-C — The Transfer Window

**Source beats:** [1C.2 — Proof of the Captives](plot.md#scene-1c2--proof-of-the-captives)

**Allowed scene:** `1C`

**Available when**
- The active facility and living captives have been credibly confirmed.
- Claire knows captives are present.
- The transfer window remains open.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Prisoner number record
- Service entrance

**Dramatic purpose**
- Force a meaningful choice while the transfer window remains open.

**Possible realizations**
- Claire copies the visible prisoner numbers and matches them to missing-person records.
- Claire asks Daniel about the transfer route or has him open the service entrance with the transit token.

**Effects**
- The copy outcome establishes `processing_numbers_copied` and `facility_infiltration_needed`.
- The route outcome establishes `service_level_access_known`, `evidence_gap_processing_numbers`, `facility_infiltration_needed`, and `trust_theorist`.

**Completion**
- Claire has chosen proof or a route into the facility.

**Abort**
- The transfer window closes.

**Protected boundary**
- The national network and the architects’ strategy remain for a later scene.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 4`

---

### SL-1C-D — The Sweep Closes In

**Source beats:** [1C.2 — Proof of the Captives](plot.md#scene-1c2--proof-of-the-captives)

**Allowed scene:** `1C`

**Available when**
- The transfer window has been missed.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Service entrance

**Dramatic purpose**
- Turn the missed window into a costly final chance to enter.

**Possible realizations**
- Daniel invites Claire to follow him through the service entrance. The offer alone grants nothing.
- Daniel leads Claire through the service entrance while the sweep closes in.

**Effects**
- Reuses the secure-route outcome.
- Establishes `terminal_sweep_closing` as the recovery cost.

**Completion**
- Claire reaches the next scene.

**Abort**
- Claire leaves the scene.

**Protected boundary**
- The national network and the architects’ strategy remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 10`

---

### SL-1C-E — Water at the Dock

**Source beats:** [1C.1 — Following the Transport Route](plot.md#scene-1c1--following-the-transport-route)

**Allowed scene:** `1C`

**Available when**
- The transfer window remains open.
- Claire has read the emergency-water label.

**Participants / items**
- Claire Donovan
- Water pallets

**Dramatic purpose**
- Tie the park's emergency water to the active terminal.

**Possible realizations**
- Claire inspects the water pallets, their bottles, or their label.

**Effects**
- Sets `dock_water_matched`.

**Completion**
- Claire has matched the dock's water pallets to the thermos lot number.

**Abort**
- Claire leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Daniel's history, or the later phase.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-1C-F — He Watches the Door

**Source beats:** [1C.2 — Proof of the Captives](plot.md#scene-1c2--proof-of-the-captives)

**Allowed scene:** `1C`

**Available when**
- The facility has been credibly confirmed.
- The transfer window remains open.

**Participants / items**
- Claire Donovan
- Daniel Voss

**Dramatic purpose**
- Show Daniel keeping watch while Claire studies the processing line.

**Possible realizations**
- Claire watches Daniel while the shaft view is open.

**Effects**
- Sets `theorist_watches_door`.

**Completion**
- Claire has noticed Daniel watching the door.

**Abort**
- Claire leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Daniel's history, or the later phase.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-1C-G — The Same Statement

**Source beats:** [1C.1 — Following the Transport Route](plot.md#scene-1c1--following-the-transport-route)

**Allowed scene:** `1C`

**Available when**
- The transfer window remains open.

**Participants / items**
- Claire Donovan
- Overhead speaker
- Air vents

**Dramatic purpose**
- Connect the terminal's broadcast to the park's emergency statement.

**Possible realizations**
- Claire listens to the air vents, the speaker, or the sound from below.

**Effects**
- Sets `line_broadcast_heard`.

**Completion**
- Claire has heard the park's emergency statement over the processing line.

**Abort**
- Claire leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Daniel's history, or the later phase.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

# Scene 2 — The Infiltration

## Storylets for [Scene 2A — False Identities](plot.md#scene-2a--false-identities)

### SL-2A-B — The Manifold Shows the Fault

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility), [2A.4 — The First Complication](plot.md#scene-2a4--the-first-complication)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is false.

**Participants / items**
- Claire Donovan
- Daniel Voss
- The shift supervisor
- Cooling manifold and pressure gauge

**Protected boundary**
- The full diagnosis and restricted access remain unresolved until the supervisor hears Claire's explanation.

**Dramatic purpose**
- Let Claire inspect the manifold and find the fault before the supervisor asks for her diagnosis.

**Possible realizations**
- Claire feels the cooling lines, reads the gauge, or traces the vent.
- The supervisor asks what is failing and what happens if nobody fixes it.

**Effects**
- May set `manifold_fault_found`.

**Completion**
- Claire has found the cooling-water pressure fault.

**Abort**
- The scene is no longer `2A`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 1`
- latest: `turn 2`

### SL-2A-C — The Supervisor Needs a Reason

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility), [2A.4 — The First Complication](plot.md#scene-2a4--the-first-complication)

**Allowed scene:** `2A`

**Available when**
- Claire and Daniel are at the facility gate.
- The shift supervisor is questioning their unscheduled inspection.
- `manifold_fault_found` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- The shift supervisor
- Inspection console
- False credentials

**Dramatic purpose**
- Make Claire’s infrastructure experience the reason the cover works.
- Let entry succeed while Diana quietly watches Daniel.

**Possible realizations**
- The supervisor takes them to the cooling manifold and says, “Show me.”
- Claire feels the pipe, reads the gauge, and traces the vent.
- She explains the real pressure fault in her own words.
- A camera turns toward Daniel and stays on him.
- The inspection console reports faults and cycles noncritical systems.
- The console cannot open detention cells or change the main flood controls.

**Effects**
- May set `restricted_corridor_access`.
- May set `executive_observing_infiltrators`.
- May set `inspection_console_used`.
- A doubtful explanation may set `cover_suspected`.

**Completion**
- Claire and Daniel have reached the infrastructure corridors.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- Claire and Daniel do not learn that Diana is watching them.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 5`

---

### SL-2A-E — The Badge Readers

**Source beats:** [2A.2 — The Infiltration Plan](plot.md#scene-2a2--the-infiltration-plan)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is false.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Inspector badges

**Dramatic purpose**
- Let Claire notice how easily Daniel understands the forged badges.

**Possible realizations**
- Claire asks Daniel about the badges or checks them.

**Effects**
- Sets `badge_craft_noted`.

**Completion**
- Claire has noticed Daniel's precise knowledge of the badge readers.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Daniel's past, and Diana's interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-2A-F — The Alarm Log

**Source beats:** [2A.2 — The Infiltration Plan](plot.md#scene-2a2--the-infiltration-plan)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is false.

**Participants / items**
- Claire Donovan
- The shift supervisor
- Alarm log

**Dramatic purpose**
- Let Claire read the history behind the supervisor's anger.

**Possible realizations**
- Claire reads or checks the alarm log on the supervisor's tablet.

**Effects**
- Sets `alarm_log_read`.

**Completion**
- Claire has read the cooling alarm history.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Daniel's past, and Diana's interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-2A-G — The Return Line

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is false.
- `manifold_fault_found` is true.

**Participants / items**
- Claire Donovan
- Return line

**Dramatic purpose**
- Let Claire trace the building consequence of the manifold fault.

**Possible realizations**
- Claire traces or follows the return line from the manifold.

**Effects**
- Sets `return_line_traced`.

**Completion**
- Claire has traced the return line to the pumps and the heavy door.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Daniel's past, and Diana's interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-2A-H — The Camera

**Source beats:** [2A.4 — The First Complication](plot.md#scene-2a4--the-first-complication)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is false.
- `manifold_fault_found` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Security camera

**Dramatic purpose**
- Let Claire observe the camera's attention without explaining it.

**Possible realizations**
- Claire looks at or watches the security camera.

**Effects**
- Sets `camera_on_theorist_seen`.

**Completion**
- Claire has seen the camera turn toward Daniel.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The reason for the camera's attention remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 4`

### SL-2A-D — The Supervisor Takes Them In

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility), [2A.4 — The First Complication](plot.md#scene-2a4--the-first-complication)

**Allowed scene:** `2A`

**Available when**
- `inspection_window_missed` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- The shift supervisor
- Inspection console

**Dramatic purpose**
- Turn a missed inspection window into entry under watch.

**Possible realizations**
- The supervisor’s patience ends.
- He escorts Claire and Daniel to the manifold and watches the test.
- Claire proves the fault well enough to reach the infrastructure corridors.
- The supervisor logs the inspection for follow-up.

**Effects**
- Sets `restricted_corridor_access`.
- Sets `executive_observing_infiltrators`.
- Sets `inspection_console_used`.
- Sets `cover_suspected`.
- Sets `supervisor_escorting`.

**Completion**
- Claire and Daniel have reached the infrastructure corridors under watch.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- Claire and Daniel do not learn that Diana is watching them.

**Pacing window**
- earliest: `turn 5`
- target: `turn 6`
- latest: `turn 10`

---

## Storylets for [Scene 2B — Evidence and Betrayal](plot.md#scene-2b--evidence-and-betrayal)

### SL-2B-A — Her Own File

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Claire Was Bait](plot.md#scene-2b2--claire-was-bait)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Archive terminals
- Claire's personnel file

**Protected boundary**
- The full JANUS history and the final name choice remain unresolved until the observation is complete.

**Dramatic purpose**
- Let Claire pull her own file and learn why she was selected before Daniel offers the name choice.

**Possible realizations**
- Claire pulls her own file at the archive terminals.
- The file says she was retained to lead investigators to Voss and names Daniel as an author.
- Daniel whispers the choice about keeping or erasing his name.

**Effects**
- May set `player_file_read`.

**Completion**
- Claire has pulled and read her own file.

**Abort**
- The scene is no longer `2B`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 1`
- latest: `turn 3`

### SL-2B-B — Daniel’s Name Is in the Build Records

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Claire Was Bait](plot.md#scene-2b2--claire-was-bait), [2B.3 — Daniel’s Role](plot.md#scene-2b3--daniels-role)

**Allowed scene:** `2B`

**Available when**
- Claire and Daniel are in the records archive.
- The audit sweep is moving through the stacks.
- `player_file_read` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- The shift supervisor
- Archive terminals
- Copied JANUS files

**Dramatic purpose**
- Make one file pull reveal Claire’s bait status, JANUS, and Daniel’s role.
- Turn the audit into a whispered confrontation.

**Possible realizations**
- Claire pulls her own file first.
- The record reads, “RETAINED — predicted to lead investigators to VOSS.”
- The build record below it names Daniel as JANUS’s author.
- Claire confronts Daniel between the shelves while the audit passes.
- Daniel admits that he wrote the software and claims he broke with Preston.
- Daniel asks Claire to remove his name before they copy the files.
- Claire keeps his name or lets him erase it.

**Effects**
- May set `janus_known`.
- May set `janus_evidence`.
- May set `player_was_bait`.
- May set `friend_selected_for_resistance_influence`.
- May set `theorist_janus_role_known`.
- May set `theorist_claimed_reform_motive`.
- May set `archive_crisis_understood`.

**Completion**
- Claire has confronted Daniel and resolved whether his name stays in the build record.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- Josephine’s uprising and the broadcast solution remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 7`

---

### SL-2B-C — Josephine Answers Once

**Source beats:** [2B.4 — Josephine’s Hidden Resistance](plot.md#scene-2b4--josephines-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- Claire and Daniel have completed the archive discovery.
- The medical terminal is available.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Dr. Josephine Castillo through the medical terminal
- Medical terminal

**Dramatic purpose**
- Let Josephine answer after the betrayal.
- Show that she is alive and active without revealing the uprising plan.

**Possible realizations**
- The medical terminal prints a maintenance line in Josephine’s private phrasing.
- The line ends with “Josie.”
- Claire types one reply.
- Josephine answers once.
- She says she is alive, active, and will send a route.

**Effects**
- Sets `friend_resistance_known`.
- Sets `friend_reply_received`.
- Sets `archive_crisis_understood`.

**Completion**
- Claire receives Josephine’s single reply.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The uprising and broadcast solution remain undisclosed.

**Pacing window**
- earliest: `turn 4`
- target: `turn 6`
- latest: `turn 7`

---

### SL-2B-D — The Audit Reaches the Stacks

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Claire Was Bait](plot.md#scene-2b2--claire-was-bait), [2B.3 — Daniel’s Role](plot.md#scene-2b3--daniels-role), [2B.4 — Josephine’s Hidden Resistance](plot.md#scene-2b4--josephines-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- The shift supervisor
- Archive terminals
- Medical terminal
- Copied JANUS files

**Dramatic purpose**
- Complete the archive crisis when the audit closes the normal choice.

**Possible realizations**
- The audit reaches the stacks.
- The shift supervisor sees Claire and Daniel but does not raise the alarm.
- Claire keeps Daniel’s name in the build record.
- They leave with the copied JANUS files.
- Josephine’s maintenance line prints as they leave.
- Claire receives Josephine’s one reply.

**Effects**
- Sets `theorist_name_kept`.
- Sets `janus_known`.
- Sets `janus_evidence`.
- Sets `player_was_bait`.
- Sets `friend_selected_for_resistance_influence`.
- Sets `theorist_janus_role_known`.
- Sets `theorist_claimed_reform_motive`.
- Sets `friend_resistance_known`.
- Sets `friend_reply_received`.
- Sets `archive_crisis_understood`.

**Completion**
- Claire and Daniel leave the archive with the files and the audit has passed.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The uprising and broadcast solution remain undisclosed.

**Pacing window**
- earliest: `turn 5`
- target: `turn 6`
- latest: `turn 10`

---

### SL-2B-E — The Badge Checks

**Source beats:** [2B.3 — Daniel’s Role](plot.md#scene-2b3--daniels-role)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.
- `player_file_read` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Build record
- Archive terminals

**Dramatic purpose**
- Let Claire confirm the three checks Daniel knew at the gate.

**Possible realizations**
- Claire reads the access section of the build record or checks what the badge readers check.

**Effects**
- Sets `badge_checks_read`.

**Completion**
- Claire has read the access section of the build record.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Daniel’s past, and Diana’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-2B-F — The Held Transfers

**Source beats:** [2B.2 — Claire Was Bait](plot.md#scene-2b2--claire-was-bait)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.

**Participants / items**
- Claire Donovan
- Transfer queue
- Archive terminals

**Dramatic purpose**
- Let Claire see the held transfers and the repeated maintenance excuse.

**Possible realizations**
- Claire opens or reads the transfer queue on the archive terminals.

**Effects**
- Sets `held_transfers_seen`.

**Completion**
- Claire has read the transfer queue.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Daniel’s past, and Diana’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-2B-G — The Ticket Header

**Source beats:** [2B.4 — Josephine’s Hidden Resistance](plot.md#scene-2b4--josephines-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- `archive_crisis_understood` is true.
- `held_transfers_seen` is true.

**Participants / items**
- Claire Donovan
- Medical terminal
- Transfer queue

**Dramatic purpose**
- Let Claire match the maintenance line to the held transfers.

**Possible realizations**
- Claire reads or compares the maintenance line on the medical terminal with the held transfers.

**Effects**
- Sets `ticket_header_matched`.

**Completion**
- Claire has matched the maintenance line to the held transfers.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Daniel’s past, and Diana’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 4`
- target: `turn 6`
- latest: `turn 7`

---

## Storylets for [Scene 2C — The Trap Closes](plot.md#scene-2c--the-trap-closes)

### SL-2C-C — Diana Hears Her Answer

**Source beats:** [2C.1 — Diana’s Offer](plot.md#scene-2c1--dianas-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is false.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Diana Whitlock
- Diana’s tablet
- Broadcast uplink
- Transfer carts

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Dramatic purpose**
- Let Claire answer Diana’s offer before the purge order and Daniel’s yes become known.

**Possible realizations**
- Claire answers Diana by speaking, bluffing, threatening, refusing, or staying silent.
- Diana’s tablet reveals the purge order and that her people are on the list.
- Daniel says yes.
- The guards stand down and Daniel identifies the broadcast uplink and transfer carts.

**Effects**
- Sets `executive_offer_heard`.

**Completion**
- Claire has answered Diana and learned the purge order and Daniel’s answer.

**Abort**
- The scene is no longer `2C`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 1`
- latest: `turn 2`

### SL-2C-D — Josephine Changes the Choice

**Source beats:** [2C.1 — Diana’s Offer](plot.md#scene-2c1--dianas-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue), [2C.4 — Living With the Choice](plot.md#scene-2c4--living-with-the-choice), [2C.5 — Josephine Changes the Choice](plot.md#scene-2c5--josephine-changes-the-choice)

**Allowed scene:** `2C`

**Available when**
- Claire and Daniel are in the command corridor.
- Diana has come to meet them.
- `executive_offer_heard` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Diana Whitlock
- Dr. Josephine Castillo through the maintenance network
- Copied JANUS files
- Diana’s tablet
- Diana’s secured office

**Dramatic purpose**
- Make Diana’s offer, the purge, and the physical commitment one live confrontation.
- Let Josephine widen the choice without erasing its cost.

**Possible realizations**
- Diana offers Daniel Josephine’s release if he helps remove Preston.
- Her tablet shows the purge order during the negotiation.
- The order includes Diana’s people.
- Daniel says yes and the guards stand down.
- Claire commits by heading for the uplink or the transfer carts.
- Josephine sends a route through the maintenance network.
- The route reaches Josephine’s holding block and Diana’s secured office.
- The office can broadcast the evidence and open the sealed detention sectors.

**Effects**
- May set `executive_offer_active`.
- May set `antagonist_split_known`.
- May set `purge_clock_started`.
- May set `evidence_ready_to_transmit`.
- May set `executive_office_required_for_broadcast`.
- May set `combined_broadcast_rescue_plan_known`.

**Completion**
- Josephine’s route makes the combined broadcast and rescue plan known.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 13`
- latest: `turn 14`

---

### SL-2C-E — Josephine’s Route Arrives

**Source beats:** [2C.1 — Diana’s Offer](plot.md#scene-2c1--dianas-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.5 — Josephine Changes the Choice](plot.md#scene-2c5--josephine-changes-the-choice)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is true.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Diana Whitlock
- Dr. Josephine Castillo through the maintenance network
- Copied JANUS files
- Diana’s tablet

**Dramatic purpose**
- Let the purge force the group onto Josephine’s route without deciding Claire’s commitment.

**Possible realizations**
- The purge alarm forces Claire and Daniel out of the command corridor before Claire has chosen between sending and rescuing.
- Diana’s offer and the purge order remain unresolved behind them.
- Josephine’s route arrives through the maintenance network.
- It leads toward her holding block and Diana’s secured office.
- The group learns that the office can broadcast the evidence and open the detention sectors.

**Effects**
- Sets `executive_offer_active`.
- Sets `antagonist_split_known`.
- Sets `purge_clock_started`.
- Sets `evidence_ready_to_transmit`.
- Sets `executive_office_required_for_broadcast`.
- Sets `combined_broadcast_rescue_plan_known`.
- Sets `purge_alarm_active`.
- Does not set `committed_to_transmit`.
- Does not set `committed_to_rescue`.

**Completion**
- Josephine’s route is known and neither commitment has been asserted.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Daniel’s sacrifice, and Preston’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 5`
- target: `turn 6`
- latest: `turn 10`

---

# Scene 3 — The Captives

## Storylets for [Scene 3A — Reaching Josephine](plot.md#scene-3a--reaching-josephine)

### SL-3A-A — Josephine Has Turned Sabotage Into an Uprising

**Source beats:** [3A.1 — The Detention Block](plot.md#scene-3a1--the-detention-block)

**Allowed scene:** `3A`

**Available when**
- Claire reaches Josephine’s detention sector.
- Josephine is active and the purge countdown is running.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss
- Prisoners
- Sympathetic facility workers
- Stolen radios

**Dramatic purpose**
- Pay off Josephine’s agency with an in-person reversal of Claire’s rescue expectations.
- Pay off the earlier evidence of a small hidden resistance by showing what it has become in person.
- Reframe the immediate goal from “get Josephine out” to “help the organized captives expose the whole network.”

**Possible realizations**
- Claire and Josephine share one unhurried moment before Josephine turns back to directing others.
- Claire tries to prioritize Josephine; she redirects her to the national stakes.
- Prisoners treat Josephine as an organizer rather than a victim.
- Before this storylet, Josephine is reachable only through the coded route and must not be a direct dialogue speaker.
- The reunion can establish that Josephine is ready to launch coordinated disturbances, but the canonical launch waits until the experiment stakes and expiring-code deadline have been established (or equivalent validated free-text realizations occur).
- Daniel’s arrival may be met with distrust because of his history.

**Effects**
- May set `friend_reached`.
- May set `uprising_prepared`.
- May establish that the uprising is prepared; the canonical launch is gated later in the scene.
- May establish that national facility locations are required for the broadcast.
- May change relationship/trust facts consistent with the reunion.

**Completion**
- Claire accepts Josephine as an operational partner and understands the larger rescue requirement.

**Abort**
- Scene pressure escalates directly into the uprising before the interaction fully resolves.

**Protected boundary**
- The final outcome of the broadcast and Daniel’s fate remain unknown.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-3A-B — The “Rescued” Captives Were Being Prepared

**Source beats:** [3A.2 — The Experiments](plot.md#scene-3a2--the-experiments)

**Allowed scene:** `3A`

**Available when**
- Claire has reached Josephine and can move with her resistance network.
- Claire and Josephine can pass through or access evidence from the medical level.
- The experiment program is not yet fully understood.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Medical/behavioral experiment records or equipment already present in the authored setting

**Dramatic purpose**
- Raise the moral and political stakes of Preston’s planned broadcast.
- Show that simply releasing selected prisoners could strengthen the conspiracy.

**Possible realizations**
- Josephine explains what she has observed while Claire sees corroborating evidence.
- A conditioned “rescue” plan becomes visible through records or treatment setup.
- Claire recognizes that public testimony itself has been engineered.

**Effects**
- May set `behavioral_experiments_known`.
- May set `conditioned_release_plan_known`.
- May make the broadcast evidence more compelling.
- May increase danger or moral urgency.

**Completion**
- Claire understands why exposing the experiments must be part of the broadcast evidence.

**Abort**
- Immediate security pressure makes the medical level inaccessible.

**Protected boundary**
- Do not invent successful mind control beyond the specific authored methods and goals.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 7`

---

### SL-3A-E — The Conditioning Records Confirm the Broadcast Plan

**Source beats:** [3A.2 — The Experiments](plot.md#scene-3a2--the-experiments)

**Allowed scene:** `3A`

**Available when**
- Claire has reached Josephine.
- Claire knows the facility ran behavioral experiments.
- Claire does not yet know the conditioning plan for released captives.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Detention medical records in the medical level

**Dramatic purpose**
- Keep the records as an optional second look after the medical level is entered.
- Show that the planned survivors were prepared to support Preston’s story.

**Possible realizations**
- Claire reads the detention medical records with Josephine.
- The records confirm the conditioning plan without replaying the medical-level discovery.

**Effects**
- Sets `conditioned_release_plan_known`.
- Does not move the group or repeat the medical-level discovery.

**Completion**
- Claire understands that the planned survivors were conditioned to support Preston’s story.

**Abort**
- The conditioning plan is already known.

**Protected boundary**
- Do not invent successful mind control beyond the specific authored methods and goals.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 7`

---

### SL-3A-D — The Framed Official’s Window

**Source beats:** [3A.3 — The Unexpected Prisoner](plot.md#scene-3a3--the-unexpected-prisoner)

**Allowed scene:** `3A`

**Available when**
- Claire has reached Josephine.
- The experiment stakes are understood.
- The imprisoned senior official can be reached.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- The imprisoned senior official
- One-use emergency surface-gate authorization

**Dramatic purpose**
- Turn the political evidence into a human encounter with someone Preston framed and buried.
- Give the group a narrow escape resource early enough to react to its cost and deadline.

**Possible realizations**
- The official explains why Preston framed and detained him.
- He gives Claire authorization that can release the emergency surface gates once.
- A limited system response makes the expiry tied to Preston’s authority activation visible.

**Effects**
- May set `military_override_codes_available`.
- May set `antagonist_framed_officials_known`.
- May set `override_codes_deadline_known`.

**Completion**
- The group has a one-use escape authorization and understands that it is a shrinking window, not a general solution.

**Abort**
- The authority activation voids the code before it can be secured, requiring a declared alternate escape path.

**Protected boundary**
- The authorization cannot open the sealed detention sectors or replace the later broadcast controls.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

---

### SL-3A-C — The Uprising Begins

**Source beats:** [3A.4 — The Uprising Begins](plot.md#scene-3a4--the-uprising-begins)

**Allowed scene:** `3A`

**Available when**
- Claire has reached Josephine.
- Josephine’s uprising preparation is in place.
- The one-use emergency surface-gate authorization is secured.
- Preston’s planned authority activation remains pending.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss
- Organized prisoners across the detention sectors

**Dramatic purpose**
- Convert the expiring authorization deadline into forward motion toward the command levels.
- Commit the resistance to the coordinated assault that carries the story into Scene 3B.

**Possible realizations**
- Josephine hands Claire the stolen radio, Claire gives the signal, and the freed checkpoints become a route upward.
- The expiring authorization window itself forces the resistance to launch while the codes retain value.

**Effects**
- Sets `detention_uprising_started`.
- May advance `override_codes_deadline_known` when the deadline forces the launch.
- Helps the Scene 3A → 3B transition under declared package rules.

**Completion**
- The uprising is underway and the group is committed to fighting toward the command and broadcast levels.

**Abort**
- Immediate security lockdown pins the resistance before the disturbances can begin.

**Protected boundary**
- The uprising does not by itself defeat JANUS, seize the broadcast, or resolve the national conspiracy.

**Pacing window**
- earliest: `turn 0`
- target: `turn 10`
- latest: `turn 11`

---

### SL-3A-F — The Wrist Tags

**Source beats:** [3A.1 — The Detention Block](plot.md#scene-3a1--the-detention-block)

**Allowed scene:** `3A`

**Available when**
- Josephine has been reached.

**Participants / items**
- Claire Donovan
- Wrist tags
- Detention captives

**Dramatic purpose**
- Let Claire read the wrist tags and learn what happened to the captives.

**Possible realizations**
- Claire reads the wrist tags.

**Effects**
- Sets `wrist_tags_read`.

**Completion**
- Claire knows the wrist tags' transfer date.

**Abort**
- The scene is no longer `3A`.

**Protected boundary**
- JANUS's later phase remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

### SL-3A-G — The Loop in the Radios

**Source beats:** [3A.1 — The Detention Block](plot.md#scene-3a1--the-detention-block)

**Allowed scene:** `3A`

**Available when**
- Josephine has been reached.

**Participants / items**
- Claire Donovan
- Stolen radio
- Dr. Josephine Castillo

**Dramatic purpose**
- Let Claire listen to the stolen radio and learn what the captives hear.

**Possible realizations**
- Claire listens to the stolen radio.

**Effects**
- Sets `radio_loop_known`.

**Completion**
- Claire knows what the captives hear on repeat.

**Abort**
- The scene is no longer `3A`.

**Protected boundary**
- JANUS's later phase remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

### SL-3A-H — Josephine's Proof

**Source beats:** [3A.2 — The Experiments](plot.md#scene-3a2--the-experiments)

**Allowed scene:** `3A`

**Available when**
- Josephine has been reached, the experiment program is known, and the kitchen calendar has been read.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo

**Dramatic purpose**
- Let Claire ask Josephine about the lemon cake or the calendar.

**Possible realizations**
- Claire asks Josephine about the lemon cake or the calendar.

**Effects**
- Sets `friend_private_proof`.

**Completion**
- Claire has Josephine's private answer.

**Abort**
- The scene is no longer `3A`.

**Protected boundary**
- JANUS's later phase remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

### SL-3A-I — The Reader Opens

**Source beats:** [3A.4 — The Uprising Begins](plot.md#scene-3a4--the-uprising-begins)

**Allowed scene:** `3A`

**Available when**
- Josephine has been reached.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Checkpoint reader

**Dramatic purpose**
- Let Claire watch the checkpoint reader and Daniel's first pass.

**Possible realizations**
- Claire watches the checkpoint reader.

**Effects**
- Sets `checkpoint_opened`.

**Completion**
- Claire knows the checkpoint reader opened on the first pass.

**Abort**
- The scene is no longer `3A`.

**Protected boundary**
- JANUS's later phase remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

## Storylets for [Scene 3B — The Battle for the Broadcast](plot.md#scene-3b--the-battle-for-the-broadcast)

### SL-3B-A — Give JANUS Too Many Emergencies

**Source beats:** [3B.1 — The Facility Fights Back](plot.md#scene-3b1--the-facility-fights-back)

**Allowed scene:** `3B`

**Available when**
- JANUS is predicting resistance movement.
- Claire can affect facility infrastructure.
- The group is trying to reach Diana’s office/broadcast controls.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss
- JANUS as system
- Facility doors, cameras, diagnostic readings, and empty service corridors

**Dramatic purpose**
- Make Claire’s Army operations mindset the counter to predictive security.
- Encourage creative free-form disruption rather than one prescribed puzzle solution.

**Possible realizations**
- Claire creates false water-pressure and ventilation alarms from the inspection console.
- Harmless door and light cycles make the group’s true route less legible.
- The group intentionally chooses tactically irrational movement.
- A failed disruption can still raise pressure while teaching what JANUS is using.

**Effects**
- May force `human_security_control` when enough conflicting emergencies overload JANUS.
- May increase local infrastructure pressure as a cost.

**Completion**
- JANUS can no longer reliably predict the group’s route and human operators take over.

**Abort**
- JANUS is already disconnected or the group has reached Diana’s office.

**Protected boundary**
- The disruption does not itself disconnect the external relay; that remains Daniel’s later task.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 4`

---

### SL-3B-E — Reach Diana’s Office

**Source beats:** [3B.2 — Diana’s Office](plot.md#scene-3b2--dianas-office)

**Allowed scene:** `3B`

**Available when**
- JANUS has been overloaded enough that human security has taken direct control.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss

**Dramatic purpose**
- Bring Claire and Josephine into Diana’s office while Daniel holds off security forces.

**Possible realizations**
- Claire and Josephine enter Diana’s office while Daniel holds off security forces.

**Effects**
- May set `executive_office_reached`.

**Completion**
- Claire and Josephine have reached Diana’s office.

**Abort**
- The group leaves the scene before reaching Diana’s office.

**Protected boundary**
- Reaching the office does not confront Diana; that remains `SL-3B-B`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 6`

---

### SL-3B-B — Diana Bargains With the Only Thing She Still Has

**Source beats:** [3B.2 — Diana’s Office](plot.md#scene-3b2--dianas-office)

**Allowed scene:** `3B`

**Available when**
- JANUS has been overloaded enough that human security has taken direct control.
- Claire and Josephine have reached Diana’s office.
- Diana is present and has not yet escaped.
- Preston has not fully destroyed the local situation.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Diana Whitlock
- Preston Whitlock through remote communication
- Detention-site location information available to Diana

**Dramatic purpose**
- Put Diana’s self-preservation against Josephine’s evidence of her direct responsibility.
- Let the player evaluate Diana’s bargain before Preston collapses her position.

**Possible realizations**
- Diana claims surrender is the only way to save the failing facility.
- Josephine confronts her with approvals for experiments.
- Diana offers all detention-site locations.

**Effects**
- May set `executive_experiment_approval_confronted`.
- May set `detention_locations_offer_known`.

**Completion**
- The group has secured Diana’s detention-site information while deciding how much of her word to trust.

**Abort**
- Diana escapes before the confrontation or a non-canonical branch supersedes it.

**Protected boundary**
- Diana’s offer is not automatically trusted; later archive evidence remains independently valuable.

**Pacing window**
- earliest: `turn 0`
- target: `turn 7`
- latest: `turn 8`

---

### SL-3B-D — Preston Makes the Deluge Real

**Source beats:** [3B.3 — Preston’s Betrayal](plot.md#scene-3b3--prestons-betrayal)

**Allowed scene:** `3B`

**Available when**
- Human security control has replaced JANUS’s predictions.
- The group has secured the detention-site locations.
- Diana remains in the office under pressure.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Diana Whitlock
- Preston Whitlock through remote communication
- The office security system and outer access-level water controls

**Dramatic purpose**
- Give Diana’s exposure room to land before Preston demonstrates that she is expendable.
- Turn Preston’s strategic retreat into a real, contained physical danger rather than an arbitrary disaster.

**Possible realizations**
- Preston locks down the office and abandons Diana while transferring national control.
- He turns the harmless diagnostic false alarm into a real deluge in the outer access level.
- Rising water cuts off routes and makes the already-earned drainage and surface-gate resources urgent.

**Effects**
- May set `antagonist_abandoned_executive`.
- May set `facility_destruction_threat`.
- May change Diana from an antagonist in control to a trapped, self-preserving antagonist.

**Completion**
- Preston has committed to flooding the outer access level, and the group has time to react before the relay climax.

**Abort**
- The deluge has already begun through a validated alternate event, and the relay crisis takes priority.

**Protected boundary**
- The deluge does not destroy the facility, cause explosions, or decide Daniel’s fate.

**Pacing window**
- earliest: `turn 0`
- target: `turn 9`
- latest: `turn 10`

---

### SL-3B-C — Daniel Holds the Relay Open

**Source beats:** [3B.4 — Daniel’s Sacrifice](plot.md#scene-3b4--daniels-sacrifice)

**Allowed scene:** `3B`

**Available when**
- JANUS predictive control has been defeated.
- Preston has stripped Diana of control and the protagonists have secured exact detention-site locations.
- The broadcast is ready except for Preston’s control of the external communications relay.
- Daniel is still capable of reaching/operating the relay chamber.

**Participants / items**
- Daniel Voss
- Claire Donovan and Dr. Josephine Castillo through communication where justified
- External communications relay
- Daniel’s confession recording/transmission

**Dramatic purpose**
- Resolve Daniel’s guilt arc through an action that is both operationally necessary and personally accountable.
- Create the final condition for the national transmission without scripting Claire’s emotional response.

**Possible realizations**
- Daniel chooses the relay because his old access makes him the viable operator.
- He transmits a confession that authenticates Josephine’s evidence.
- Security lockdown and rising water make continued relay control costly.
- Claire or Josephine may argue against him, but the authored situation keeps the relay problem concrete.

**Effects**
- May set `relay_open`.
- May set `theorist_confession_available`.
- May set `relay_open`.
- May set `broadcast_started` once Josephine/Claire activate the transmission through the opened relay.
- May critically worsen `theorist_health/status` only through validated effects consistent with the authored sacrifice.
- `broadcast_started` is the Scene 3B → 3C bridge.

**Completion**
- The relay remains open long enough for Josephine and Claire to begin the broadcast.

**Abort**
- A declared fallback solves the relay dependency instead; otherwise incapacitating Daniel beforehand may be game-breaking and must be handled explicitly.

**Protected boundary**
- Daniel’s final survival/fate remains unresolved until the authored flood-and-escape outcome permits it.

**Pacing window**
- earliest: `turn 0`
- target: `turn 11`
- latest: `turn 12`

---

## Storylets for [Scene 3C — Exposure and Escape](plot.md#scene-3c--exposure-and-escape)

### SL-3C-A — Preston Tries to Reframe the Broadcast

**Source beats:** [3C.1 — The National Transmission](plot.md#scene-3c1--the-national-transmission)

**Allowed scene:** `3C`

**Available when**
- `broadcast_started` is true.
- The broadcast path is open.
- Josephine has sufficient evidence to transmit.
- Preston still has remote communications capability.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Preston Whitlock remotely
- Broadcast evidence
- Daniel’s confession, if available
- Live facility feeds where available

**Dramatic purpose**
- Make exposure a contest over credibility rather than a simple upload-success event.
- Let accumulated evidence qualities determine how convincingly Josephine can answer Preston.

**Possible realizations**
- Josephine presents captives, JANUS records, facility locations, experiment evidence, and planning records.
- Preston calls the group terrorists.
- Josephine counters with independently verifiable facility information or live images.
- Daniel’s confession can authenticate evidence without being the only possible credibility support if fallbacks are declared.

**Effects**
- May make the public aware of the conspiracy.
- May set `national_facility_locations_broadcast`.
- May show Preston publicly denying the evidence.
- May set `truth_no_longer_containable` once declared credibility/evidence conditions are met.

**Completion**
- Enough independently checkable evidence is public that Preston cannot contain the story by controlling one broadcast channel.

**Abort**
- Broadcast capability is permanently lost through a validated non-canonical branch.

**Protected boundary**
- Phase Two remains protected until the resolution discovery.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 4`

---

### SL-3C-B — Diana’s Archive Cannot Simply Be Destroyed

**Source beats:** [3C.2 — The Final Confrontation](plot.md#scene-3c2--the-final-confrontation)

**Allowed scene:** `3C`

**Available when**
- Diana is attempting to escape.
- The portable archive is present and recoverable.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Diana Whitlock
- Portable archive of conspirator identities and prisoner locations

**Dramatic purpose**
- Turn a chase/capture into an information-custody problem.
- Prevent “destroy the bad thing” from being an uncomplicated solution because the same archive can save captives.

**Possible realizations**
- Claire stops Diana and learns what the archive contains.
- Diana exploits the mixed contents to bargain.
- Josephine argues for duplication/distribution rather than destruction or sole custody.
- The archive can be copied to independent networks once capability exists.

**Effects**
- May set `portable_archive_secured`.
- May set `archive_contains_prisoner_locations`.
- May set `archive_copies_distributed`.
- May set `executive_captured` when the authored confrontation resolves.

**Completion**
- The archive is preserved/distributed in a way that does not strand the prisoners whose locations it contains.

**Abort**
- The archive is destroyed or lost; future-satisfiability rules determine whether this is merely costly or game-breaking based on declared fallbacks.

**Protected boundary**
- The archive does not automatically contain or reveal Phase Two unless that is explicitly declared elsewhere in the package.

**Pacing window**
- earliest: `turn 0`
- target: `turn 7`
- latest: `turn 8`

---

### SL-3C-C — Escape Through the Deluge

**Source beats:** [3C.3 — The Deluge](plot.md#scene-3c3--the-deluge), [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C`

**Available when**
- Preston’s emergency deluge is running, and rising water is closing the outer access level.
- The prisoners are moving toward escape routes.
- Claire can still use the inspection console to control drainage pumps and one watertight barrier.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss only as allowed by his current status/fate
- Escaping prisoners
- Drainage pumps, a watertight barrier, and the maintenance tunnel
- Emergency surface gates

**Dramatic purpose**
- Give Claire one final infrastructure-and-operations problem while Josephine leads the human evacuation.
- Move the climax into falling action without removing danger too early.

**Possible realizations**
- Claire restores the pumps and holds the watertight barrier until the last captive passes.
- Claire gives the lower levels to the water so the captives can pass.
- Josephine organizes movement through maintenance tunnels.
- The group must accept that not every section can be saved.
- Josephine uses the senior official’s authorization to release the surface gates once.

**Effects**
- May intensify the deluge as Preston seals more access routes.
- Sets `evacuation_route_open` and `evacuation_complete`.
- The clean realization sets `barrier_held`.
- The costly realization sets `captives_out_costly` and `lower_levels_lost`.

**Completion**
- The last captive has passed through the surface gates.

**Abort**
- None in the canonical incident.

**Protected boundary**
- The final Phase Two revelation is delivered only by the authored recovered-JANUS resolution event, not by this escape storylet.

**Pacing window**
- earliest: `turn 0`
- target: `turn 11`
- latest: `turn 12`

---

### SL-3C-H — The Surge Takes the Choice

**Source beats:** [3C.3 — The Deluge](plot.md#scene-3c3--the-deluge)

**Allowed scene:** `3C`

**Available when**
- The final evacuation window has been missed.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Escaping prisoners
- The drainage pumps and watertight barrier

**Dramatic purpose**
- Resolve a stalled evacuation without crediting Claire with an outcome or a cost.

**Possible realizations**
- The surge carries the captives through the gates without Claire's hand on the barrier.

**Effects**
- Sets `evacuation_complete`.
- Sets `surge_forced_evacuation`.

**Completion**
- The surge has carried the captives out.

**Abort**
- None in the canonical incident.

**Protected boundary**
- The final Phase Two revelation remains optional.

**Pacing window**
- earliest: `turn 9`
- target: `turn 10`
- latest: `turn 13`

---

### SL-3C-F — Open the Surface Gates

**Source beats:** [3C.3 — The Deluge](plot.md#scene-3c3--the-deluge), [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C`

**Available when**
- Preston’s emergency deluge is running, and rising water is closing the outer access level.
- The prisoners are moving toward escape routes.
- Claire can still use the inspection console to control drainage pumps and one watertight barrier.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Daniel Voss only as allowed by his current status/fate
- Escaping prisoners
- Drainage pumps, a watertight barrier, and the maintenance tunnel
- Emergency surface gates

**Dramatic purpose**
- Give Claire one final infrastructure-and-operations problem while Josephine leads the human evacuation.
- Move the climax into falling action without removing danger too early.

**Possible realizations**
- Josephine uses the senior official’s authorization to release the surface gates once.

**Effects**
- May set `los_angeles_facility_lost`.

**Completion**
- The surface gates are released and the Los Angeles operation can no longer be concealed.

**Abort**
- Ends on transition to the resolution state.

**Protected boundary**
- The final Phase Two revelation is delivered only by the authored recovered-JANUS resolution event, not by this escape storylet.

**Pacing window**
- earliest: `turn 0`
- target: `turn 11`
- latest: `turn 12`

---

# Resolution-phase storylet realizations

These do **not** create a new playable scene after `3C`. The storylets themselves remain optional realization guidance, but the underlying authored resolution beats that belong to the sole ending—network fragmentation, Preston remaining at large, and the Phase Two revelation—are canonical and must also have non-storylet fallback realizations in the compiled package.

### SL-3C-D — The Network Fractures

**Source beats:** [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C` (resolution phase only)

**Available when**
- `truth_no_longer_containable` is true.
- Captives have reached the surface.
- The broadcast consequences are being summarized.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Public reports from other detention sites

**Dramatic purpose**
- Show distributed consequences without pulling unrelated off-scene NPC private state into the prompt.

**Possible realizations**
- Reports indicate some facilities surrender while others resist.
- Families and communities begin independent rescue efforts.
- Official agencies issue conflicting denials.
- Claire and Josephine understand that Los Angeles was a victory, not an ending.

**Effects**
- May set `national_network_fragmenting`.
- May establish Claire/Josephine’s next-direction facts.

**Completion**
- Reports from other detention sites show the national network breaking apart.

**Abort**
- None in canonical resolution.

**Protected boundary**
- Off-scene facilities are described only through public/currently-known reports.

**Pacing window**
- earliest: `turn 0`
- target: `turn 13`
- latest: `turn 13`

---

### SL-3C-G — Families Begin the Rescue

**Source beats:** [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C` (resolution phase only)

**Available when**
- `truth_no_longer_containable` is true.
- Captives have reached the surface.
- The broadcast consequences are being summarized.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Public reports from other detention sites

**Dramatic purpose**
- Show distributed consequences without pulling unrelated off-scene NPC private state into the prompt.

**Possible realizations**
- Families and communities begin independent rescue efforts.

**Effects**
- May set `community_rescue_efforts_begun`.

**Completion**
- Families and communities begin independent rescue efforts.

**Abort**
- None in canonical resolution.

**Protected boundary**
- Off-scene facilities are described only through public/currently-known reports.

**Pacing window**
- earliest: `turn 0`
- target: `turn 13`
- latest: `turn 13`

---

### SL-3C-E — Phase One

**Source beats:** [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C` (final resolution only)

**Available when**
- Copies of the portable archive have been distributed.
- A partially recovered JANUS file is available.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Partially recovered JANUS file

**Dramatic purpose**
- Offer the final sequel-scale reversal without deciding whether the evacuation is complete.

**Possible realizations**
- Josephine or Claire notices the operation label “Phase One.”
- The recovered material identifies Phase Two as an effort to provoke conflict among those who remained.
- The revelation changes the meaning of the unrest already visible outside the facility.

**Effects**
- Sets `phase_one_label_known`.
- Sets `phase_two_conflict_plan_known`.
- Preserves `antagonist_at_large`.

**Completion**
- The final unresolved threat is established.

**Abort**
- None in canonical resolution.

**Protected boundary**
- Do not invent Phase Two mechanisms beyond the source statement that it was designed to provoke conflict among those who remained.

**Pacing window**
- earliest: `turn 0`
- target: `turn 14`
- latest: `turn 14`

---

# Coverage index

| Playable scene | Storylets | Primary function |
|---|---|---|
| [1A](plot.md#scene-1a--josephines-disappearance) | `SL-1A-A` … `SL-1A-I` | Crime-scene inference, kitchen details, Josephine’s evidence, witness, first authority pressure |
| [1B](plot.md#scene-1b--the-lead-in-the-park) | `SL-1B-A` … `SL-1B-E` | Hidden clue recovery, bench lead, clue interpretation, Daniel trust, pursuit |
| [1C](plot.md#scene-1c--discovery-of-the-facility) | `SL-1C-A` … `SL-1C-D` | Facility discovery, living captives, one advantage, costly recovery after a missed window |
| [2A](plot.md#scene-2a--false-identities) | `SL-2A-B`, `SL-2A-C`, `SL-2A-D` | Manifold observation, real fault diagnosis, watched entry, recovery under supervision |
| [2B](plot.md#scene-2b--evidence-and-betrayal) | `SL-2B-A`, `SL-2B-B`, `SL-2B-C`, `SL-2B-D` | Own-file observation, one-file JANUS discovery, whispered confrontation, Josephine’s reply |
| [2C](plot.md#scene-2c--the-trap-closes) | `SL-2C-C`, `SL-2C-D`, `SL-2C-E` | Diana’s answered offer, physical commitment, Josephine’s route |
| [3A](plot.md#scene-3a--reaching-josephine) | `SL-3A-A` … `SL-3A-C` | Reunion reversal, experiments, deadline/override |
| [3B](plot.md#scene-3b--the-battle-for-the-broadcast) | `SL-3B-A` … `SL-3B-C` | Defeat JANUS, confront Diana, open relay |
| [3C](plot.md#scene-3c--exposure-and-escape) | `SL-3C-A` … `SL-3C-H` | Broadcast credibility, archive custody, deluge escape, epilogue |

## Canonical scene beats vs. optional storylets

The compiled story package may declare a **canonical bridge event** for a scene transition. A canonical bridge event is story progression that must eventually become true for the single authored scene chain to continue, but **no storylet is itself mandatory**. Storylets are optional realization guidance: free-text player action, NPC reaction, or pacing pressure may realize the same validated fact operation without selecting a storylet.

Bridge facts should describe why the current scene is complete and the next scene is now necessary; they should not pre-assert a revelation whose dramatic payoff belongs to the next scene. Pacing events should create observable pressure or consequences rather than unearned player knowledge.

Current bridge facts are: `friend_lead_actionable`, `transport_route_departure_ready`, `facility_infiltration_needed`, `restricted_corridor_access`, `archive_crisis_understood`, `combined_broadcast_rescue_plan_known`, `command_levels_assault_underway`, and `broadcast_started`.

## Authoring notes

1. **Optional means optional.** A scene must remain satisfiable even if none of its ordinary storylets are selected. Canonical bridge events may be required, but storylets only provide optional realization guidance for them.
2. **No fixed action vocabulary.** “Possible realizations” are prompt guidance only. The LLM interprets arbitrary player roleplay and proposes semantic effects.
3. **Scene-local context first.** Only participating/present/relevant entities should enter the default turn context. Off-scene references should add only public/currently-known facts.
   A later scene participant is not automatically present: Daniel cannot speak in 1B until `SL-1B-B` establishes his encounter, Josephine cannot speak directly in 3A until `SL-3A-A`, the imprisoned official cannot speak directly in 3A until `SL-3A-D`, and Diana cannot speak directly in 3B until `SL-3B-E` brings the group to her office.
4. **Pressure carries pacing.** `SL-2C-D`, `SL-3A-C`, and the deluge/broadcast situations are natural places for deterministic pressure. Pressure may force circumstances to worsen or a canonical event to become urgent, but it must not grant Claire unexplained knowledge.
5. **Required dependencies stay explicit elsewhere.** The memory card, Daniel, broadcast access, relay access, archive, or any substitutes/fallbacks should be declared in the package dependency model; this file does not silently make them mandatory.
6. **Protected revelations are monotonic.** Optional content can foreshadow later facts, but it must not make a protected revelation true/known before the original scene permits it.
7. **Effects are bounded proposals.** The exact fact paths, numeric pressure ranges, trigger predicates, and transition priorities belong in validated package data rather than being inferred from prose here.

## Design-reference rationale

This pool follows the architecture summarized in `storylet.md`:

- Façade-style organization keeps higher-level dramatic progression separate from lower-level reactive realization.
- Failbetter-style quality-based narrative makes small storylets available from mutable state and lets their effects feed later availability.
- The “Grandfather Clock” pattern is especially close to the intended pacing model: fast local activity can build progress while the major narrative chain advances at a deliberately controlled rate.
- Full causal planning is not treated as the runtime authoring model; deterministic dependency/future-satisfiability checks protect the authored scene spine instead.
