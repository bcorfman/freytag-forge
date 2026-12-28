# Continuity Initiative Storylets

> Companion storylet pool for [`plot.md`](plot.md).
>
> **Design contract:** Storylets are optional, bounded situations attached to a playable scene. They may reveal already-permitted context, change pressure, move a scene-local NPC/item, or help satisfy a scene trigger. They are **not** hidden mandatory actions and do not replace free-form LLM roleplay. The player is always Dana Whitfield.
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

## Storylets for [Scene 1A — Laura’s Disappearance](plot.md#scene-1a--lauras-disappearance)

### SL-1A-A — The House Does Not Look Abandoned

**Source beats:** [1A.1 — Laura Is Gone](plot.md#scene-1a1--laura-is-gone), [1A.2 — Laura’s Last Investigation](plot.md#scene-1a2--lauras-last-investigation)

**Allowed scene:** `1A`

**Available when**
- Dana is at the house.
- The forced entry, missing work materials, or overturned chair have not yet been meaningfully reconciled.
- The federal patrol has not made the house unsafe.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton, only through her possessions and prior presence
- Laura’s phone
- Hidden memory card
- Laura’s missing tablet/work bag as absence evidence

**Dramatic purpose**
- Turn the house from a generic post-disappearance loss into a physical crime scene.
- Let player curiosity accumulate toward the authored conclusion that Laura was probably taken.

**Possible realizations**
- Dana notices that the disorder is too localized to fit ordinary looting.
- Handling Laura’s phone makes the missing tablet and work bag stand out.
- Inspecting the back door changes Dana’s working theory.
- A failed or hurried search can leave uncertainty while still increasing suspicion.

**Effects**
- May increase `friend_abduction_suspicion`.
- May establish one or more already-authored evidence facts as noticed.
- May make the memory card easier to discover without making this storylet the only route to it.

**Completion**
- Dana has enough physical evidence to treat forced removal as a serious possibility.

**Abort**
- Dana leaves the house after the scene transition becomes valid.
- The federal patrol forces the immediate threat situation to dominate.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1A-G — What the Kitchen Kept

**Source beats:** [1A.1 — Laura Is Gone](plot.md#scene-1a1--laura-is-gone)

**Allowed scene:** `1A`

**Available when**
- Dana is at the house.
- The patrol is not in the house.

**Participants / items**
- Dana Whitfield
- Laura's workstation
- Mug of tea, reading glasses, manuscript pages, wall calendar, and lake photograph

**Dramatic purpose**
- Let the kitchen read as a person's last hour so Laura's disappearance feels like a loss.

**Possible realizations**
- Dana reads the workstation as Laura's last hour: a faintly warm mug of tea and her reading glasses folded on red-penned manuscript pages.
- Dana reads the kitchen walls as a life interrupted: the calendar with Saturday circled and the photograph of the two of them at a lake.

**Effects**
- Sets `kitchen_last_hour_read` and preserves the existing abduction suspicion.

**Completion**
- Dana has read the kitchen as Laura's last hour.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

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
- Dana is at or near her truck.

**Participants / items**
- Dana Whitfield
- Truck radio

**Dramatic purpose**
- Let Dana test Laura's warning with her own skills.

**Possible realizations**
- Dana turns up the truck radio, times two passes, and confirms the same ninety seconds repeat word for word.

**Effects**
- Sets `broadcast_loop_confirmed`.

**Completion**
- Dana has timed the repeating broadcast.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 2`
- target: `turn 6`
- latest: `turn 11`

---

### SL-1A-I — The Neighbor at the Fence

**Source beats:** [1A.4 — The First Threat](plot.md#scene-1a4--the-first-threat)

**Allowed scene:** `1A`

**Available when**
- Dana is outside the house.
- Dana has not yet heard the neighbor.

**Participants / items**
- Dana Whitfield
- Ned Oakes

**Dramatic purpose**
- Give the player a human witness who is unsure and frightened, and plant the sense that something went door to door.

**Possible realizations**
- Ned Oakes recounts what he saw when Dana talks to Ned Oakes or asks the neighbor, while admitting he is not sure what he saw.

**Effects**
- Sets `neighbor_account_heard`.

**Completion**
- Dana has heard Ned Oakes's account.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 4`
- target: `turn 5`
- latest: `turn 10`

### SL-1A-J — What Laura's Phone Kept

**Source beats:** [1A.2 — Laura’s Last Investigation](plot.md#scene-1a2--lauras-last-investigation)

**Allowed scene:** `1A`

**Available when**
- No additional condition beyond being in scene 1A.

**Participants / items**
- Dana Whitfield
- Laura's phone
- Officer Moreno, if the patrol is in the house

**Dramatic purpose**
- Let Laura's phone preserve a private warning and Dana's unanswered attempts to reach her, while an officer's watching makes the discovery uneasy.

**Possible realizations**
- Dana enters Laura's passcode and reads the 4:07am text while the patrol is not in the house.
- Dana enters Laura's passcode and reads the 4:07am text while Officer Moreno watches from the kitchen.
- Dana scrolls below the text and sees her own unanswered calls to Laura.

**Effects**
- Sets `friend_text_read` when Dana reads the text.
- Sets `player_calls_read` when Dana sees her unanswered calls.
- Preserves the existing abduction suspicion without revealing what happened to Laura.

**Completion**
- Dana has seen her own unanswered calls to Laura on the phone.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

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
- Dana Whitfield
- Victor Hale
- Corridor camera

**Dramatic purpose**
- Let Dana notice when the corridor camera stops watching Victor.

**Possible realizations**
- Dana looks up at or watches the corridor camera.

**Effects**
- Sets `corridor_watch_lifted`.

**Completion**
- The corridor camera has returned to its sweep.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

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
- Dana Whitfield
- Cart tags
- Transfer carts

**Dramatic purpose**
- Let Dana connect the held transfer records to the carts in the chamber.

**Possible realizations**
- Dana reads the tags on the transfer carts.

**Effects**
- Sets `held_carts_known`.

**Completion**
- Dana knows the carts carry held transfers.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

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
- Dana Whitfield
- Monitor light
- Broadcast uplink

**Dramatic purpose**
- Let Dana read the uplink’s visible warning about its outbound channel.

**Possible realizations**
- Dana checks the monitor light on the uplink.

**Effects**
- Sets `uplink_eye_seen`.

**Completion**
- Dana has seen the uplink’s monitor light.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-1A-E — The DQW Mark

**Source beats:** [1A.1 — Laura Is Gone](plot.md#scene-1a1--laura-is-gone)

**Allowed scene:** `1A`

**Available when**
- Dana does not yet have Laura's memory card.

**Participants / items**
- Dana Whitfield
- Laura's workstation drawer carved DQW
- Hidden memory card

**Dramatic purpose**
- Let the DQW mark reward a careful search of Laura's workstation before the patrol closes in.

**Possible realizations**
- Dana searches beneath the DQW drawer, finds Laura's hidden memory card, and keeps it with her.
- While a patrol officer is in the house, Dana finds the card in plain sight of the officer, who challenges her.

**Effects**
- May set `memory_card_recovered` when Dana finds the card.
- May set `card_challenged` and `player_marked_by_patrol` when an officer sees Dana take the card.
- The officer then demands the card (`officer_demanded_card`), and the departure line acknowledges the demand; custody remains the player's choice.

**Completion**
- Dana has Laura's memory card.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 1`
- target: `turn 3`
- latest: `turn 12`

---

### SL-1A-F — Opening and Closing the Drawer

**Source beats:** [1A.1 — Laura Is Gone](plot.md#scene-1a1--laura-is-gone)

**Allowed scene:** `1A`

**Available when**
- Dana does not yet have Laura's memory card.

**Participants / items**
- Dana Whitfield
- Laura's workstation drawer carved DQW
- Hidden memory card

**Dramatic purpose**
- Let opening the drawer show its contents without revealing the gap.
- Let closing the opened drawer point Dana toward the thin gap without recovering the memory card.

**Possible realizations**
- Dana pulls or opens the drawer and sees a stapler, spare batteries, pens, and binder clips.
- Dana examines the carved initials after the gap has been found and repeats what she sees beneath the drawer.
- Dana closes the opened drawer and finds the thin gap beneath its lower edge.

**Effects**
- Opening the drawer sets `drawer_opened`.
- Closing the opened drawer sets `drawer_gap_pointed_out`.
- Does not recover the memory card.

**Completion**
- Dana has been pointed toward the thin gap beneath the drawer.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal who took Laura, JANUS, Victor’s role, the detention network, or the true mechanics of the disappearances.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

**Non-coercion note:** Offer as a consequence of free-text investigation. Do not present it as a choice or required command; equivalent drawer searches may validate the same operation.

---

### SL-1A-B — Laura Hid Something for Dana

**Source beats:** [1A.2 — Laura’s Last Investigation](plot.md#scene-1a2--lauras-last-investigation), [1A.3 — The Interrupted Message](plot.md#scene-1a3--the-interrupted-message)

**Allowed scene:** `1A`

**Available when**
- Dana remains able to search Laura’s work area.
- The memory card has not been destroyed or permanently lost.
- Laura’s investigation is not yet understood.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton through research notes, author drafts, and recordings
- Hidden memory card
- Damaged voice recording

**Dramatic purpose**
- Provide a compact investigative situation in which Laura’s own preparation gives her best friend Dana direction.
- Reinforce Laura as an active researcher rather than merely a missing objective.

**Possible realizations**
- Dana discovers and secures the memory card through careful searching before reading its files.
- Dana then reads the damaged recording and card files in either authored order, but the recording is never heard before the card is secured.
- Dana may initially mistrust the material and only later connect it to the forced entry.
- The recording can emotionally sharpen the danger without adding facts beyond Laura’s authored warning.

**Effects**
- May set `memory_card_recovered` when Dana secures the card.
- May set `continuity_initiative_known`.
- May establish Dana's distrust of the emergency broadcasts as part of the warning's emotional force.
- May deepen the context for Laura's investigation.
- May set `friend_lead_actionable` once Dana has a concrete lead she can follow away from the house.

**Completion**
- Dana possesses or has securely copied the relevant evidence and understands that Laura expected danger.

**Abort**
- The evidence becomes inaccessible through a player-caused destructive proposal; if it is a required future dependency with no fallback, normal game-break handling applies.

**Protected boundary**
- “Continuity Initiative” may be known as Laura’s suspicious emergency program, but its actual national purpose remains protected.

**Pacing window**
- earliest: `turn 2`
- target: `turn 5`
- latest: `turn 6`

---

### SL-1A-D — The Rest of Laura's Files

**Source beats:** [1A.2 — Laura’s Last Investigation](plot.md#scene-1a2--lauras-last-investigation)

**Allowed scene:** `1A`

**Available when**
- Dana has recovered Laura’s damaged warning but not yet read all of her research files.
- Dana is already carrying the recovered memory card.
- Dana remains able to search Laura’s work area.
- The memory card has not been destroyed or permanently lost.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton through her research notes
- Recovered memory card in Dana's custody

**Dramatic purpose**
- Guarantee that the concrete lead away from the house stays earnable when Dana reads the damaged recording before the remaining research files.
- Keep the already-recovered memory card's remaining files, not the damaged recording alone, as the thing that names where Laura was working.

**Possible realizations**
- Dana reads enough of the remaining files on the card she is carrying to know where Laura was pointing.
- Dana reads only fragments of the research on the card she is carrying, but they still name the exchange point Laura used.

**Effects**
- Sets `continuity_initiative_known`.
- Sets `friend_lead_actionable` once Dana has a concrete lead she can follow away from the house.
- May set `friend_abduction_suspicion`.

**Completion**
- Dana holds or has copied Laura’s research and knows where to go next.

**Abort**
- The card becomes inaccessible through a player-caused destructive proposal; if it is a required future dependency with no fallback, normal game-break handling applies.

**Protected boundary**
- “Continuity Initiative” may be known as Laura’s suspicious emergency program, but its actual national purpose remains protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

---

### SL-1A-C — The Welfare Check Feels Like a Search

**Source beats:** [1A.4 — The First Threat](plot.md#scene-1a4--the-first-threat)

**Allowed scene:** `1A`

**Available when**
- Dana is still at or immediately around the house.
- The federal emergency patrol has arrived.
- Laura's recovered warning has established the immediate danger.
- Dana has not openly surrendered Laura’s investigation materials.

**Participants / items**
- Dana Whitfield
- Federal emergency patrol officers
- Laura’s office/work materials
- Hidden memory card, if currently carried or concealed
- Reflective gate tape

**Dramatic purpose**
- Add pressure and force Dana to interpret official behavior without requiring a scripted confrontation.
- Establish that the search is dangerous before the park sequence.

**Possible realizations**
- Dana deflects questions while observing what the officers care about.
- An officer’s attention to Laura’s research becomes more revealing than the stated welfare-check purpose.
- Dana notices the reflective marker only after the patrol leaves.
- Open defiance may raise pressure without automatically forcing combat.

**Effects**
- May establish `house_marked_for_return` through the marked gate.
- May set `house_marked_for_return`.
- May make the official story less credible.
- May create immediate pressure to leave the house.

**Completion**
- The patrol departs or the interaction otherwise resolves without ending the authored story.

**Abort**
- Dana is no longer at the house.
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
- Laura's lead is actionable.

**Participants / items**
- Dana Whitfield
- Dana's truck
- Park bench

**Dramatic purpose**
- When Dana tries to drive to the park before the street is clear, answer in the fiction and hold her for a moment instead of ignoring the command.

**Possible realizations**
- Dana tries to leave for the park, but holds back when the street is not clear.

**Effects**
- Sets `departure_held`.
- Does not change pacing, transition, or the scene floor.

**Completion**
- Dana has held back from driving to the park while the street is not clear.

**Abort**
- Dana leaves scene 1A.

**Protected boundary**
- Does not reveal JANUS, Victor, detention, or dead-drop contents.
- Does not set `memory_card_recovered`, `friend_lead_actionable`, `patrol_return_pressure`, `patrol_departed`, or any transition trigger.

**Pacing window**
- earliest: `turn 4`
- target: `turn 10`
- latest: `turn 12`

## Storylets for [Scene 1B — The Lead in the Park](plot.md#scene-1b--the-lead-in-the-park)

### SL-1B-D — Beneath the Park Bench

**Source beats:** [1B.1 — Laura’s Dead Drop](plot.md#scene-1b1--lauras-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Dana has not recovered the clues under the park bench.

**Participants / items**
- Dana Whitfield
- Park bench
- Transit token
- Handwritten number sequence
- Laura's photograph

**Dramatic purpose**
- Reward an underside search with the clues Laura left for Dana.

**Possible realizations**
- Dana searches beneath the bench, retrieves all three clues, and keeps them with her.

**Effects**
- Sets `bench_clues_recovered`.

**Completion**
- Dana has recovered the three clues.

**Abort**
- Dana leaves scene 1B.

**Protected boundary**
- Finding the clues does not identify the route or the photographed man.
- It does not identify Victor, establish trust, or reveal the fate of the missing.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 12`

---

### SL-1B-A — The Dead Drop Has More Than One Meaning

**Source beats:** [1B.1 — Laura’s Dead Drop](plot.md#scene-1b1--lauras-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Dana has recovered the three clues beneath the park bench.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton through the dead drop
- Transit token
- Handwritten number sequence
- Photograph of Laura with Victor

**Dramatic purpose**
- Let the player decide which clue feels most important while all clues still point toward the authored transport/test history.
- Build a quality-based investigative texture rather than a single “correct” inspection.

**Possible realizations**
- The dates lead Dana to suspect earlier tests.
- The photograph makes the unknown man personally important.
- The transit token and handwritten sequence can be correlated into routing information that points toward a freight/industrial destination, rather than merely suggesting physical infrastructure.
- The number sequence remains unresolved context for later interpretation.

**Effects**
- May reveal evidence of earlier secret tests.
- May set `theorist_face_known`.
- May make the transport route more compelling to investigate.

**Completion**
- Dana has identified the transport route or recognized the man in the photograph.

**Abort**
- The park situation is overtaken by the pursuit/ambush.

**Protected boundary**
- Victor is not yet established as trustworthy or as a JANUS developer.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-1B-E — The Bench Points Beneath

**Source beats:** [1B.1 — Laura’s Dead Drop](plot.md#scene-1b1--lauras-dead-drop)

**Allowed scene:** `1B`

**Available when**
- Dana has not recovered the clues under the park bench.

**Participants / items**
- Dana Whitfield
- Park bench

**Dramatic purpose**
- Give a plain look at the bench a short authored reply.
- Point Dana toward the space beneath the bench without recovering the clues.

**Possible realizations**
- Dana looks the bench over and notices the shadowed space beneath it.

**Effects**
- Sets `bench_underside_pointed_out`.
- Does not recover the clues.

**Completion**
- Dana has been pointed toward the space beneath the park bench.

**Abort**
- Dana leaves scene 1B.

**Protected boundary**
- Does not name or reveal what is beneath the bench, and does not identify Victor, trust, or the fate of the missing.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

**Non-coercion note:** Offer as a consequence of free-text investigation. Do not present it as a choice or required command; equivalent careful looks at the bench may validate the same operation.

---

### SL-1B-F — Left Behind

**Source beats:** [1B.1 — Laura’s Dead Drop](plot.md#scene-1b1--lauras-dead-drop)

**Allowed scene:** `1B`

**Available when**
- No conditions.

**Participants / items**
- Dana Whitfield
- Picnic blanket
- Bicycle
- Dog leash

**Dramatic purpose**
- Let Dana read the abandoned park as a moment cut short.

**Possible realizations**
- The park is abandoned: a bicycle and a picnic were left behind.

**Effects**
- Sets `park_left_behind_read`.

**Completion**
- Dana has read the abandoned park as a moment cut short.

**Abort**
- Dana leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Victor's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 12`

---

### SL-1B-G — The Stranger Knows the Words

**Source beats:** [1B.2 — The Man Following Her](plot.md#scene-1b2--the-man-following-her)

**Allowed scene:** `1B`

**Available when**
- Victor has not yet been identified.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Park loudspeaker

**Dramatic purpose**
- Let Dana notice that the stranger knows the looping emergency statement.

**Possible realizations**
- The stranger mouths the loudspeaker's emergency statement along with it.

**Effects**
- Sets `stranger_knows_script`.

**Completion**
- Dana has seen the stranger mouth the emergency statement ahead of the loudspeaker.

**Abort**
- Dana leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Victor's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 4`
- latest: `turn 8`

---

### SL-1B-H — The Emergency Water

**Source beats:** [1B.3 — Victor’s Warning](plot.md#scene-1b3--victors-warning)

**Allowed scene:** `1B`

**Available when**
- Dana has credible reason to believe at least some missing people are alive.

**Participants / items**
- Dana Whitfield
- Picnic thermos

**Dramatic purpose**
- Let Dana connect the picnic's emergency water to Victor's warning.

**Possible realizations**
- The thermos carries a county emergency-water label.

**Effects**
- Sets `emergency_water_label_read`.

**Completion**
- Dana has read the emergency-water label on the picnic thermos.

**Abort**
- Dana leaves scene 1B.

**Protected boundary**
- Does not reveal JANUS, Victor's history, or JANUS Phase Two.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 12`

---

### SL-1B-B — Is Victor Hunter or Rescuer?

**Source beats:** [1B.2 — The Man Following Her](plot.md#scene-1b2--the-man-following-her), [1B.3 — Victor’s Warning](plot.md#scene-1b3--victors-warning)

**Allowed scene:** `1B`

**Available when**
- Victor is following or has just contacted Dana.
- Dana has not yet reached a stable judgment about Victor.

**Participants / items**
- Dana Whitfield, former assessment lead for the U.S. Army with Army intelligence, infrastructure, and operations experience
- Victor Hale
- Photograph from the dead drop

**Dramatic purpose**
- Create an early trust problem without forcing the player to accept Victor immediately.
- Give Victor a reason to earn provisional credibility through behavior and limited disclosure.

**Possible realizations**
- Dana confronts Victor with the photograph.
- Dana tries to evade him and sees Victor intervene against the patrol.
- Dana questions how Victor knows the missing are alive.
- Victor refuses full disclosure, preserving suspicion.

**Effects**
- May change `trust_theorist` within an early bounded range.
- May set `theorist_identified`.
- May set `missing_may_be_alive`.
- May set `transport_route_identified` when Victor can credibly connect Laura’s transit clue to the removal operation.
- May leave Victor suspicious even as trust increases.

**Completion**
- Dana has enough reason to continue with Victor, even if he remains distrustful.

**Abort**
- Victor becomes unavailable through a validated destructive branch.
- The park escape forces immediate movement into the next situation.

**Protected boundary**
- Victor may admit prior Continuity Initiative work, but not yet the full JANUS-development history.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 7`

---

### SL-1B-C — The Gate Code Gives Victor Away

**Source beats:** [1B.4 — The Park Ambush](plot.md#scene-1b4--the-park-ambush)

**Allowed scene:** `1B`

**Available when**
- A tactical/emergency team has closed on Dana and Victor.
- The secured maintenance route is relevant.
- Victor remains capable of helping.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Tactical/emergency patrol
- Secured service gate

**Dramatic purpose**
- Turn escape pressure into character evidence.
- Let Victor solve an immediate problem in a way that creates a larger trust problem.

**Possible realizations**
- Victor opens a secured service gate without looking at its keypad.
- Dana notices how practiced Victor is with the system.
- Victor minimizes the significance of his access.
- The escape succeeds but the player can press him afterward.

**Effects**
- May increase immediate danger.
- May leave Victor more suspicious.
- May set `theorist_retains_system_access`.
- May establish `transport_route_identified` when Victor’s retained access and the escape route make the physical removal route followable.

**Completion**
- Dana and Victor escape the immediate park pursuit.

**Abort**
- The maintenance route is no longer relevant or the scene has advanced.

**Protected boundary**
- The access proves deeper involvement, not the exact nature of Victor’s guilt.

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
- Dana and Victor are at the freight terminal/industrial site.
- The underground complex has not yet been fully confirmed.
- The transfer window remains open.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Transit token
- Freight-terminal infrastructure

**Dramatic purpose**
- Give Dana’s Army infrastructure and operations background real investigative weight.
- Make discovery of the facility emerge from physical contradictions in the site.

**Possible realizations**
- Dana compares declared abandonment with electrical load, ventilation, and recent infrastructure work.
- Victor supplies operational context while Dana supplies infrastructure and operations analysis.

**Effects**
- May set `facility_proof`.
- May reveal evidence of continuing facility activity.

**Completion**
- Dana and Victor have proof that the terminal is active.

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
- Dana can observe the captive-processing area.
- Laura’s status remains unconfirmed.
- The transfer window remains open.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Sedated prisoners
- Dr. Laura Benton only as a possible, obscured sighting
- Laura’s missing-person evidence/identification records, if available

**Dramatic purpose**
- Convert abstract conspiracy evidence into immediate human stakes.
- Intensify Dana’s rescue impulse while preserving uncertainty about Laura.

**Possible realizations**
- Dana studies the prisoners through the observation shaft.
- She watches a woman who might be Laura but cannot obtain certainty.
- Victor offers copying the prisoner numbers for stronger proof.
- Victor offers help with the transfer route at the cost of the full number set.

**Effects**
- May set `captives_confirmed_alive`.
- May make rescue more urgent.
- May set `friend_possible_sighting` without confirming Laura's location.

**Completion**
- Dana accepts that living captives are being held here.

**Abort**
- Observation becomes impossible because of security movement or scene progression.

**Protected boundary**
- Laura’s exact position and resistance network remain protected.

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
- Dana knows captives are present.
- The transfer window remains open.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Prisoner number record
- Service entrance

**Dramatic purpose**
- Force a meaningful choice while the transfer window remains open.

**Possible realizations**
- Dana copies the visible prisoner numbers and matches them to missing-person records.
- Dana asks Victor about the transfer route or has him open the service entrance with the transit token.

**Effects**
- The copy outcome establishes `processing_numbers_copied` and `facility_infiltration_needed`.
- The route outcome establishes `service_level_access_known`, `evidence_gap_processing_numbers`, `facility_infiltration_needed`, and `trust_theorist`.

**Completion**
- Dana has chosen proof or a route into the facility.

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
- Dana Whitfield
- Victor Hale
- Service entrance

**Dramatic purpose**
- Turn the missed window into a costly final chance to enter.

**Possible realizations**
- Victor invites Dana to follow him through the service entrance. The offer alone grants nothing.
- Victor leads Dana through the service entrance while the sweep closes in.

**Effects**
- Reuses the secure-route outcome.
- Establishes `terminal_sweep_closing` as the recovery cost.

**Completion**
- Dana reaches the next scene.

**Abort**
- Dana leaves the scene.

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
- Dana has read the emergency-water label.

**Participants / items**
- Dana Whitfield
- Water pallets

**Dramatic purpose**
- Tie the park's emergency water to the active terminal.

**Possible realizations**
- Dana inspects the water pallets, their bottles, or their label.

**Effects**
- Sets `dock_water_matched`.

**Completion**
- Dana has matched the dock's water pallets to the thermos lot number.

**Abort**
- Dana leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Victor's history, or the later phase.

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
- Dana Whitfield
- Victor Hale

**Dramatic purpose**
- Show Victor keeping watch while Dana studies the processing line.

**Possible realizations**
- Dana watches Victor while the shaft view is open.

**Effects**
- Sets `theorist_watches_door`.

**Completion**
- Dana has noticed Victor watching the door.

**Abort**
- Dana leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Victor's history, or the later phase.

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
- Dana Whitfield
- Overhead speaker
- Air vents

**Dramatic purpose**
- Connect the terminal's broadcast to the park's emergency statement.

**Possible realizations**
- Dana listens to the air vents, the speaker, or the sound from below.

**Effects**
- Sets `line_broadcast_heard`.

**Completion**
- Dana has heard the park's emergency statement over the processing line.

**Abort**
- Dana leaves scene 1C.

**Protected boundary**
- Does not reveal the protected system, Victor's history, or the later phase.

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
- Dana Whitfield
- Victor Hale
- The shift supervisor
- Cooling manifold and pressure gauge

**Protected boundary**
- The full diagnosis and restricted access remain unresolved until the supervisor hears Dana's explanation.

**Dramatic purpose**
- Let Dana inspect the manifold and find the fault before the supervisor asks for her diagnosis.

**Possible realizations**
- Dana feels the cooling lines, reads the gauge, or traces the vent.
- The supervisor asks what is failing and what happens if nobody fixes it.

**Effects**
- May set `manifold_fault_found`.

**Completion**
- Dana has found the cooling-water pressure fault.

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
- Dana and Victor are at the facility gate.
- The shift supervisor is questioning their unscheduled inspection.
- `manifold_fault_found` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- The shift supervisor
- Inspection console
- False credentials

**Dramatic purpose**
- Make Dana’s infrastructure experience the reason the cover works.
- Let entry succeed while Helen quietly watches Victor.

**Possible realizations**
- The supervisor takes them to the cooling manifold and says, “Show me.”
- Dana feels the pipe, reads the gauge, and traces the vent.
- She explains the real pressure fault in her own words.
- A camera turns toward Victor and stays on him.
- The inspection console reports faults and cycles noncritical systems.
- The console cannot open detention cells or change the main flood controls.

**Effects**
- May set `restricted_corridor_access`.
- May set `executive_observing_infiltrators`.
- May set `inspection_console_used`.
- A doubtful explanation may set `cover_suspected`.

**Completion**
- Dana and Victor have reached the infrastructure corridors.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- Dana and Victor do not learn that Helen is watching them.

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
- Dana Whitfield
- Victor Hale
- Inspector badges

**Dramatic purpose**
- Let Dana notice how easily Victor understands the forged badges.

**Possible realizations**
- Dana asks Victor about the badges or checks them.

**Effects**
- Sets `badge_craft_noted`.

**Completion**
- Dana has noticed Victor's precise knowledge of the badge readers.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Victor's past, and Helen's interest remain undisclosed.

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
- Dana Whitfield
- The shift supervisor
- Alarm log

**Dramatic purpose**
- Let Dana read the history behind the supervisor's anger.

**Possible realizations**
- Dana reads or checks the alarm log on the supervisor's tablet.

**Effects**
- Sets `alarm_log_read`.

**Completion**
- Dana has read the cooling alarm history.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Victor's past, and Helen's interest remain undisclosed.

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
- Dana Whitfield
- Return line

**Dramatic purpose**
- Let Dana trace the building consequence of the manifold fault.

**Possible realizations**
- Dana traces or follows the return line from the manifold.

**Effects**
- Sets `return_line_traced`.

**Completion**
- Dana has traced the return line to the pumps and the heavy door.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- The protected system, Victor's past, and Helen's interest remain undisclosed.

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
- Dana Whitfield
- Victor Hale
- Security camera

**Dramatic purpose**
- Let Dana observe the camera's attention without explaining it.

**Possible realizations**
- Dana looks at or watches the security camera.

**Effects**
- Sets `camera_on_theorist_seen`.

**Completion**
- Dana has seen the camera turn toward Victor.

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
- Dana Whitfield
- Victor Hale
- The shift supervisor
- Inspection console

**Dramatic purpose**
- Turn a missed inspection window into entry under watch.

**Possible realizations**
- The supervisor’s patience ends.
- He escorts Dana and Victor to the manifold and watches the test.
- Dana proves the fault well enough to reach the infrastructure corridors.
- The supervisor logs the inspection for follow-up.

**Effects**
- Sets `restricted_corridor_access`.
- Sets `executive_observing_infiltrators`.
- Sets `inspection_console_used`.
- Sets `cover_suspected`.
- Sets `supervisor_escorting`.

**Completion**
- Dana and Victor have reached the infrastructure corridors under watch.

**Abort**
- The scene is no longer `2A`.

**Protected boundary**
- Dana and Victor do not learn that Helen is watching them.

**Pacing window**
- earliest: `turn 5`
- target: `turn 6`
- latest: `turn 10`

---

## Storylets for [Scene 2B — Evidence and Betrayal](plot.md#scene-2b--evidence-and-betrayal)

### SL-2B-A — Her Own File

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Dana Was Bait](plot.md#scene-2b2--dana-was-bait)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Archive terminals
- Dana's personnel file

**Protected boundary**
- The full JANUS history and the final name choice remain unresolved until the observation is complete.

**Dramatic purpose**
- Let Dana pull her own file and learn why she was selected before Victor offers the name choice.

**Possible realizations**
- Dana pulls her own file at the archive terminals.
- The file says she was retained to lead investigators to Hale and names Victor as an author.
- Victor whispers the choice about keeping or erasing his name.

**Effects**
- May set `player_file_read`.

**Completion**
- Dana has pulled and read her own file.

**Abort**
- The scene is no longer `2B`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 1`
- latest: `turn 3`

### SL-2B-B — Victor’s Name Is in the Build Records

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Dana Was Bait](plot.md#scene-2b2--dana-was-bait), [2B.3 — Victor’s Role](plot.md#scene-2b3--victors-role)

**Allowed scene:** `2B`

**Available when**
- Dana and Victor are in the records archive.
- The audit sweep is moving through the stacks.
- `player_file_read` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- The shift supervisor
- Archive terminals
- Copied JANUS files

**Dramatic purpose**
- Make one file pull reveal Dana’s bait status, JANUS, and Victor’s role.
- Turn the audit into a whispered confrontation.

**Possible realizations**
- Dana pulls her own file first.
- The record reads, “RETAINED — predicted to lead investigators to Hale.upper.”
- The build record below it names Victor as JANUS’s author.
- Dana confronts Victor between the shelves while the audit passes.
- Victor admits that he wrote the software and claims he broke with Martin.
- Victor asks Dana to remove his name before they copy the files.
- Dana keeps his name or lets him erase it.

**Effects**
- May set `janus_known`.
- May set `janus_evidence`.
- May set `player_was_bait`.
- May set `friend_selected_for_resistance_influence`.
- May set `theorist_janus_role_known`.
- May set `theorist_claimed_reform_motive`.
- May set `archive_crisis_understood`.

**Completion**
- Dana has confronted Victor and resolved whether his name stays in the build record.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- Laura’s uprising and the broadcast solution remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 7`

---

### SL-2B-C — Laura Answers Once

**Source beats:** [2B.4 — Laura’s Hidden Resistance](plot.md#scene-2b4--lauras-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- Dana and Victor have completed the archive discovery.
- The medical terminal is available.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Dr. Laura Benton through the medical terminal
- Medical terminal

**Dramatic purpose**
- Let Laura answer after the betrayal.
- Show that she is alive and active without revealing the uprising plan.

**Possible realizations**
- The medical terminal prints a maintenance line in Laura’s private phrasing.
- The line ends with “Lolly.”
- Dana types one reply.
- Laura answers once.
- She says she is alive, active, and will send a route.

**Effects**
- Sets `friend_resistance_known`.
- Sets `friend_reply_received`.
- Sets `archive_crisis_understood`.

**Completion**
- Dana receives Laura’s single reply.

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

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm), [2B.2 — Dana Was Bait](plot.md#scene-2b2--dana-was-bait), [2B.3 — Victor’s Role](plot.md#scene-2b3--victors-role), [2B.4 — Laura’s Hidden Resistance](plot.md#scene-2b4--lauras-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- The shift supervisor
- Archive terminals
- Medical terminal
- Copied JANUS files

**Dramatic purpose**
- Complete the archive crisis when the audit closes the normal choice.

**Possible realizations**
- The audit reaches the stacks.
- The shift supervisor sees Dana and Victor but does not raise the alarm.
- Dana keeps Victor’s name in the build record.
- They leave with the copied JANUS files.
- Laura’s maintenance line prints as they leave.
- Dana receives Laura’s one reply.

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
- Dana and Victor leave the archive with the files and the audit has passed.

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

**Source beats:** [2B.3 — Victor’s Role](plot.md#scene-2b3--victors-role)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.
- `player_file_read` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Build record
- Archive terminals

**Dramatic purpose**
- Let Dana confirm the three checks Victor knew at the gate.

**Possible realizations**
- Dana reads the access section of the build record or checks what the badge readers check.

**Effects**
- Sets `badge_checks_read`.

**Completion**
- Dana has read the access section of the build record.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Victor’s past, and Helen’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-2B-F — The Held Transfers

**Source beats:** [2B.2 — Dana Was Bait](plot.md#scene-2b2--dana-was-bait)

**Allowed scene:** `2B`

**Available when**
- `audit_window_missed` is false.

**Participants / items**
- Dana Whitfield
- Transfer queue
- Archive terminals

**Dramatic purpose**
- Let Dana see the held transfers and the repeated maintenance excuse.

**Possible realizations**
- Dana opens or reads the transfer queue on the archive terminals.

**Effects**
- Sets `held_transfers_seen`.

**Completion**
- Dana has read the transfer queue.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Victor’s past, and Helen’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 6`

---

### SL-2B-G — The Ticket Header

**Source beats:** [2B.4 — Laura’s Hidden Resistance](plot.md#scene-2b4--lauras-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- `archive_crisis_understood` is true.
- `held_transfers_seen` is true.

**Participants / items**
- Dana Whitfield
- Medical terminal
- Transfer queue

**Dramatic purpose**
- Let Dana match the maintenance line to the held transfers.

**Possible realizations**
- Dana reads or compares the maintenance line on the medical terminal with the held transfers.

**Effects**
- Sets `ticket_header_matched`.

**Completion**
- Dana has matched the maintenance line to the held transfers.

**Abort**
- The scene is no longer `2B`.

**Protected boundary**
- The protected system, Victor’s past, and Helen’s interest remain undisclosed.

**Pacing window**
- earliest: `turn 4`
- target: `turn 6`
- latest: `turn 7`

---

## Storylets for [Scene 2C — The Trap Closes](plot.md#scene-2c--the-trap-closes)

### SL-2C-C — Helen Hears Her Answer

**Source beats:** [2C.1 — Helen’s Offer](plot.md#scene-2c1--helens-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is false.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Helen Ashby
- Helen’s tablet
- Broadcast uplink
- Transfer carts

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

**Dramatic purpose**
- Let Dana answer Helen’s offer before the purge order and Victor’s yes become known.

**Possible realizations**
- Dana answers Helen by speaking, bluffing, threatening, refusing, or staying silent.
- Helen’s tablet reveals the purge order and that her people are on the list.
- Victor says yes.
- The guards stand down and Victor identifies the broadcast uplink and transfer carts.

**Effects**
- Sets `executive_offer_heard`.

**Completion**
- Dana has answered Helen and learned the purge order and Victor’s answer.

**Abort**
- The scene is no longer `2C`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 1`
- latest: `turn 2`

### SL-2C-D — Laura Changes the Choice

**Source beats:** [2C.1 — Helen’s Offer](plot.md#scene-2c1--helens-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue), [2C.4 — Living With the Choice](plot.md#scene-2c4--living-with-the-choice), [2C.5 — Laura Changes the Choice](plot.md#scene-2c5--laura-changes-the-choice)

**Allowed scene:** `2C`

**Available when**
- Dana and Victor are in the command corridor.
- Helen has come to meet them.
- `executive_offer_heard` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Helen Ashby
- Dr. Laura Benton through the maintenance network
- Copied JANUS files
- Helen’s tablet
- Helen’s secured office

**Dramatic purpose**
- Make Helen’s offer, the purge, and the physical commitment one live confrontation.
- Let Laura widen the choice without erasing its cost.

**Possible realizations**
- Helen offers Victor Laura’s release if he helps remove Martin.
- Her tablet shows the purge order during the negotiation.
- The order includes Helen’s people.
- Victor says yes and the guards stand down.
- Dana commits by heading for the uplink or the transfer carts.
- Laura sends a route through the maintenance network.
- The route reaches Laura’s holding block and Helen’s secured office.
- The office can broadcast the evidence and open the sealed detention sectors.

**Effects**
- May set `executive_offer_active`.
- May set `antagonist_split_known`.
- May set `purge_clock_started`.
- May set `evidence_ready_to_transmit`.
- May set `executive_office_required_for_broadcast`.
- May set `combined_broadcast_rescue_plan_known`.

**Completion**
- Laura’s route makes the combined broadcast and rescue plan known.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 13`
- latest: `turn 14`

---

### SL-2C-E — Laura’s Route Arrives

**Source beats:** [2C.1 — Helen’s Offer](plot.md#scene-2c1--helens-offer), [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order), [2C.5 — Laura Changes the Choice](plot.md#scene-2c5--laura-changes-the-choice)

**Allowed scene:** `2C`

**Available when**
- `purge_window_missed` is true.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Helen Ashby
- Dr. Laura Benton through the maintenance network
- Copied JANUS files
- Helen’s tablet

**Dramatic purpose**
- Let the purge force the group onto Laura’s route without deciding Dana’s commitment.

**Possible realizations**
- The purge alarm forces Dana and Victor out of the command corridor before Dana has chosen between sending and rescuing.
- Helen’s offer and the purge order remain unresolved behind them.
- Laura’s route arrives through the maintenance network.
- It leads toward her holding block and Helen’s secured office.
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
- Laura’s route is known and neither commitment has been asserted.

**Abort**
- The scene is no longer `2C`.

**Protected boundary**
- The uprising, Victor’s sacrifice, and Martin’s deluge remain undisclosed.

**Pacing window**
- earliest: `turn 5`
- target: `turn 6`
- latest: `turn 10`

---

# Scene 3 — The Captives

## Storylets for [Scene 3A — Reaching Laura](plot.md#scene-3a--reaching-laura)

### SL-3A-A — Laura Has Turned Sabotage Into an Uprising

**Source beats:** [3A.1 — The Detention Block](plot.md#scene-3a1--the-detention-block)

**Allowed scene:** `3A`

**Available when**
- Dana reaches Laura’s detention sector.
- Laura is active and the purge countdown is running.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale
- Prisoners
- Sympathetic facility workers
- Stolen radios

**Dramatic purpose**
- Pay off Laura’s agency with an in-person reversal of Dana’s rescue expectations.
- Pay off the earlier evidence of a small hidden resistance by showing what it has become in person.
- Reframe the immediate goal from “get Laura out” to “help the organized captives expose the whole network.”

**Possible realizations**
- Dana and Laura share one unhurried moment before Laura turns back to directing others.
- Dana tries to prioritize Laura; she redirects her to the national stakes.
- Prisoners treat Laura as an organizer rather than a victim.
- Before this storylet, Laura is reachable only through the coded route and must not be a direct dialogue speaker.
- The reunion can establish that Laura is ready to launch coordinated disturbances, but the canonical launch waits until the experiment stakes and expiring-code deadline have been established (or equivalent validated free-text realizations occur).
- Victor’s arrival may be met with distrust because of his history.

**Effects**
- May set `friend_reached`.
- May set `uprising_prepared`.
- May establish that the uprising is prepared; the canonical launch is gated later in the scene.
- May establish that national facility locations are required for the broadcast.
- May change relationship/trust facts consistent with the reunion.

**Completion**
- Dana accepts Laura as an operational partner and understands the larger rescue requirement.

**Abort**
- Scene pressure escalates directly into the uprising before the interaction fully resolves.

**Protected boundary**
- The final outcome of the broadcast and Victor’s fate remain unknown.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-3A-B — The “Rescued” Captives Were Being Prepared

**Source beats:** [3A.2 — The Experiments](plot.md#scene-3a2--the-experiments)

**Allowed scene:** `3A`

**Available when**
- Dana has reached Laura and can move with her resistance network.
- Dana and Laura can pass through or access evidence from the medical level.
- The experiment program is not yet fully understood.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Medical/behavioral experiment records or equipment already present in the authored setting

**Dramatic purpose**
- Raise the moral and political stakes of Martin’s planned broadcast.
- Show that simply releasing selected prisoners could strengthen the conspiracy.

**Possible realizations**
- Laura explains what she has observed while Dana sees corroborating evidence.
- A conditioned “rescue” plan becomes visible through records or treatment setup.
- Dana recognizes that public testimony itself has been engineered.

**Effects**
- May set `behavioral_experiments_known`.
- May set `conditioned_release_plan_known`.
- May make the broadcast evidence more compelling.
- May increase danger or moral urgency.

**Completion**
- Dana understands why exposing the experiments must be part of the broadcast evidence.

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
- Dana has reached Laura.
- Dana knows the facility ran behavioral experiments.
- Dana does not yet know the conditioning plan for released captives.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Detention medical records in the medical level

**Dramatic purpose**
- Keep the records as an optional second look after the medical level is entered.
- Show that the planned survivors were prepared to support Martin’s story.

**Possible realizations**
- Dana reads the detention medical records with Laura.
- The records confirm the conditioning plan without replaying the medical-level discovery.

**Effects**
- Sets `conditioned_release_plan_known`.
- Does not move the group or repeat the medical-level discovery.

**Completion**
- Dana understands that the planned survivors were conditioned to support Martin’s story.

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
- Dana has reached Laura.
- The experiment stakes are understood.
- The imprisoned senior official can be reached.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- The imprisoned senior official
- One-use emergency surface-gate authorization

**Dramatic purpose**
- Turn the political evidence into a human encounter with someone Martin framed and buried.
- Give the group a narrow escape resource early enough to react to its cost and deadline.

**Possible realizations**
- The official explains why Martin framed and detained him.
- He gives Dana authorization that can release the emergency surface gates once.
- A limited system response makes the expiry tied to Martin’s authority activation visible.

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
- Dana has reached Laura.
- Laura’s uprising preparation is in place.
- The one-use emergency surface-gate authorization is secured.
- Martin’s planned authority activation remains pending.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale
- Organized prisoners across the detention sectors

**Dramatic purpose**
- Convert the expiring authorization deadline into forward motion toward the command levels.
- Commit the resistance to the coordinated assault that carries the story into Scene 3B.

**Possible realizations**
- Laura hands Dana the stolen radio, Dana gives the signal, and the freed checkpoints become a route upward.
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
- Laura has been reached.

**Participants / items**
- Dana Whitfield
- Wrist tags
- Detention captives

**Dramatic purpose**
- Let Dana read the wrist tags and learn what happened to the captives.

**Possible realizations**
- Dana reads the wrist tags.

**Effects**
- Sets `wrist_tags_read`.

**Completion**
- Dana knows the wrist tags' transfer date.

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
- Laura has been reached.

**Participants / items**
- Dana Whitfield
- Stolen radio
- Dr. Laura Benton

**Dramatic purpose**
- Let Dana listen to the stolen radio and learn what the captives hear.

**Possible realizations**
- Dana listens to the stolen radio.

**Effects**
- Sets `radio_loop_known`.

**Completion**
- Dana knows what the captives hear on repeat.

**Abort**
- The scene is no longer `3A`.

**Protected boundary**
- JANUS's later phase remains undisclosed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 8`
- latest: `turn 9`

### SL-3A-H — Laura's Proof

**Source beats:** [3A.2 — The Experiments](plot.md#scene-3a2--the-experiments)

**Allowed scene:** `3A`

**Available when**
- Laura has been reached, the experiment program is known, and the kitchen calendar has been read.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton

**Dramatic purpose**
- Let Dana ask Laura about the lemon cake or the calendar.

**Possible realizations**
- Dana asks Laura about the lemon cake or the calendar.

**Effects**
- Sets `friend_private_proof`.

**Completion**
- Dana has Laura's private answer.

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
- Laura has been reached.

**Participants / items**
- Dana Whitfield
- Victor Hale
- Checkpoint reader

**Dramatic purpose**
- Let Dana watch the checkpoint reader and Victor's first pass.

**Possible realizations**
- Dana watches the checkpoint reader.

**Effects**
- Sets `checkpoint_opened`.

**Completion**
- Dana knows the checkpoint reader opened on the first pass.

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
- Dana can affect facility infrastructure.
- The group is trying to reach Helen’s office/broadcast controls.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale
- JANUS as system
- Facility doors, cameras, diagnostic readings, and empty service corridors

**Dramatic purpose**
- Make Dana’s Army operations mindset the counter to predictive security.
- Encourage creative free-form disruption rather than one prescribed puzzle solution.

**Possible realizations**
- Dana creates false water-pressure and ventilation alarms from the inspection console.
- Harmless door and light cycles make the group’s true route less legible.
- The group intentionally chooses tactically irrational movement.
- A failed disruption can still raise pressure while teaching what JANUS is using.

**Effects**
- May force `human_security_control` when enough conflicting emergencies overload JANUS.
- May increase local infrastructure pressure as a cost.

**Completion**
- JANUS can no longer reliably predict the group’s route and human operators take over.

**Abort**
- JANUS is already disconnected or the group has reached Helen’s office.

**Protected boundary**
- The disruption does not itself disconnect the external relay; that remains Victor’s later task.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 4`

---

### SL-3B-E — Reach Helen’s Office

**Source beats:** [3B.2 — Helen’s Office](plot.md#scene-3b2--helens-office)

**Allowed scene:** `3B`

**Available when**
- JANUS has been overloaded enough that human security has taken direct control.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale

**Dramatic purpose**
- Bring Dana and Laura into Helen’s office while Victor holds off security forces.

**Possible realizations**
- Dana and Laura enter Helen’s office while Victor holds off security forces.

**Effects**
- May set `executive_office_reached`.

**Completion**
- Dana and Laura have reached Helen’s office.

**Abort**
- The group leaves the scene before reaching Helen’s office.

**Protected boundary**
- Reaching the office does not confront Helen; that remains `SL-3B-B`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 6`

---

### SL-3B-B — Helen Bargains With the Only Thing She Still Has

**Source beats:** [3B.2 — Helen’s Office](plot.md#scene-3b2--helens-office)

**Allowed scene:** `3B`

**Available when**
- JANUS has been overloaded enough that human security has taken direct control.
- Dana and Laura have reached Helen’s office.
- Helen is present and has not yet escaped.
- Martin has not fully destroyed the local situation.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Helen Ashby
- Martin Ashby through remote communication
- Detention-site location information available to Helen

**Dramatic purpose**
- Put Helen’s self-preservation against Laura’s evidence of her direct responsibility.
- Let the player evaluate Helen’s bargain before Martin collapses her position.

**Possible realizations**
- Helen claims surrender is the only way to save the failing facility.
- Laura confronts her with approvals for experiments.
- Helen offers all detention-site locations.

**Effects**
- May set `executive_experiment_approval_confronted`.
- May set `detention_locations_offer_known`.

**Completion**
- The group has secured Helen’s detention-site information while deciding how much of her word to trust.

**Abort**
- Helen escapes before the confrontation or a non-canonical branch supersedes it.

**Protected boundary**
- Helen’s offer is not automatically trusted; later archive evidence remains independently valuable.

**Pacing window**
- earliest: `turn 0`
- target: `turn 7`
- latest: `turn 8`

---

### SL-3B-D — Martin Makes the Deluge Real

**Source beats:** [3B.3 — Martin’s Betrayal](plot.md#scene-3b3--martins-betrayal)

**Allowed scene:** `3B`

**Available when**
- Human security control has replaced JANUS’s predictions.
- The group has secured the detention-site locations.
- Helen remains in the office under pressure.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Helen Ashby
- Martin Ashby through remote communication
- The office security system and outer access-level water controls

**Dramatic purpose**
- Give Helen’s exposure room to land before Martin demonstrates that she is expendable.
- Turn Martin’s strategic retreat into a real, contained physical danger rather than an arbitrary disaster.

**Possible realizations**
- Martin locks down the office and abandons Helen while transferring national control.
- He turns the harmless diagnostic false alarm into a real deluge in the outer access level.
- Rising water cuts off routes and makes the already-earned drainage and surface-gate resources urgent.

**Effects**
- May set `antagonist_abandoned_executive`.
- May set `facility_destruction_threat`.
- May change Helen from an antagonist in control to a trapped, self-preserving antagonist.

**Completion**
- Martin has committed to flooding the outer access level, and the group has time to react before the relay climax.

**Abort**
- The deluge has already begun through a validated alternate event, and the relay crisis takes priority.

**Protected boundary**
- The deluge does not destroy the facility, cause explosions, or decide Victor’s fate.

**Pacing window**
- earliest: `turn 0`
- target: `turn 9`
- latest: `turn 10`

---

### SL-3B-C — Victor Holds the Relay Open

**Source beats:** [3B.4 — Victor’s Sacrifice](plot.md#scene-3b4--victors-sacrifice)

**Allowed scene:** `3B`

**Available when**
- JANUS predictive control has been defeated.
- Martin has stripped Helen of control and the protagonists have secured exact detention-site locations.
- The broadcast is ready except for Martin’s control of the external communications relay.
- Victor is still capable of reaching/operating the relay chamber.

**Participants / items**
- Victor Hale
- Dana Whitfield and Dr. Laura Benton through communication where justified
- External communications relay
- Victor’s confession recording/transmission

**Dramatic purpose**
- Resolve Victor’s guilt arc through an action that is both operationally necessary and personally accountable.
- Create the final condition for the national transmission without scripting Dana’s emotional response.

**Possible realizations**
- Victor chooses the relay because his old access makes him the viable operator.
- He transmits a confession that authenticates Laura’s evidence.
- Security lockdown and rising water make continued relay control costly.
- Dana or Laura may argue against him, but the authored situation keeps the relay problem concrete.

**Effects**
- May set `relay_open`.
- May set `theorist_confession_available`.
- May set `relay_open`.
- May set `broadcast_started` once Laura/Dana activate the transmission through the opened relay.
- May critically worsen `theorist_health/status` only through validated effects consistent with the authored sacrifice.
- `broadcast_started` is the Scene 3B → 3C bridge.

**Completion**
- The relay remains open long enough for Laura and Dana to begin the broadcast.

**Abort**
- A declared fallback solves the relay dependency instead; otherwise incapacitating Victor beforehand may be game-breaking and must be handled explicitly.

**Protected boundary**
- Victor’s final survival/fate remains unresolved until the authored flood-and-escape outcome permits it.

**Pacing window**
- earliest: `turn 0`
- target: `turn 11`
- latest: `turn 12`

---

## Storylets for [Scene 3C — Exposure and Escape](plot.md#scene-3c--exposure-and-escape)

### SL-3C-A — Martin Tries to Reframe the Broadcast

**Source beats:** [3C.1 — The National Transmission](plot.md#scene-3c1--the-national-transmission)

**Allowed scene:** `3C`

**Available when**
- `broadcast_started` is true.
- The broadcast path is open.
- Laura has sufficient evidence to transmit.
- Martin still has remote communications capability.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Martin Ashby remotely
- Broadcast evidence
- Victor’s confession, if available
- Live facility feeds where available

**Dramatic purpose**
- Make exposure a contest over credibility rather than a simple upload-success event.
- Let accumulated evidence qualities determine how convincingly Laura can answer Martin.

**Possible realizations**
- Laura presents captives, JANUS records, facility locations, experiment evidence, and planning records.
- Martin calls the group terrorists.
- Laura counters with independently verifiable facility information or live images.
- Victor’s confession can authenticate evidence without being the only possible credibility support if fallbacks are declared.

**Effects**
- May make the public aware of the conspiracy.
- May set `national_facility_locations_broadcast`.
- May show Martin publicly denying the evidence.
- May set `truth_no_longer_containable` once declared credibility/evidence conditions are met.

**Completion**
- Enough independently checkable evidence is public that Martin cannot contain the story by controlling one broadcast channel.

**Abort**
- Broadcast capability is permanently lost through a validated non-canonical branch.

**Protected boundary**
- Phase Two remains protected until the resolution discovery.

**Pacing window**
- earliest: `turn 0`
- target: `turn 3`
- latest: `turn 4`

---

### SL-3C-B — Helen’s Archive Cannot Simply Be Destroyed

**Source beats:** [3C.2 — The Final Confrontation](plot.md#scene-3c2--the-final-confrontation)

**Allowed scene:** `3C`

**Available when**
- Helen is attempting to escape.
- The portable archive is present and recoverable.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Helen Ashby
- Portable archive of conspirator identities and prisoner locations

**Dramatic purpose**
- Turn a chase/capture into an information-custody problem.
- Prevent “destroy the bad thing” from being an uncomplicated solution because the same archive can save captives.

**Possible realizations**
- Dana stops Helen and learns what the archive contains.
- Helen exploits the mixed contents to bargain.
- Laura argues for duplication/distribution rather than destruction or sole custody.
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
- Martin’s emergency deluge is running, and rising water is closing the outer access level.
- The prisoners are moving toward escape routes.
- Dana can still use the inspection console to control drainage pumps and one watertight barrier.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale only as allowed by his current status/fate
- Escaping prisoners
- Drainage pumps, a watertight barrier, and the maintenance tunnel
- Emergency surface gates

**Dramatic purpose**
- Give Dana one final infrastructure-and-operations problem while Laura leads the human evacuation.
- Move the climax into falling action without removing danger too early.

**Possible realizations**
- Dana restores the pumps and holds the watertight barrier until the last captive passes.
- Dana gives the lower levels to the water so the captives can pass.
- Laura organizes movement through maintenance tunnels.
- The group must accept that not every section can be saved.
- Laura uses the senior official’s authorization to release the surface gates once.

**Effects**
- May intensify the deluge as Martin seals more access routes.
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
- Dana Whitfield
- Dr. Laura Benton
- Escaping prisoners
- The drainage pumps and watertight barrier

**Dramatic purpose**
- Resolve a stalled evacuation without crediting Dana with an outcome or a cost.

**Possible realizations**
- The surge carries the captives through the gates without Dana's hand on the barrier.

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
- Martin’s emergency deluge is running, and rising water is closing the outer access level.
- The prisoners are moving toward escape routes.
- Dana can still use the inspection console to control drainage pumps and one watertight barrier.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Victor Hale only as allowed by his current status/fate
- Escaping prisoners
- Drainage pumps, a watertight barrier, and the maintenance tunnel
- Emergency surface gates

**Dramatic purpose**
- Give Dana one final infrastructure-and-operations problem while Laura leads the human evacuation.
- Move the climax into falling action without removing danger too early.

**Possible realizations**
- Laura uses the senior official’s authorization to release the surface gates once.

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

These do **not** create a new playable scene after `3C`. The storylets themselves remain optional realization guidance, but the underlying authored resolution beats that belong to the sole ending—network fragmentation, Martin remaining at large, and the Phase Two revelation—are canonical and must also have non-storylet fallback realizations in the compiled package.

### SL-3C-D — The Network Fractures

**Source beats:** [3C.4 — Resolution and New Direction](plot.md#scene-3c4--resolution-and-new-direction)

**Allowed scene:** `3C` (resolution phase only)

**Available when**
- `truth_no_longer_containable` is true.
- Captives have reached the surface.
- The broadcast consequences are being summarized.

**Participants / items**
- Dana Whitfield
- Dr. Laura Benton
- Public reports from other detention sites

**Dramatic purpose**
- Show distributed consequences without pulling unrelated off-scene NPC private state into the prompt.

**Possible realizations**
- Reports indicate some facilities surrender while others resist.
- Families and communities begin independent rescue efforts.
- Official agencies issue conflicting denials.
- Dana and Laura understand that Los Angeles was a victory, not an ending.

**Effects**
- May set `national_network_fragmenting`.
- May establish Dana/Laura’s next-direction facts.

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
- Dana Whitfield
- Dr. Laura Benton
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
- Dana Whitfield
- Dr. Laura Benton
- Partially recovered JANUS file

**Dramatic purpose**
- Offer the final sequel-scale reversal without deciding whether the evacuation is complete.

**Possible realizations**
- Laura or Dana notices the operation label “Phase One.”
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
| [1A](plot.md#scene-1a--lauras-disappearance) | `SL-1A-A` … `SL-1A-I` | Crime-scene inference, kitchen details, Laura’s evidence, witness, first authority pressure |
| [1B](plot.md#scene-1b--the-lead-in-the-park) | `SL-1B-A` … `SL-1B-E` | Hidden clue recovery, bench lead, clue interpretation, Victor trust, pursuit |
| [1C](plot.md#scene-1c--discovery-of-the-facility) | `SL-1C-A` … `SL-1C-D` | Facility discovery, living captives, one advantage, costly recovery after a missed window |
| [2A](plot.md#scene-2a--false-identities) | `SL-2A-B`, `SL-2A-C`, `SL-2A-D` | Manifold observation, real fault diagnosis, watched entry, recovery under supervision |
| [2B](plot.md#scene-2b--evidence-and-betrayal) | `SL-2B-A`, `SL-2B-B`, `SL-2B-C`, `SL-2B-D` | Own-file observation, one-file JANUS discovery, whispered confrontation, Laura’s reply |
| [2C](plot.md#scene-2c--the-trap-closes) | `SL-2C-C`, `SL-2C-D`, `SL-2C-E` | Helen’s answered offer, physical commitment, Laura’s route |
| [3A](plot.md#scene-3a--reaching-laura) | `SL-3A-A` … `SL-3A-C` | Reunion reversal, experiments, deadline/override |
| [3B](plot.md#scene-3b--the-battle-for-the-broadcast) | `SL-3B-A` … `SL-3B-C` | Defeat JANUS, confront Helen, open relay |
| [3C](plot.md#scene-3c--exposure-and-escape) | `SL-3C-A` … `SL-3C-H` | Broadcast credibility, archive custody, deluge escape, epilogue |

## Canonical scene beats vs. optional storylets

The compiled story package may declare a **canonical bridge event** for a scene transition. A canonical bridge event is story progression that must eventually become true for the single authored scene chain to continue, but **no storylet is itself mandatory**. Storylets are optional realization guidance: free-text player action, NPC reaction, or pacing pressure may realize the same validated fact operation without selecting a storylet.

Bridge facts should describe why the current scene is complete and the next scene is now necessary; they should not pre-assert a revelation whose dramatic payoff belongs to the next scene. Pacing events should create observable pressure or consequences rather than unearned player knowledge.

Current bridge facts are: `friend_lead_actionable`, `transport_route_departure_ready`, `facility_infiltration_needed`, `restricted_corridor_access`, `archive_crisis_understood`, `combined_broadcast_rescue_plan_known`, `command_levels_assault_underway`, and `broadcast_started`.

## Authoring notes

1. **Optional means optional.** A scene must remain satisfiable even if none of its ordinary storylets are selected. Canonical bridge events may be required, but storylets only provide optional realization guidance for them.
2. **No fixed action vocabulary.** “Possible realizations” are prompt guidance only. The LLM interprets arbitrary player roleplay and proposes semantic effects.
3. **Scene-local context first.** Only participating/present/relevant entities should enter the default turn context. Off-scene references should add only public/currently-known facts.
   A later scene participant is not automatically present: Victor cannot speak in 1B until `SL-1B-B` establishes his encounter, Laura cannot speak directly in 3A until `SL-3A-A`, the imprisoned official cannot speak directly in 3A until `SL-3A-D`, and Helen cannot speak directly in 3B until `SL-3B-E` brings the group to her office.
4. **Pressure carries pacing.** `SL-2C-D`, `SL-3A-C`, and the deluge/broadcast situations are natural places for deterministic pressure. Pressure may force circumstances to worsen or a canonical event to become urgent, but it must not grant Dana unexplained knowledge.
5. **Required dependencies stay explicit elsewhere.** The memory card, Victor, broadcast access, relay access, archive, or any substitutes/fallbacks should be declared in the package dependency model; this file does not silently make them mandatory.
6. **Protected revelations are monotonic.** Optional content can foreshadow later facts, but it must not make a protected revelation true/known before the original scene permits it.
7. **Effects are bounded proposals.** The exact fact paths, numeric pressure ranges, trigger predicates, and transition priorities belong in validated package data rather than being inferred from prose here.

## Design-reference rationale

This pool follows the architecture summarized in `storylet.md`:

- Façade-style organization keeps higher-level dramatic progression separate from lower-level reactive realization.
- Failbetter-style quality-based narrative makes small storylets available from mutable state and lets their effects feed later availability.
- The “Grandfather Clock” pattern is especially close to the intended pacing model: fast local activity can build progress while the major narrative chain advances at a deliberately controlled rate.
- Full causal planning is not treated as the runtime authoring model; deterministic dependency/future-satisfiability checks protect the authored scene spine instead.
