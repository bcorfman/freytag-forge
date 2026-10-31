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
- May increase `josephine_abduction_suspicion`.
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
- May set `card_challenged` and `claire_marked_by_patrol` when an officer sees Claire take the card.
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

### SL-1A-F — The Drawer Points to the Gap

**Source beats:** [1A.1 — Josephine Is Gone](plot.md#scene-1a1--josephine-is-gone)

**Allowed scene:** `1A`

**Available when**
- Claire does not yet have Josephine's memory card.

**Participants / items**
- Claire Donovan
- Josephine's workstation drawer carved CJD
- Hidden memory card

**Dramatic purpose**
- Give opening the drawer or examining the initials a short authored reply.
- Point Claire back toward the thin gap without recovering the memory card.

**Possible realizations**
- Claire pulls or opens the drawer and notices the thin gap beneath its lower edge.
- Claire examines the carved initials and notices the thin gap beneath the drawer.

**Effects**
- Sets `drawer_gap_pointed_out`.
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
- May set `josephine_lead_actionable` once Claire has a concrete lead she can follow away from the house.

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
- Sets `josephine_lead_actionable` once Claire has a concrete lead she can follow away from the house.
- May set `josephine_abduction_suspicion`.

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
- earliest: `turn 4`
- target: `turn 6`
- latest: `turn 7`

---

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
- May set `daniel_face_known`.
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
- May change `trust_daniel` within an early bounded range.
- May set `daniel_identified`.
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
- Daniel uses specialized codes only after ordinary access fails.
- Claire notices how practiced Daniel is with the system.
- Daniel minimizes the significance of his access.
- The escape succeeds but the player can press him afterward.

**Effects**
- May increase immediate danger.
- May leave Daniel more suspicious.
- May set `daniel_retains_system_access`.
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
- May set `josephine_possible_sighting` without confirming Josephine's location.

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
- The route outcome establishes `service_level_access_known`, `evidence_gap_processing_numbers`, `facility_infiltration_needed`, and `trust_daniel`.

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

# Scene 2 — The Infiltration

## Storylets for [Scene 2A — False Identities](plot.md#scene-2a--false-identities)

### SL-2A-A — Daniel Prepared for This Years Ago

**Source beats:** [2A.1 — Daniel’s Hideout](plot.md#scene-2a1--daniels-hideout)

**Allowed scene:** `2A`

**Available when**
- Claire is inside Daniel’s communications-center hideout.
- Daniel’s history remains only partially trusted.

**Participants / items**
- Claire Donovan
- Daniel Voss, a former software developer now living as an isolated conspiracy researcher estranged from his family
- Servers and salvaged hardware
- Emergency supplies
- Continuity Initiative files

**Dramatic purpose**
- Deepen the contradiction around Daniel: preparedness can read as foresight, obsession, guilt, or all three.
- Support free-form questioning without prematurely resolving his history.

**Possible realizations**
- Claire examines how long Daniel has tracked the Initiative.
- Daniel describes being discredited after trying to expose it.
- Claire notices leaked code, internal documents, and old software/security contacts that imply retained technical capability.
- The player may accept the explanation provisionally or become more suspicious.

**Effects**
- May change `trust_daniel`.
- May leave Daniel more suspicious.
- May set `daniel_prepared_before_event`.
- May provide historical context for the Continuity Initiative.

**Completion**
- The hideout has yielded enough context to support planning the infiltration.

**Abort**
- The group leaves for the facility.

**Protected boundary**
- Daniel’s direct work on JANUS remains protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-2A-B — Build the Cover Around a Real Systems Fault

**Source beats:** [2A.2 — The Infiltration Plan](plot.md#scene-2a2--the-infiltration-plan)

**Allowed scene:** `2A`

**Available when**
- Claire and Daniel have concluded that deliberate deeper infiltration is necessary.
- Claire and Daniel are preparing entry.
- The cooling-water and ventilation weakness is known or discoverable from authored facility information.

**Participants / items**
- Claire Donovan
- Daniel Voss
- False credentials
- Facility cooling-water and ventilation information

**Dramatic purpose**
- Make the infiltration cover depend on Claire’s authentic Army infrastructure and operations background rather than pure deception.
- Give the LLM room to improvise a technically plausible cover story while preserving the authored objective set.

**Possible realizations**
- Claire identifies which infrastructure concern would justify an unscheduled inspection.
- Daniel shapes that into credential/cover material.
- They discuss how much truth to include in the lie.
- Preparation can improve confidence without guaranteeing entry.

**Effects**
- May set `false_identities_ready`.
- May establish a cooling-water/ventilation inspection cover.
- May improve infiltration preparedness.
- May reduce initial entry pressure.

**Completion**
- A plausible inspection identity and objective are ready.

**Abort**
- The infiltration has already begun.

**Protected boundary**
- Does not grant knowledge of later archive discoveries or Diana’s surveillance decision.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 6`

---

### SL-2A-E — Reach the Facility

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility)

**Allowed scene:** `2A`

**Available when**
- Claire and Daniel have their false identities ready.

**Participants / items**
- Claire Donovan
- Daniel Voss

**Dramatic purpose**
- Take Claire and Daniel from the hideout to the facility, where their identities survive the initial checks.

**Possible realizations**
- Claire and Daniel pass through several layers of security, and their identities survive the initial checks.

**Effects**
- May set `facility_perimeter_reached`.

**Completion**
- Claire and Daniel are at the facility perimeter, past the initial identity checks.

**Abort**
- The pair leaves the scene before reaching the facility.

**Protected boundary**
- Reaching the facility does not face the supervisor; that remains `SL-2A-C`.

**Pacing window**
- earliest: `turn 0`
- target: `turn 7`
- latest: `turn 8`

---

### SL-2A-C — The Supervisor Needs a Reason

**Source beats:** [2A.3 — Entering the Facility](plot.md#scene-2a3--entering-the-facility), [2A.4 — The First Complication](plot.md#scene-2a4--the-first-complication)

**Allowed scene:** `2A`

**Available when**
- The false inspection identities/cover are ready.
- Claire and Daniel are passing facility security.
- Their credentials have survived initial checks.
- The unscheduled nature of the inspection is being questioned.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Facility supervisor
- False credentials

**Dramatic purpose**
- Give Claire a social/technical obstacle that can be realized through free-form roleplay.
- Preserve dramatic irony: entry can succeed even as Diana quietly becomes aware of Daniel.

**Possible realizations**
- Claire explains the cooling-water fault in her own words.
- Daniel stays quiet to avoid drawing recognition.
- Overexplaining may raise suspicion while still succeeding.
- The supervisor grants restricted-infrastructure access reluctantly.
- Their temporary credentials open the corridor diagnostic console, giving Claire limited access to report faults and cycle noncritical doors or lights.

**Effects**
- May set `restricted_corridor_access`.
- May change how suspicious the facility is of the pair.
- May set `diana_observing_infiltrators` through a pacing/event effect once facial recognition occurs.
- `restricted_corridor_access` is the outgoing scene bridge once the protagonists have moved beyond the outer security layer.

**Completion**
- Claire and Daniel have moved beyond the main public/security entry layer.

**Abort**
- The cover is fully blown and an alternate declared transition supersedes it.

**Protected boundary**
- Claire and Daniel do not learn that Diana is observing them merely because the state flag exists.

**Pacing window**
- earliest: `turn 0`
- target: `turn 9`
- latest: `turn 10`

---

## Storylets for [Scene 2B — Evidence and Betrayal](plot.md#scene-2b--evidence-and-betrayal)

### SL-2B-A — JANUS Classified Everyone

**Source beats:** [2B.1 — The Selection Algorithm](plot.md#scene-2b1--the-selection-algorithm)

**Allowed scene:** `2B`

**Available when**
- Claire can access the records archive.
- JANUS has not yet been understood.

**Participants / items**
- Claire Donovan
- Daniel Voss
- JANUS records

**Dramatic purpose**
- Reveal the selection system through concrete classifications rather than an exposition dump.
- Connect national-scale data collection directly to Josephine and Claire.

**Possible realizations**
- Claire searches Josephine’s record first.
- She notices the categories used to predict resistance, influence, vulnerability, and leverage.
- Her own record reveals that being left behind was itself a decision.
- Daniel’s reaction can become part of the evidence.

**Effects**
- May set `janus_known`.
- May set `josephine_selected_for_resistance_influence`.
- May set `claire_deliberately_left_behind`.
- May sharply intensify the betrayal.

**Completion**
- Claire understands JANUS as the selection mechanism and recognizes that her own path was modeled.

**Abort**
- Archive access ends before enough material is recovered; another declared source may serve as fallback if the package defines one.

**Protected boundary**
- The exact reason Preston expected Claire to expose Daniel may emerge only as supported by the authored records; no new hidden motives are invented.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-2B-B — Daniel’s Name Is in the Build Records

**Source beats:** [2B.2 — Claire Was Bait](plot.md#scene-2b2--claire-was-bait), [2B.3 — Daniel’s Role](plot.md#scene-2b3--daniels-role)

**Allowed scene:** `2B`

**Available when**
- JANUS has been credibly identified in the archive evidence.
- JANUS records are accessible.
- Daniel’s development role has not yet been confronted.

**Participants / items**
- Claire Donovan
- Daniel Voss
- JANUS development records

**Dramatic purpose**
- Turn accumulated distrust into a direct character confrontation.
- Preserve ambiguity between culpability for creating the system and opposition to its later use.

**Possible realizations**
- Claire confronts Daniel immediately.
- She withholds the discovery briefly and observes Daniel first.
- Daniel admits writing AI software for JANUS to identify threats.
- Claire challenges whether Daniel is still manipulating her.
- Claire learns Preston left Josephine’s evidence accessible so she would expose Daniel’s hidden network.

**Effects**
- May set `daniel_janus_role_known`.
- May set `daniel_claimed_reform_motive`.
- May set `claire_was_bait`.
- May set `janus_evidence` when the development records are preserved/authenticated as evidence.
- May substantially change `trust_daniel`.
- May leave Daniel more or less suspicious depending on accepted interaction facts.

**Completion**
- Daniel’s original role and claimed break with Preston are explicit between him and Claire, or Claire learns Preston used her to expose Daniel’s hidden network.

**Abort**
- Daniel is absent/unavailable and the confrontation must be deferred by declared package logic.

**Protected boundary**
- Daniel’s later sacrifice/confession is not foreshadowed as guaranteed.

**Pacing window**
- earliest: `turn 0`
- target: `turn 6`
- latest: `turn 7`

---

### SL-2B-C — Josephine Is Already Sabotaging the System

**Source beats:** [2B.4 — Josephine’s Hidden Resistance](plot.md#scene-2b4--josephines-hidden-resistance)

**Allowed scene:** `2B`

**Available when**
- JANUS has been credibly identified in the archive evidence.
- Claire can inspect corrupted prisoner/maintenance records.
- Josephine’s active resistance is not yet known.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Dr. Josephine Castillo through coded records
- Corrupted prisoner files / maintenance reports

**Dramatic purpose**
- Reverse the rescue framing: Josephine is an active agent affecting the facility from inside.
- Give Claire renewed direction after the JANUS/Daniel betrayal.

**Possible realizations**
- Claire recognizes phrases Josephine used in private notes.
- A pattern of delayed transfers and altered classifications becomes visible.
- Daniel sees operational sabotage; Claire sees Josephine’s signature.
- The player may infer a small hidden resistance link without knowing its scale or whether it can launch an uprising.

**Effects**
- May set `josephine_resistance_known`.
- May renew hope.
- May set `prisoner_records_corrupted`.
- May preserve enough corrupted JANUS/prisoner material to establish `janus_evidence` while also pointing toward Josephine’s resistance.

**Completion**
- Claire knows Josephine is alive enough to act or has left recent operational evidence strongly supporting that conclusion.

**Abort**
- The records are lost and a declared alternate path must carry the same necessary transition information.

**Protected boundary**
- The exact uprising plan and broadcast solution remain protected until later scenes.

**Pacing window**
- earliest: `turn 4`
- target: `turn 7`
- latest: `turn 7`

---

## Storylets for [Scene 2C — The Trap Closes](plot.md#scene-2c--the-trap-closes)

### SL-2C-A — Diana Offers Daniel a Different Conspiracy

**Source beats:** [2C.1 — Diana’s Offer](plot.md#scene-2c1--dianas-offer)

**Allowed scene:** `2C`

**Available when**
- Diana has identified Daniel.
- Daniel remains capable of private contact.
- Claire may know of the contact only if the interaction makes that knowledge available.

**Participants / items**
- Daniel Voss
- Diana Whitlock
- Claire Donovan, only when physically/informationally justified

**Dramatic purpose**
- Show fracture inside the antagonist coalition without turning Diana into an ally.
- Pressure Daniel’s credibility after his JANUS admission.

**Possible realizations**
- Diana frames Preston as the immediate danger.
- She offers Josephine’s release in exchange for helping her seize control.
- Daniel appears to consider the offer to gain executive access.
- Claire can misread Daniel’s performance if he lacks context.

**Effects**
- May set `diana_offer_active`.
- May set `antagonist_split_known`.
- May change `trust_daniel` only if Claire has legitimate knowledge of the exchange.
- May open a route toward executive-level access.

**Completion**
- Daniel has accepted, rejected, or strategically exploited the offer enough for the scene to move on.

**Abort**
- Diana withdraws the offer or direct conflict supersedes it.

**Protected boundary**
- Diana’s later claim that she opposed killing captives is not treated as verified truth.

**Pacing window**
- earliest: `turn 0`
- target: `turn 2`
- latest: `turn 3`

---

### SL-2C-B — The Purge Clock Starts Moving

**Source beats:** [2C.2 — The Purge Order](plot.md#scene-2c2--the-purge-order)

**Allowed scene:** `2C`

**Available when**
- Preston has learned that prisoner records were corrupted.
- The purge/transfer order has become active.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Preston Whitlock through orders/broadcast preparation
- Facility records/alerts where locally available

**Dramatic purpose**
- Add deterministic time/pressure to a scene that could otherwise become leisurely.
- Make delay materially dangerous without scripting Claire’s response.

**Possible realizations**
- An internal order reveals accelerated transfers.
- Facility movement patterns suddenly change.
- Broadcast-preparation traffic exposes the deadline indirectly.
- Claire and Daniel disagree about what the remaining time permits.

**Effects**
- Starts or advances `purge_clock_started`.
- May establish that Preston's broadcast is imminent.
- May reduce safe infiltration options as pressure rises.
- May trigger scene pacing complications at declared thresholds.

**Completion**
- The pressure event remains in force until the scene transition; this storylet completes once the deadline is understood.

**Abort**
- None while the authored purge order is active, though the storylet itself does not have to be selected as a discrete encounter.

**Protected boundary**
- Does not reveal the later exact broadcast-system solution before Josephine provides it.

**Pacing window**
- earliest: `turn 0`
- target: `turn 5`
- latest: `turn 6`

---

### SL-2C-C — Evidence or Rescue

**Source beats:** [2C.3 — Evidence or Rescue](plot.md#scene-2c3--evidence-or-rescue)

**Allowed scene:** `2C`

**Available when**
- Enough evidence exists to expose the conspiracy.
- Rescue remains possible but dangerous.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Copied conspiracy evidence

**Dramatic purpose**
- Let the player inhabit the central crisis before any solution appears.
- Make every response cost something: delay helps the purge, transmission risks the captives, and rescue risks the proof.

**Possible realizations**
- Daniel argues for immediate transmission.
- Claire refuses to abandon the captives.
- Their conflict can become personal because of Daniel’s earlier guilt.
- Claire can test a partial transmission, an extraction route, or Diana’s offer without making either option safe.

**Effects**
- May set `evidence_ready_to_transmit`.

**Completion**
- Claire and Daniel understand the evidence/rescue impasse and have real proof in hand.

**Abort**
- The player causes a validated non-canonical branch that makes both available paths impossible and chooses to proceed.

**Protected boundary**
- Exact events of the uprising, Daniel’s sacrifice, Preston’s deluge, and final broadcast outcome remain protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 10`
- latest: `turn 11`

---

### SL-2C-D — Josephine Changes the Choice

**Source beats:** [2C.5 — Josephine Changes the Choice](plot.md#scene-2c5--josephine-changes-the-choice)

**Allowed scene:** `2C`

**Available when**
- The purge clock is active.
- Claire and Daniel have enough proof to transmit.
- The evidence-or-rescue conflict has been allowed to become real.

**Participants / items**
- Claire Donovan
- Daniel Voss
- Dr. Josephine Castillo through a coded maintenance message
- Copied conspiracy evidence
- The maintenance network, Josephine’s partly unsecured holding block, and Diana’s secured office

**Dramatic purpose**
- Turn the apparent binary into a third path only after the player has felt both losses.
- Give the next scene a coherent point of entry: Josephine’s route reaches her holding block, while the office remains the later manual control point.
- Raise the danger: the combined mission requires reaching Diana’s office before the purge closes the route.

**Possible realizations**
- Josephine’s message identifies a maintenance route into her partly unsecured holding block and the manual controls in Diana’s office.
- Claire traces Josephine’s code through the maintenance reports from her holding block to the broadcast controls.
- Daniel recognizes why a normal broadcast route cannot work while Preston controls JANUS.

**Effects**
- May set `diana_office_required_for_broadcast`.
- Sets `combined_broadcast_rescue_plan_known` once the group understands the combined mission.

**Completion**
- The group follows Josephine’s route into her holding block, then commits to reaching Diana’s office to broadcast the truth and open the sealed detention sectors.

**Abort**
- A validated non-canonical branch makes the combined mission impossible and the player chooses to proceed.

**Protected boundary**
- Exact events of the uprising, Daniel’s sacrifice, Preston’s deluge, and final broadcast outcome remain protected.

**Pacing window**
- earliest: `turn 0`
- target: `turn 13`
- latest: `turn 14`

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
- The reunion is interrupted by Josephine directing others.
- Claire tries to prioritize Josephine; she redirects her to the national stakes.
- Prisoners treat Josephine as an organizer rather than a victim.
- Before this storylet, Josephine is reachable only through the coded route and must not be a direct dialogue speaker.
- The reunion can establish that Josephine is ready to launch coordinated disturbances, but the canonical launch waits until the experiment stakes and expiring-code deadline have been established (or equivalent validated free-text realizations occur).
- Daniel’s arrival may be met with distrust because of his history.

**Effects**
- May set `josephine_reached`.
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
- May set `preston_framed_officials_known`.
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
- Josephine triggers coordinated disturbances and the freed checkpoints become a route upward.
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
- May set `diana_office_reached`.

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
- May set `diana_experiment_approval_confronted`.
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
- May set `preston_abandoned_diana`.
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
- May set `daniel_confession_available`.
- May set `relay_open`.
- May set `broadcast_started` once Josephine/Claire activate the transmission through the opened relay.
- May critically worsen `daniel_health/status` only through validated effects consistent with the authored sacrifice.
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
- May set `diana_captured` when the authored confrontation resolves.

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
- Claire restores power to drainage pumps and holds one barrier long enough for captives to pass.
- Josephine organizes movement through maintenance tunnels.
- The group must accept that not every section can be saved.
- Josephine uses the senior official’s authorization to release the surface gates once.

**Effects**
- May intensify the deluge as Preston seals more access routes.
- May set `evacuation_route_open`.
- May transition into resolution once escape and broadcast consequences are established.

**Completion**
- The evacuation route is open and the captives are moving through the maintenance tunnel.

**Abort**
- Ends on transition to the resolution state.

**Protected boundary**
- The final Phase Two revelation is delivered only by the authored recovered-JANUS resolution event, not by this escape storylet.

**Pacing window**
- earliest: `turn 0`
- target: `turn 11`
- latest: `turn 12`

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
- The canonical resolution has been reached.
- A partially recovered JANUS file is available through the authored resolution event.

**Participants / items**
- Claire Donovan
- Dr. Josephine Castillo
- Partially recovered JANUS file

**Dramatic purpose**
- Deliver the final sequel-scale reversal only after the main personal and national victory has landed.

**Possible realizations**
- Josephine or Claire notices the operation label “Phase One.”
- The recovered material identifies Phase Two as an effort to provoke conflict among those who remained.
- The revelation changes the meaning of the unrest already visible outside the facility.

**Effects**
- Sets `phase_one_label_known`.
- Sets `phase_two_conflict_plan_known`.
- Preserves `preston_at_large`.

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
| [1A](plot.md#scene-1a--josephines-disappearance) | `SL-1A-A` … `SL-1A-D` | Crime-scene inference, Josephine’s evidence, first authority pressure |
| [1B](plot.md#scene-1b--the-lead-in-the-park) | `SL-1B-A` … `SL-1B-E` | Hidden clue recovery, bench lead, clue interpretation, Daniel trust, pursuit |
| [1C](plot.md#scene-1c--discovery-of-the-facility) | `SL-1C-A` … `SL-1C-D` | Facility discovery, living captives, one advantage, costly recovery after a missed window |
| [2A](plot.md#scene-2a--false-identities) | `SL-2A-A` … `SL-2A-C` | Daniel context, infiltration preparation, entry complication |
| [2B](plot.md#scene-2b--evidence-and-betrayal) | `SL-2B-A` … `SL-2B-C` | JANUS, Claire-as-bait, Daniel’s role, Josephine’s resistance |
| [2C](plot.md#scene-2c--the-trap-closes) | `SL-2C-A` … `SL-2C-D` | Diana’s offer, purge pressure, lived crisis, combined mission |
| [3A](plot.md#scene-3a--reaching-josephine) | `SL-3A-A` … `SL-3A-C` | Reunion reversal, experiments, deadline/override |
| [3B](plot.md#scene-3b--the-battle-for-the-broadcast) | `SL-3B-A` … `SL-3B-C` | Defeat JANUS, confront Diana, open relay |
| [3C](plot.md#scene-3c--exposure-and-escape) | `SL-3C-A` … `SL-3C-E` | Broadcast credibility, archive custody, deluge escape, epilogue |

## Canonical scene beats vs. optional storylets

The compiled story package may declare a **canonical bridge event** for a scene transition. A canonical bridge event is story progression that must eventually become true for the single authored scene chain to continue, but **no storylet is itself mandatory**. Storylets are optional realization guidance: free-text player action, NPC reaction, or pacing pressure may realize the same validated fact operation without selecting a storylet.

Bridge facts should describe why the current scene is complete and the next scene is now necessary; they should not pre-assert a revelation whose dramatic payoff belongs to the next scene. Pacing events should create observable pressure or consequences rather than unearned player knowledge.

Current bridge facts are: `josephine_lead_actionable`, `transport_route_departure_ready`, `facility_infiltration_needed`, `restricted_corridor_access`, `archive_crisis_understood`, `combined_broadcast_rescue_plan_known`, `command_levels_assault_underway`, and `broadcast_started`.

## Authoring notes

1. **Optional means optional.** A scene must remain satisfiable even if none of its ordinary storylets are selected. Canonical bridge events may be required, but storylets only provide optional realization guidance for them.
2. **No fixed action vocabulary.** “Possible realizations” are prompt guidance only. The LLM interprets arbitrary player roleplay and proposes semantic effects.
3. **Scene-local context first.** Only participating/present/relevant entities should enter the default turn context. Off-scene references should add only public/currently-known facts.
   A later scene participant is not automatically present: Daniel cannot speak in 1B until `SL-1B-B` establishes his encounter, Josephine cannot speak directly in 3A until `SL-3A-A`, the imprisoned official cannot speak directly in 3A until `SL-3A-D`, and Diana cannot speak directly in 3B until `SL-3B-E` brings the group to her office.
4. **Pressure carries pacing.** `SL-2C-B`, `SL-3A-C`, and the deluge/broadcast situations are natural places for deterministic pressure. Pressure may force circumstances to worsen or a canonical event to become urgent, but it must not grant Claire unexplained knowledge.
5. **Required dependencies stay explicit elsewhere.** The memory card, Daniel, broadcast access, relay access, archive, or any substitutes/fallbacks should be declared in the package dependency model; this file does not silently make them mandatory.
6. **Protected revelations are monotonic.** Optional content can foreshadow later facts, but it must not make a protected revelation true/known before the original scene permits it.
7. **Effects are bounded proposals.** The exact fact paths, numeric pressure ranges, trigger predicates, and transition priorities belong in validated package data rather than being inferred from prose here.

## Design-reference rationale

This pool follows the architecture summarized in `storylet.md`:

- Façade-style organization keeps higher-level dramatic progression separate from lower-level reactive realization.
- Failbetter-style quality-based narrative makes small storylets available from mutable state and lets their effects feed later availability.
- The “Grandfather Clock” pattern is especially close to the intended pacing model: fast local activity can build progress while the major narrative chain advances at a deliberately controlled rate.
- Full causal planning is not treated as the runtime authoring model; deterministic dependency/future-satisfiability checks protect the authored scene spine instead.
