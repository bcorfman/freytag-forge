# Step 4 timing design: 1B nudges and the 1C clock

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-11). Evidence comes from free probes that run the real new turn with a fake model reply ("Kristin does it.", shown below as *(narrator's reply)*). The probe scripts are `/tmp/claude-1000/s/795438262223/scratchpad/probe.py` (scene runner), `/tmp/claude-1000/s/795438262223/scratchpad/probe1b.py` (the one-nudge rule and the cue fix patched in memory), `/tmp/claude-1000/s/795438262223/scratchpad/edit1c.py` (the 1C source edits, applied to a scratch copy of the story) and `/tmp/claude-1000/s/795438262223/scratchpad/payload1c.py`. That folder may be cleared at any time. No story source, code or test was changed.

## Recommendation in one paragraph

All three problems come from one fault. **1C's clock runs from scene entry, but the van only appears if the player types one particular command.** The fix is to let the van come to her. A new timed beat at turn 2 brings the van and the captives into view for any player who has not already called it up. The approved door, siren and withdrawal beats then always follow something she has seen. In 1C those beats are the nudges, so the two 1C nudge lines, which can never be shown, should be removed. For 1B (and every scene), the engine should show **one nudge line per turn**, choose only a line whose fact the player can earn right now, and leave at least one quiet turn between lines. Cost: about 25 lines of 1C source through the story CLI, a small new-turn-only engine change, and free tests. One optional paid check of about 18 requests covers the new 1C turn 2.

## What the probes found

### Problem 1: a waiting player never sees a 1C nudge. Confirmed, and wider than described.

- The 1C beats run from scene entry with no check on what the player has seen: door at 5, siren at 6, withdrawal at 8 (`1C.yaml:178-206`). The withdrawal sets `facility_infiltration_needed`, which opens the exit (`1C.yaml:794-801`; `min: 8`, `1C.yaml:8-11`). A waiter is in 2A at turn 8. The handoff turn, when nudges show, is 11 (`engine.py:1613-1618`).
- Even with no early exit, no 1C nudge could ever show. The handoff is staged only while the scene's incident is resolved, and it is cleared while the incident is open (`engine.py:1611-1620`). In 1C the incident stays open until the player reaches the woman or takes the route, and either choice ends the scene at once. **The 1C nudge lines for `facility_proof` and `captives_confirmed_alive` are dead text for every player.**
- The third line in 1C.yaml, for `service_level_access_known`, belongs to a 2A delivery (`scene: 2A`, `1C.yaml:107-108`), so it is never eligible in 1C. No 2A bridge needs that fact (`2A.yaml:759-800`), so it does not look reachable in 2A either (not probed). Its words, "while every guard works the ramp", would be wrong at the 2A gate anyway. It belongs to the whole-game audit, not to this change.
- Lowering 1C's handoff turn cannot fix this: the open incident still blocks staging, and the turn fields must keep min ≤ nudge ≤ handoff (`models.py:737`), with min at 8.
- The same shape shows in 2A, 2B and 2C: a waiter leaves each of them by a forced exit before its handoff turn. That is a whole-game issue, listed under [other findings](#other-findings-not-designed-here).

### Problem 3: the turn-5 beat speaks of a van she never saw. Confirmed. Your guess about the shared cause is right.

- `transfer_window_1c` has no `when` (`1C.yaml:178-184`), so it fires at turn 5 for everyone. The van appears only through SL-1C-B, which needs `facility_proof` (`1C.yaml:280-282`). That fact is earned only by "inspects signs of activity at the loading docks" (`1C.yaml:270`).
- **A player who goes straight for the ramp never sees the van.** Br's entry line says "If anything comes or goes, it uses that ramp", so "Watch the ramp." is the natural first command. In the probe it earned nothing on turns 1 to 3 because SL-1C-B was not offered. The door then shut on nothing at turn 5.
- **A worse case:** a player who saw the van at turn 4 and reached the woman at turn 5 read the reach text and then, in the same reply: "The last captive goes down the ramp, and the ramp door rolls shut behind the line. Brandon says, "That chance is gone. ..."" The unguarded door beat fires after a choice has resolved the incident.
- **Also found:** the reach and route choices stay open after the door shuts. The variants' conditions lack `transfer_window_missed: false` (`1C.yaml:407-409`, `445-447`). In the probe, a player who saw the van and waited still reached the woman at turn 6, after "the ramp door rolls shut". Today the van appears only for a few players, so this is rare, but the recommended fix would make it common, so it must be fixed with it.

### Problem 2: 1B shows all four nudge lines in one turn. Confirmed, with two more causes.

- At the handoff turn the engine stages every missing fact at once (`engine.py:1618`), and `apply_nudges` adds a line for each one (`draft_nudge.py:54-71`).
- Eligibility passes `reveal_available=True` (`draft_nudge.py:24-31`), so a line shows even when nothing can earn its fact yet. A waiter reads "None of what Michelle left makes sense on its own" without having found anything under the bench. She also reads "The tactical team is still sweeping the park" before any tactical team has been narrated (1B's own pursuit beats are not verbatim, so the new turn never shows them).
- **After the dump, the game goes silent.** `nudge_now` stays true for as long as anything is staged (`draft_cue_wiring.py:77-79`), and that turns off the engine's goal and pressure cues (`draft_cues.py:149`). In the probe the 1B waiter got goal or pressure cues at turns 5, 9, 11 and 12, and none from turn 13 to 17.
- 3A (3 lines at turn 13) and 3B (4 lines at turn 14) dump the same way.
- This cannot be fixed in story source alone. Removing any line makes `nudge_deliveries` fall back to the old forced jump for all of them (`draft_nudge.py:41`).

## Options and recommendations

### 1C (problems 1 and 3 together)

| Option | What the player gets | Cost |
|---|---|---|
| **A. The van comes to her (recommended).** New beat at turn 2, only if she has not already called it up: one new lead-in sentence, then the approved SL-1C-B-R1 text. It sets `facility_proof` and `captives_confirmed_alive`. The door beat fires only if she saw the van and has not chosen. Once the door shuts, the choice closes and only Br's riskier route is left. The 2 dead 1C nudge lines go. | Every player sees the 06 stumble, the hooded woman and the watch moment. Every player also gets the same three turns (3, 4, 5) to choose, with the warning at 4. | Story source only, about 25 lines |
| B. Different door text for a player who never saw the van ("Somewhere below the loading docks, a heavy door rolls shut. ..."). | The text is true, but the waiter and the ramp-first player still miss the best moment of act 1. The 3A watch payoff is lost for them. | Story only, small |
| C. A clock that starts when she sees the van (engine: a beat timed "N turns after fact X"). | The same play as A here, because the van cannot be called up before turn 2 anyway (SL-1C-A at turn 1 at the earliest, then SL-1C-B). | Engine and tests: more code for no gain now |

**Why A is the most fun.** The scene exists for one choice: the watch or the route. Today, whether a player even sees that choice depends on guessing "inspect the loading docks" first. Under A, waiting and watching is rewarded by the very thing Br said would happen ("If anything comes or goes, it uses that ramp."). Players who act early keep their personal versions (SL-1C-B-R1 or R2 replace the beat). The warning, door and siren become real pressure on a choice she can see. Nothing is added beyond one sentence. The beat reuses approved text.

**This changes approved structure (say so to the owner):** the van no longer waits behind SL-1C-A. The door, siren and withdrawal texts are unchanged, but now fire only after the van has been seen. SL-1C-B closes once the van is in view, so its R1 and R2 texts are never repeated after the beat.

### 1B and every scene (problem 2)

| Option | What the player gets | Cost |
|---|---|---|
| **A. One nudge per turn, only for what she can do now (recommended).** At the handoff turn, show at most one line: the first unearned, not-yet-shown delivery, in the engine's existing cue order (`_ranked_cue_fact_ids`), whose earning reveal is open now (`_cue_reveal_available`). Leave at least one quiet turn between lines. Turn off goal and pressure cues only on a turn that adds a line. | A single, timely pointer that she can act on, and the game keeps talking afterwards. | Engine, new turn only, small |
| B. Join the four lines into one paragraph. | The same dump, and points at things she cannot use yet. | Small |
| C. Story only (fewer lines). | Not possible: a missing line brings back the forced jump. | n/a |

**Why A is the most fun.** One clear pointer reads as the world reacting. Four at once read as a hint list. Choosing by "can she act on it now" also keeps the lines true, because a line about Michelle's clues waits until she has them. For a 1B waiter, A picks the line the paid nudge-follow check already passed 3 of 3: "The man by the service path hasn't taken his eyes off Kristin."

## Turn-by-turn timelines (recommended design)

### Timed text used below

- **V (NEW beat `van_arrives_1c`, turn 2, only if the van is not yet in view).** First sentence NEW; the rest UNCHANGED, copied from SL-1C-B-R1:
  "An engine growls beyond the loading docks, and Brandon pulls Kristin down behind the water pallets. A transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight: C-118-06. Right behind her walks a hooded woman, head down, her own number under the fold. Kristin checks her watch without thinking. Brandon says, "Every guard is on the ramp, so the service entrance is ours if we go now and nobody sees us. If someone on that ramp matters more to you, they watch faces, not hands, and something of yours could reach the right hand. But if they see you cross, we lose the entrance.""
- **W (UNCHANGED `ramp_closing_1c`, turn 4):** "The van's driver starts the engine for the drive out. Only a few captives are left at the top of the ramp, and the nearer guard turns toward the pallets before he looks away."
- **D (text UNCHANGED, condition CHANGED: `transfer_window_1c`, turn 5, now only if the van was seen and no choice was made):** "The last captive goes down the ramp, and the ramp door rolls shut behind the line. Brandon says, "That chance is gone. We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep.""
- **S (UNCHANGED `transfer_nudge_1c`, turn 6):** "A siren sounds somewhere below. The sweep is coming closer. Brandon grabs Kristin's arm. "We are almost out of time," he says. "The service entrance is still open. Follow me through it, or we leave with nothing.""
- **X (UNCHANGED `transfer_withdrawal_1c`, turn 8), then the 2A entry:** "The sweep reaches the loading docks. Brandon pulls Kristin back from the pallets. "We are leaving. Now," he says. They slip out the way they came, with no route. Brandon says, "We will have to find another way in.""
- **REMOVED (if the owner agrees), never shown today:** the nudge lines for `facility_proof` ("The terminal looks abandoned from here. The loading docks, where any real activity would show, are the part Kristin hasn't checked.") and `captives_confirmed_alive` ("An engine idles near the top of the dock ramp, past the water pallets.").
- Storylet texts (SL-1C-A, B, C, D, F, G, H) are UNCHANGED.

### 1C

| Turn | Waits only | Explores, misses the main thing ("Listen to the air vents.", "Ask Brandon what he sees.", "Watch Brandon.", then waits) | Ramp first ("Watch the ramp." twice, then "Give the hooded woman my watch.") | Straight for it ("Inspect the loading docks.", "Watch the van.", "Give the hooded woman my watch.") |
|---|---|---|---|---|
| 1 | *(narrator's reply)* | reply + SL-1C-G "Under the hum of the vents, a speaker below plays the emergency statement from the park, word for word. Nobody on the line looks up at it." | reply (today: nothing to earn, and still nothing) | reply + SL-1C-A "Kristin finds electrical load, ... Brandon says, "Get down behind the pallets. Something is backing up to the ramp."" |
| 2 | reply + **V** | reply + **V** | reply + **V** (today: nothing) | reply + SL-1C-B-R1 (V does not fire) |
| 3 | reply | reply + SL-1C-F "Brandon says only, "Somebody has to watch the door."" (now open to her, because V sets `facility_proof`) | reply + SL-1C-C-R1 reach text, then 2A with "Kristin's wrist is bare where her watch used to be. ..." | reply + SL-1C-C-R1, then 2A |
| 4 | reply + **W** | reply + **W** | | |
| 5 | reply + **D** (now true: she saw the van) | reply + **D** | | |
| 6 | reply + **S**; only "Follow Brandon through the service entrance" is open | reply + **S** | | |
| 7 | reply | reply | | |
| 8 | reply + **X**, then 2A | reply + **X**, then 2A | | |

Probed edge cases: reaching her at turn 5 now shows the reach text with **no** D after it (today D follows it). Trying to reach her at turn 6 is no longer offered; S follows. Following Br at turn 6 or 7 gives the unchanged SL-1C-D text and 2A. Scene length is unchanged: choosers leave at turns 3 to 5, waiters at 8. The two-hour budget is unaffected.

### 1B (nudge lines UNCHANGED in wording; only when and how many change)

Nudge lines (owner-approved wording): **T** `theorist_identified` "The man by the service path hasn't taken his eyes off Kristin. She wonders if he knows something." **M** `missing_may_be_alive` "The stranger goes quiet whenever the missing come up, as if he knows what happened to them." **R** `transport_route_identified` "None of what Michelle left makes sense on its own. Kristin suspects the clues add up to one place, if she can work out how they connect." **P** `park_pursuit_resolved` "The tactical team is still sweeping the park. The storm drain at its edge is the one spot Kristin doesn't see anyone watching."

| Turn | Waits only | Explores, misses the main thing ("Look under the park bench.", "Look at the bicycle.", then waits) | Straight for it ("Look under the park bench.", "Show the man Michelle's photograph.", "Follow Brandon.") |
|---|---|---|---|
| 1 | reply | reply + SL-1B-D (clues found) | reply + SL-1B-D |
| 2 | reply | reply + SL-1B-F (bicycle, leash, cups) | reply + SL-1B-B-R1 |
| 3 | reply | reply | reply + SL-1B-C-R1 (through the storm drain). No nudges. |
| 4 to 12 | reply; goal and pressure cues to the narrator as today | same | turns 4 to 7: reply only, still in 1B; turn 8: "The park pursuit is behind them. ..." and 1C (see [other findings](#other-findings-not-designed-here)) |
| 13 | reply + **T** only (today: P, R, T and M together) | reply + **R** only (she now holds the clues) | |
| 14 | reply (cues resume; today they stop for good) | reply | |
| 15 | reply + **M** | reply + **T** | |
| 17 | nothing more can be earned now: P and R stay hidden until they can be | reply + **M** | |

All of the above was run in the probe, with both the one-nudge rule and the cue fix patched in memory. The waiter's cues after the change: pressure at 14, none at 15 (nudge turn), goal at 16, pressure at 17. Before it, none from 13 on. P appears only after SL-1B-B has narrated "A tactical team is closing across the park", so it is never ungrounded.

## What must change

**Story source, 1C only (story CLI, then `python -m storygame.runtime.entry_snapshots write`), about 25 lines:**
1. New beat `van_arrives_1c`: at turn 2, when `captives_confirmed_alive: false` and `transfer_window_missed: false`; sets `facility_proof` and `captives_confirmed_alive`; text V, verbatim.
2. `transfer_window_1c` gets `when`: `captives_confirmed_alive: true`, `possible_friend_reached: false`, `service_level_access_known: false`.
3. SL-1C-D `available_while` gets the same three conditions. The loader requires that the recovery storylet carry every condition of the missed-window beat (`loader.py:1243-1252`; my first prototype failed on exactly this).
4. SL-1C-B `available_while` gets `captives_confirmed_alive: false`.
5. SL-1C-C `available_while` and both variants' `when` get `transfer_window_missed: false`. Setting it on `available_while` alone did not stop the offer in the probe.
6. Remove the `nudge_text` of `facility_proof` and `captives_confirmed_alive` (if the owner agrees). Leave `service_level_access_known` alone (a 2A delivery).

Edits 1 to 5 were applied to a scratch copy of the story. It compiles, and the snapshots rebuild. These edits also reach today's game (the old turn path players use). They are expected to improve it the same way, but the old path was not probed. Pinned tests that will need updating: 6 test files name these beats or the door text (`test_1c_stall_exit`, `test_1c_closeout`, `test_1c_offers`, `test_incident_characterization`, `test_package_validation_refusals`, `test_pacing_links_story`), plus 3 legacy parity fixtures.

**Engine, new turn only (`draft_nudge.py`, `draft_cue_wiring.py`; no scene ids or story words), small, one Ringer task:**
- Keep today's first check unchanged: if any eligible staged delivery lacks `nudge_text`, take the forced jump as now. Run this check **before** the new filter, so scenes with no-nudge deliveries (2A, 2B, 2C, 3C) behave exactly as today.
- Then pick at most one delivery per turn, by the existing cue rank, among staged, not-yet-nudged deliveries whose earning reveal is open now and whose words the reply has not already said.
- **Trap:** on a quiet turn, or when nothing can be earned now, the new turn must still take the nudge path and add no line. Returning "no nudge path" there sends the turn to `_prepare_handoff`, the forced jump (`draft_judge.py:532-536`). The prototype returns an empty choice for exactly this reason.
- At least one quiet turn between nudge lines, read from the committed turn log as the pacing counters already are.
- `nudge_now` is true only on a turn that adds a line.
- Keep the forced-jump fallback exactly as now for deliveries without `nudge_text`. Leave the old path (`engine.py:805`) untouched.

**Free checks that prove it:**
- `story_cli fmt --check`, `names --check`, `scripts/gap_rules.py transfer_window_1c`, `scripts/branch_report.py i_1c_freight_transfer`, and the impact report on `facility_proof` (only 1C reads it today).
- New fake-model tests:
  - 1C: a waiter sees V at 2, W at 4, D at 5, S at 6 and X at 8, then 2A.
  - 1C: a ramp-first player sees V at 2.
  - 1C: a straight player sees SL-1C-B-R1 and not V.
  - 1C: a reach at turn 5 shows no D, and the reach is not offered after D.
  - Engine, on a fixture story: one line per turn, none for an unearnable fact, the spacing, and cues resuming.
- Time each new test; report any over 10 s.
- Free re-freeze of the step 4 payloads, because 1C's offers and the nudge turns change.

**Paid check (optional, needs the owner's word):** 1C turns 1 to 3 on the real model, 3 samples each for a waiter and for "Give the hooded woman my watch." at turn 3. It tests whether the model's turn-2 reply fights the appended V text, and whether the reach is granted. About 18 requests and $0.02. 38 requests and about $0.094 remain under the 1,700 / $1.75 ceiling. For a 1B waiter no paid run is needed: the first line shown is the one the nudge-follow check already passed. A player who found the clues now sees R first, and no paid check has covered R. If the owner wants that covered too, add 3 samples (about 9 requests).

## Owner decisions

1. **Should the van arrive on its own at turn 2 for a player who has not called it up?** This changes the approved 1C structure; the approved texts stay the same. *Recommended: yes.*
2. **Approve the one new sentence: "An engine growls beyond the loading docks, and Brandon pulls Kristin down behind the water pallets."** (Like the approved withdrawal text, it puts Kr at the pallets without moving her in the world model.) *Recommended: yes.*
3. **Remove the two 1C nudge lines (`facility_proof`, `captives_confirmed_alive`), which no player can ever see?** Leave the third line in 1C.yaml (`service_level_access_known`, a 2A delivery) for the whole-game audit. *Recommended: yes. The timed beats are 1C's nudges.*
4. **Fire the door beat only after the van was seen and before any choice, and close the watch and route choices once the door shuts?** These are bug fixes with no new text. *Recommended: yes.*
5. **In every scene, show one nudge line per turn, only for what the player can do now, with a quiet turn between lines, and keep the game's other cues running?** *Recommended: yes.*
6. **Start nudges at each scene's `nudge` turn (1B: 10) instead of its `handoff` turn (1B: 13)?** This is more fun for a stuck player, but it changes the timing in every scene. *Recommended: yes, as its own small change after decision 5 has been measured.*
7. **Run the optional 18-request paid check on 1C turn 2?** *Recommended: yes, after the free tests pass.*

## Other findings (not designed here)

- **The van is in the world before it arrives.** `transfer_van` ("backed up to the top of the dock ramp, engine idling") and `captives` are placed from scene entry (`1C.yaml:169-176`). The turn-1 request already lists "transfer van" at the loading docks and "detention captives" on the dock ramp. So a real narrator may describe them before V (or SL-1C-B) says the van "backs up". This gap exists today too. A likely story-only remedy, not probed: start both off-scene and move them in from `captives_confirmed_alive`'s `on_assert`, the way `possible_friend_reached` moves the watch.

- **2A, 2B, 2C and 3C** have the same incident shape as 1C: their nudge lines are blocked while the incident is open. Their missed-window beats are not verbatim, and the new turn never shows beat text that is not verbatim (only `complication_verbatim` is appended, `draft_judge.py:341-343`). So in the new turn a waiter in those scenes never reads the window closing. 1B's pursuit and lockdown beats (turns 4 and 8) are silent for the same reason. These need the same audit, using the same free probe.
- **Dead turns after an early 1B finish.** A player who goes straight for it has escaped through the storm drain by turn 3. Even so, she stays in 1B with nothing timed until turn 8. A scene without an incident leaves only at its `min` turn (`engine.py:1431-1438`); 1B's `min` is 8. That is four empty turns at the moment of highest momentum. Worth a separate look: lower 1B's `min`, or let an earned exit skip `min`. Either way, weigh it against the two-hour pacing budget.
- A 1B player can leave 1B without ever searching the bench: SL-1B-C commits the route, and the exit needs only that `route_clue` exists. That player reaches 1C without Michelle's sequence, so the "is she 07?" guess has nothing behind it.
