# Remaining five findings: causes and designs (Opus, read-only, main 1e6265ce, 2026-12-22)

Evidence: `ringer-work/middle-playthrough-2/scene-*/e2e-blind-player.json`. A beat fires on the first turn where `turns_since_entry >= at_turn` and its `when` holds (`engine.py:1561-1566`). Story edits go through the story CLI or yamlio, then `entry_snapshots write`.

## 1. 3C goes quiet after the broadcast

**Causes (confirmed)**
- **Moving the nudge turn would do nothing.** 3C is a `resolution` scene, so `_escalation_eligible()` is False (`engine.py:1771-1777`). The evacuation incident also stays unresolved, so `_nudge_candidate_fact_ids` returns nothing (`draft_nudge.py:30-31`). No `nudge_text` can ever appear in 3C. **Decision:** leave `nudge: 16` alone and give 3C its own fact-guarded beats.
- **T2 credited the speech variant for an action.** SL-3C-A r2 never says the files went out and does not commit `national_facility_locations_broadcast` (`3C.yaml:339-341, 357`). SL-3C-A had fired, so nothing could close "send the evidence" again. That is why the player tried "Broadcast..." on T4-T8.
- **Rebecca never arrives.**
  - The SL-3C-A texts say she "is crossing the broadcast chamber" (`330, 334, 357, 361`), but no beat brings her to the case, and she stays placed in `executive_office` (`205-206`).
  - SL-3C-B r1 earns only on "keeps the case from $executive's grip" (`413`), so "Confront Rebecca and her guards" (T3) could not earn.
  - r1 commits `executive_captured`, but its text never says she is captured (`412`).
- **The pump earn needs two acts.** SL-3C-C r1 requires "restores the pumps **and** braces the watertight barrier" (`564`). T10, T12 and T13 failed; T14 passed only because the narrator was lenient.
- **SL-3C-I is never cued.** Handing the authorization to Michelle is the scene's trust choice, and nothing prompts it.

**Changes (3C.yaml)**
- SL-3C-A r2: add `national_facility_locations_broadcast: true` to `commits`. In both r2 texts, after the answer sentence, insert: `Behind it $friend sends the rest out to independent networks: video of the captives, $secret_system records, planning sessions, and detention locations.`
- `available_while`: add `truth_no_longer_containable: false` to SL-3C-A, and add `executive_captured: false` to SL-3C-B. A fallback beat then closes each storylet for good.
- New facts:
  - `friend_warned_on_air_3c` (`$friend has warned that she will answer $antagonist.first herself.`)
  - `exposure_answered_by_friend_3c` (`$friend answered $antagonist.first on air because $player did not.`)
  - `executive_at_case_3c` (`$executive has her hand on the $evidence_case.noun at the broadcast controls.`, with `on_assert: [{move: executive, parent: broadcast_chamber, text: at the broadcast controls}]`)
  - `pumps_call_given_3c` (`$theorist has called the pump and barrier problem over the emergency speakers.`)
- New beats. Every say is `verbatim: true`.

  | Beat | `at_turn` | `when` | Sets |
  | --- | --- | --- | --- |
  | `friend_warns_on_air_3c` | 3 | `truth_no_longer_containable: false` | `friend_warned_on_air_3c` |
  | `friend_answers_on_air_3c` | 5 | `truth_no_longer_containable: false` | `truth_no_longer_containable`, `exposure_answered_by_friend_3c` |
  | `executive_reaches_case_3c` | 3 | `truth_no_longer_containable: true`, `executive_at_case_3c: false`, `executive_captured: false` | `executive_at_case_3c` |
  | `prisoners_take_executive_3c` | 7 | `executive_at_case_3c: true`, `executive_captured: false` | `executive_captured`, `archive_contains_prisoner_locations`, `archive_copies_distributed`, `case_secured` |
  | `pumps_call_3c` | 5 | `executive_captured: true`, `pumps_call_given_3c: false`, `evacuation_complete: false` | `pumps_call_given_3c` |

  - `friend_warns_on_air_3c`: `$friend's hand hovers over the national broadcast controls. "He is telling the whole country we are terrorists," she says. "Answer him, $player, or I will."`
  - `friend_answers_on_air_3c`: `$friend stops waiting. She leans past $player to the national broadcast controls and answers $antagonist.first herself with the live revolts alone: facility after facility, prisoners on the catwalks, guards setting down their weapons. $lines.loop_silent_3c $antagonist.first is still talking, but the country is watching the revolts now. $executive is crossing the broadcast chamber with her guards.`
  - `executive_reaches_case_3c`, when `executive_expects_decoy: true`: `$executive reaches the broadcast controls with two guards at her back, and her hand closes on the handle of the $evidence_case.noun. "You gave me an empty box," she says. "Give me the real one. Everything $antagonist.first did is in there, and so is every place a prisoner is held. Break it and they stay lost." Behind $player, $friend is ready to copy it the moment $player says so.` Otherwise, the same line without the first two quoted sentences, so her speech opens with `"Everything $antagonist.first did is in there,"`.
  - `prisoners_take_executive_3c`: `$executive's guards look past her at the screens, where the revolts are still running, and lower their weapons. Prisoners in grey intake clothes come through the chamber door. The people $executive signed into her experiments take her by the arms, and her hand comes off the $evidence_case.noun. $friend copies it to every independent network she can reach.`
  - `pumps_call_3c`, when `gate_authorization_with_friend: false`: `The emergency speakers crackle, and $theorist's voice comes through from the relay, hoarse. "Water's in the maintenance tunnel. The pumps have no power, and the barrier is standing open. Power the pumps and hold the barrier, or seal off the lower levels and let the water have them." $friend is already at the maintenance stairs with the first captives behind her. She looks at the gate authorization in $player's hand. Someone has to hold the barrier, and someone has to be at the surface gates.` Otherwise, end after `...behind her.` with `The gate authorization is in $friend's pocket. She will be at the surface gates.`
- SL-3C-B r1 text: `$player pulls the $evidence_case.noun out of $executive's grip and keeps it whole, because the prisoner locations are inside it. On her word $friend sends copies to independent networks. Prisoners in grey intake clothes come through the chamber door behind the guards, and the guards lower their weapons. The people $executive signed into her experiments take her by the arms.` The pump lines move to `pumps_call_3c`.
- SL-3C-B r2 text: `On $player's word $friend copies the archive to independent networks before $executive can pull the case free. Prisoners in grey intake clothes come through the chamber door, and the people $executive signed into her experiments take her by the arms. On the national feed $antagonist.first's channel goes dark.`
- New `earn_when` values. Keep r1 (action) and r2 disjoint.
  - SL-3C-B r1: `keeps the $evidence_case.noun from $executive, refuses her, confronts her or her guards, or stops her taking it`
  - SL-3C-B r2: `copies the archive, or tells $friend to send copies to independent networks`
  - SL-3C-C r1: `restores power to the drainage pumps, starts them, or holds the watertight barrier`
  - SL-3C-C r2: `gives up or seals off the lower levels, or lets the water have them so the captives can pass`
- `3C.match.yaml`: add `$executive.first`, `her guards` and `guards` to the `k_sl_3c_b_r1` noun group.
- New ending addition, when `exposure_answered_by_friend_3c`: `On the air it was $friend, not $player, who answered $antagonist.first.`

**Tests to write first** (`tests/test_3c_post_broadcast_ladder.py`, `test_3c_finale_journey.py` harness): idle run shows "or I will" T3, "live revolts alone" T5, `k_sl_3c_a_r2` ineligible T6, `executive_captured` and the pumps call by T7, and the T15 ending's friend-answered and copies lines; active run (a1 T2) shows Rebecca in `broadcast_chamber` T3, b1 "take her by the arms", both pump choices T5, and "Restore power to the drainage pumps." alone earns `k_sl_3c_c_r1`; r2 commits the locations fact; matcher keeps "Confront Rebecca." on b r1 only and "Copy the archive to independent networks." on b r2 only.

**Pins to update:** `test_3c_cut_in.py`, `test_3c_finale_journey.py`, `test_3c_cue_chain.py`, `test_draft_finale_evidence.py`, `test_canon_journey.py` and `test_required_storylet_closure.py`. In the last one, SL-3C-A and SL-3C-B may now close by a beat, as 3B's login beat already does for SL-3B-A.

**Risk:** medium, because this is the climax. A guard that turns true late can stack two beats on one turn, so the texts are written to read in sequence.

**Fun:** every turn after the broadcast has someone who wants something: Michelle, then Rebecca, then Brandon's voice on the speakers that just went silent. The scene ends in a real two-way choice plus a trust choice, not a switch the narrator flips.

## 2. Neutral 3C ends without exposure

**Cause (confirmed)**
- Only SL-3C-A commits `truth_no_longer_containable`.
- `resolution_exposure_holds` needs SL-3C-A to have fired (`canonical_events.py:26-29`), or the handoff-19 backstop (`62-63`). The story ends at T15 (`evacuation_recovery_3c`), before the backstop.
- SL-3C-B, I, C, F, D and G all need that fact, so a neutral run skips Rebecca, the archive and the pumps.
- The outline already authors the fix (3C.1): "If $player does nothing, $friend answers him with the live revolts alone."

**Change:** use the warn, answer and prisoners beats and the ending line from finding 1. This mirrors 3A's "Say the word, or I will". The neutral ending then gains three lines: copies and prisoners, friend answered, and the `executive_expects_decoy` line (its `truth` gate is now met).

**Tests:** the idle run above, plus a check that the decoy line is in the neutral ending.

**Risk:** low.

**Fun:** stalling costs the player her duel with Charles, and the ending says so.

## 3. 3B "Rebecca's door" is denied, then shown

**Cause (confirmed):** the narration names a door that is not an entity.
- All four SL-3B-A texts end with "$executive's door stands unwatched, and $friend is already looking at it" (`3B.yaml:420, 442, 464, 486`), and so does `office_cue_3b` (`278`). No catalog name or alias matches.
- T4 "Open Rebecca's door" got an invented "no visible lock or handle".
- T5 (swipe the badge at the door) got "not here".
- T6 earned SL-3B-E by luck. Neither SL-3B-E's `earn_when` nor `k_sl_3b_e_r1` has an "open" verb or a door noun.

**Changes**
- New catalog item `executive_office_door`: `{name: office door, scoped_aliases: ["$executive's door", executive office door], kind: thing, fixed: true, description: A heavy door at the end of the security corridors. Its badge reader went dark when the operators took the doors by hand.}`
- Add it to the 3B items, placed at `{parent: security_corridors, text: at the corridor's end, its badge reader dark}`.
- The last sentence of each SL-3B-A text becomes: `At the corridor's end $executive's door stands unwatched and open a hand's width, and $friend already has her hand on it.` The line `executive_office_waits_beyond_corridors_in_3b` becomes: `The executive office waits at the end of the security corridors, its door unwatched and open a hand's width.`
- SL-3B-E r1 `earn_when`: `enters, reaches, goes or proceeds to, or makes their way to the office, opens or goes through $executive's door, or follows $friend there`.
- `k_sl_3b_e_r1`: add the verbs `open`, `push open`, `swipe` and `go through`, and the nouns `$executive's door` and `office door`.

**Tests:** "Rebecca's door" and "office door" bind at 3B entry; "Open Rebecca's door." earns `k_sl_3b_e_r1` after `human_security_control`. **Pins:** `test_3b_no_dead_end.py`; leak scan (no earlier "office door").

**Risk:** low.

**Fun:** beating JANUS now pays off in a door that is visibly open and opens when the player tries it.

## 4. 3A puts Charles in the treatment chair

**Cause (confirmed): the wording, not an alias.**
- "The senior official $antagonist.first framed" reads as "the senior official Charles" to the small model. The phrase appears at `3A.yaml:145, 254, 274, 276, 536, 551` and `3C.yaml:1115`.
- T8's lockdown beat used it ("where the senior official Charles framed still sits"). T9 then wrote "the senior official Charles is still seated in the treatment chair". The blind player made the same misreading ("Reach Charles in the treatment wing").
- Charles is not a 3A participant, but his bio says "former senior government official" (`catalog.yaml:196`). That matches the official's alias and seeds the same mix-up in 3B and 3C.

**Changes**
- Replace each occurrence with "the framed senior official":
  - 145, 536 and 551: `The framed senior official gives $player...`
  - 254: `...where the framed senior official still sits.`
  - 274 and 276: `...sealed the treatment wing around the framed senior official; he pushed this...`
  - 3C 1115: `The framed senior official came up through the surface gates...`
- Charles's bio: change "former senior government official" to `former government official`. Do not add his title, because his office is the 2B reveal.
- Add `scoped_aliases: [treatment wing, treatment room]` to `medical_level`. In T4 the engine answered "There is no treatment wing anywhere Kristin looks" about a place the beats keep naming.

**Tests (story-wide):** no authored string matches `official \$antagonist\.first\b`; no other bio contains "senior official"; "treatment wing" binds in 3A; `test_3a_no_dead_end.py:274` and parity fixtures checked.

**Risk:** low.

**Fun:** the villain stays the villain, and the man who hands over the gates stays his own person.

## 5. Exits after failed actions (2B, 3B)

### 2B: a timed exit after a fixable failure

**Cause**
- The T9 exit is `audit_recovery_2b` (`2B.yaml:284-294`, `at_turn: 8`). Through SL-2B-D it commits `friend_reply_received`, which is what `t_2b_2c` waits for.
- The exit fired on a timer, not on the player's act. The rejected T4 shifted that timer by a turn. A timed exit counts against the 80% earned-exit bar.
- The real fault comes earlier:
  - **The cart is fixed.** `binder_cart` is `fixed: true` (`catalog.yaml:786-789`), so the engine refuses any move of it. Its placement says "on a crooked wheel" (`2B.yaml:217`). As a result, on T1, T2, T3 and T6 the cart "doesn't budge", which kills the authored r2 trick.
  - **The earn wording is too narrow.** r2 needs "tip over" or "knocks into the aisle" (`398`). r1 needs "calls the clerk away on her radio" (`366`).
  - **The clerk's radio is not an entity.** Only `truck_radio` and `secret_channel` own the word "radio" (`catalog.yaml:389-395, 524-527`). T4 "Trigger the clerk's radio" was rejected.
  - **Nothing says the window closed.** After `audit_window_2b`, the clerk, radio and cart still read as live options.

**Changes**
- Cart:
  - Set `binder_cart.fixed: false`, and change its placement text to `top-heavy on one wobbling wheel at the mouth of the aisle`.
  - In `decision_case_2b`, replace "stands on a crooked wheel" with `leans on one wobbling wheel, top-heavy enough that one shove would spill it across the aisle`.
  - In r2's text, change "crooked" to "wobbling".
- Radio: add catalog item `audit_radio` `{name: desk radio, scoped_aliases: [radio, her radio, "clerk's radio"], kind: thing}`. Add it to the 2B items, placed at `{parent: audit_desk, text: at the clerk's elbow}`.
- Earn wording:
  - r1 `earn_when`: `distracts the clerk, uses or tampers with her radio, calls her away on it, or tells her the supervisor wants her somewhere else`.
  - r2 `earn_when`: `pushes, shoves, jostles, tips or knocks over the binder cart, scatters its binders, or has $theorist do it`.
  - Add matching words to `2B.match.yaml`: for r1, `distract`, `trigger`, `press`, `use` and `desk radio`; for r2, `push`, `jostle` and `scatter`.
- Window: append to the first say of `audit_window_2b`: `The clerk is on her feet now, watching the aisle, and nobody is getting near the case while she stands there.`
- Recovery: both `audit_recovery_2b` says open with `Before $player can make another move, the shift supervisor turns into their aisle...`. This reads correctly after a failed attempt and after an idle turn.
- Do not earn-gate the recovery. "Let the woman walk" is plot.

**Tests:** "Jostle the binder cart." and "Distract the clerk." earn on T2; "clerk's radio" binds; cart not fixed; recovery opens with the hinge. **Pins:** `test_2b_delivery_repeat.py`, `test_report_telemetry.py`, `test_richer_2c.py`.

**Risk:** low.

**Fun:** the tricks the scene advertises now work, and the story says when the window shuts.

### 3B: earned, no fix

`l3.delivery` shows the player earned every step: A on T3, E on T6, B on T7, D on T8 and C on T10. The T11 command, "Broadcast the authenticated evidence", is exactly what the bridge realizes. The report's "stuck" label only means that turn earned no new credit.

One deletion: the bridge sentence `Water rises through the outer access level.` (`3B.yaml:837`) duplicates the first line of 3C's entry. Drop it.

## Also noticed

1. **The scene's exact intended move was rejected as "That did not work."** This happened on 3B T1 "Open the relief valves." and 2B T4, and both have `rejection: null`. 2B T4 is probably the unbound radio, fixed above. For 3B, `relief_valves` has no open/closed axis (`catalog.yaml:826-836`), so adding `axes: [{closed: [shut], open: []}]` is the likely fix. Confirm it with a staging trace before building.
2. **On 3C T7 the narrator put the gate authorization into the broadcast controls.** The cue in `pumps_call_3c` now says what the authorization is for. Watch for this in the replay.
3. **SL-3A-D can still be earned after `treatment_wing_sealed_3a`.** The ending would then print both official lines: he was "not at the gates" and he "came up through the gates". Fix: add `official_left_behind: false` to the `available_while` of SL-3A-D (`3A.yaml:509-511`).

## Implementation order

Each step is one PR. Write the tests first, and replay the seeded scene after each PR.

1. **Official wording.** The 3A/3C phrase, Charles's bio, the treatment-wing alias, and the SL-3A-D guard (finding 4, also note 3). Low risk.
2. **3B door.** The door entity, wider earn and match wording, and the bridge deletion (finding 3, plus the 3B part of 5). Low risk.
3. **2B affordances.** The cart, the radio, wider earn wording, the window line and the recovery opening (finding 5). Low risk.
4. **3C ladder and neutral exposure.** The r2 commit and text, the five beats, the new B and C wording, the guards and the ending line (findings 1 and 2). Medium risk; replay both an idle run and an active run.
5. **Relief-valve axis.** Build this only after a trace confirms the cause (note 1).
