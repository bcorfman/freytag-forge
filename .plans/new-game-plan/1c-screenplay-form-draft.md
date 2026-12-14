# 1C in screenplay form: draft for owner review (rebuilt 2026-12-14)

A reading draft only. Nothing here is built. The owner approved a trial for scene 1C only, against the built 1C (2026-12-15).
**The goal (owner, 2026-12-15):** fewer separate files and places to change on each story update, because scattered edits make the AI slower and less reliable. The goal is **not** to lower quality. Any piece where the form would lose authored text, exact-line control or a leak guard stays in today's form.

Rebuilt from the current source: `source/scenes/1C.yaml`, `1C.match.yaml`, `catalog.yaml`, `2A.yaml`, `3A.yaml`, `1A.yaml`, and the new-turn request builder (`draft_request.py`, `draft_wire.py`). The 2026-12-10 draft and `1c-final-text-for-review.md` (2026-12-09) are both older than the 2026-12-12 rebuild and are not sources. Where the watch design (`step4-1c-watch-design.md`) differs from what was built, this draft quotes what was built. For example, SL-1C-I's built text has no door line, and the door closes through the silent beat `heard_closes_window_1c`.

Variables are written as the source writes them. Names in play: $player = Kristin, $friend = Michelle, $theorist = Brandon.

---

## SCENE 1C: The freight terminal

**Header (unchanged fields):** location `freight_terminal`; phase `rising_action`; turns min 8, nudge 8, handoff 11; companions $theorist; participants player, theorist, friend, hooded_woman.
- Objective and pressure (the same words): "Observe the transfer and choose what to secure"

### Place
Today's source `situation`, verbatim: "The freight terminal has loading docks above a service level. A dock ramp runs down from the loading docks to the service level, with a roll-up door at the bottom. A row of shrink-wrapped water pallets runs along the dock edge and ends a few steps from the top of the ramp. A steel service entrance is set in the dock wall behind the pallets."
- Placements stay as world data, with exact text. The placement text is what the narrator sees today, under THINGS.
  - `water_pallets`: "in a row along the dock edge, ending a few steps from the top of the ramp"
  - `service_entrance`: "a steel door in the dock wall behind the pallets"
  - `transfer_van`: "backed up to the top of the dock ramp, engine idling"
  - `air_vents`: "humming along the dock wall"
  - `tire_tracks`: "crossing the loading docks"
  - `overhead_speaker`: "on a bracket above the ramp"
  - `blanket_stencils`: "stenciled a hand high across the upper back of each captive's blanket, where the raised hood folds down over it"
  - `captives`: "in long-sleeved grey uniforms and grey blankets, hoods up, walked down the ramp by guards"
  - `player_watch`: "on $player's wrist"
- Fun job: the row geography is what makes the crossing feel possible. The model wrote "too far apart" when the pallets stood ten metres away.

### Cast in this scene
- **$player.** Catalog bio, as sent today. She wears her watch. Its catalog description is sent today under THINGS: "A steel wristwatch, a birthday gift from $friend, engraved on the back: Right on time. Always."
- **$theorist.** Catalog bio, as sent today. Scene want (source `wants`): "To see what is happening below before either of them tries to get inside." He never names or picks out a captive. His words are "someone you came for", "the hand you choose" and "whoever you are thinking of".
- **The hooded woman** (`hooded_woman`, her own person). She enters the world only when `captives_confirmed_alive` moves her to `loading_docks`, with the text "at the top of the dock ramp, right behind the stumbling captive". Her catalog bio: "An unidentified captive on the dock ramp, hooded, head down, and silent." Her identity is withheld through the catalog's protection of `friend` (`protected_entities: [friend]`) plus the per-claim `leak_terms`. It is not withheld by this scene. Her own entry carries no secret, only the neutral bio.
- **Captives** (group `captives`, "detention captives"). Placed on `dock_ramp`.
- **Guards.** Not a world entity in 1C. They exist only in the texts. See the gaps section.

### Standing facts (true from the point marked; never restated by a beat)
- From the start: the terminal is supposed to be abandoned. Fresh tire tracks cross the loading docks. The air vents hum. This is the entry text.
- Once `captives_confirmed_alive` is true: the captives are alive. One stumbling captive's blanket showed $designation_group-06. That is the only number that ever shows.
- Once `captives_confirmed_alive` is true: $player and $theorist are crouched behind the water pallets. This is world state, from `on_assert`.

### Not known yet (the narrator must not say)
- Scene-bound:
  - the number under the hooded woman's hood
  - whether the blanket numbers run in order
  - where the ramp door leads
- Write these in plain words only. Never write the hidden values: `$friend_designation`, $friend's name, or any leak term. The loader's guarded-term check scans authored scene text, and a hidden value in the prompt primes the leak.

---

## BEATS (storylets)

Each beat lists:
- what earns it (`earn_when`, word for word: this is the OPPORTUNITIES line sent today)
- when it is open (`available_while`)
- what it commits
- its exact text

Every text below is appended word for word by the game after the narrator's reply. The narrator never sees these texts before it writes.

**A. The terminal is working** (`sl_1c_a`)
- Window: turns 0/2/3.
- Open while: `transfer_window_missed` false.
- Earned by: "inspects signs of activity at the loading docks".
- Commits: `facility_proof`.
- Exact: "$player finds electrical load, fresh air from the vents, and signs of recent work. The freight terminal is still running. $theorist says, "Get down behind the pallets. Something is backing up to the ramp.""

**B. The van at the ramp** (`sl_1c_b`)
- Window: turns 0/2/3.
- Open while: `facility_proof` true, `transfer_window_missed` false, `captives_confirmed_alive` false. B closes once the van is in view, so a waiter gets beat V instead.
- r1, earned by "watches the van, the ramp or the captives".
  - Commits: `captives_confirmed_alive`.
  - Exact: beat V's text from "A transfer van backs up ..." onward, word for word. That is everything except V's first sentence.
- r2, earned by "searches the ramp or the captives for $friend".
  - Commits: `captives_confirmed_alive`, `friend_possible_sighting`.
  - Exact: "$player searches the ramp for $friend. The captives come down it in long grey sleeves and grey blankets, hoods up, groggy but alive, every face turned to the concrete. Their stenciled numbers sit under the folds of their hoods. Near the top one captive stumbles, and for a moment her blanket lies flat under the floodlight: $designation_group-06. The woman right behind her keeps her hood up and her head down. $player's hand goes to her watch. [WARNING]"
- **[WARNING]** is $theorist's warning. V, B-r1 and B-r2 all end with it, word for word: "$theorist says, "Every guard is on the ramp. We could take the service entrance now. But if someone you came for is in that line, she needs to know you are here. Your watch in her hand would tell her. Your call. If you go, crawl along the pallets to the last one. If they see you, we lose the entrance.""

**C. The transfer window** (`sl_1c_c`, the incident's choice)
- Window: turns 0/3/4.
- Open while: `facility_proof` true, `captives_confirmed_alive` true, `transfer_window_missed` false.
- r1 "reach her", earned by "crosses to the hooded woman, reaches or touches her, or puts something into her hand".
  - Its `when` adds `crossing_heard` false.
  - Commits: `possible_friend_reached`, `facility_infiltration_needed`, `friend_possible_sighting`.
  - Exact (default, turns 3 and 4): "$player waits for the nearer guard to look toward the van, then creeps along the back of the pallets to the last one and crosses the few open steps. She pulls off her birthday watch, engraved on the back, and presses it into the hooded woman's hand. The fingers close on it by reflex. The hood does not turn, and the woman walks on with her head down as the watch slides up the long grey sleeve. A shout goes up as $player drops back into cover. $theorist grips her shoulder. "It is with her now. When she gets a chance to look at it, I hope she knows. They saw movement, so the entrance is gone. We pull back and find another way in.""
  - Exact (near miss, `text_when: [ramp_closing_warned]`): "Under the roar of the engine, $player crawls to the last pallet and crosses the open steps. She presses her birthday watch, engraved on the back, into the hooded woman's hand. The fingers close on it by reflex, and the woman walks on without turning. The nearer guard starts to turn. $theorist slams his palm against the service door, and the guard swings toward the noise. $player drops back behind the pallets. $theorist crouches beside her, breathing hard. "I gave them the door instead of you. The watch is with her. I hope she gets a chance to look at it. We pull back and find another way in.""
- r2 "secure route", earned by "asks $theorist about the transfer route or opens the service entrance with the $route_clue.noun".
  - Commits: `service_level_access_known`, `possible_friend_unreached`, `facility_infiltration_needed`, `trust_theorist`.
  - Exact: "$theorist explains the transfer route and opens the service entrance with the $route_clue.noun. Behind them the last captives go down the ramp, and $player never sees where the hooded woman goes. $theorist says, "We have an approach. Now we need to prepare.""

**D. The sweep closes in** (`sl_1c_d`, the recovery)
- Window: turns 0/6/10.
- Open while: `transfer_window_missed` true, `captives_confirmed_alive` true, `possible_friend_reached` false, `service_level_access_known` false.
- Earned by: "follows $theorist through the service entrance as the sweep closes in".
- Commits: as C-r2, plus `terminal_sweep_closing`.
- Exact: "$theorist leads $player through the service entrance. He shows her the service approach. The ramp door is shut, and the hooded woman is somewhere behind it. The sweep closes in. $theorist says, "We have to pull back. We can prepare now that we know the approach.""

**E. Water at the dock** (`sl_1c_e`)
- Window: turns 0/2/4.
- Open while: `transfer_window_missed` false, `emergency_water_label_read` true.
- Earned by: "inspects the water pallets, their bottles or their label".
- Exact: "The pallets carry the county label on every bottle, and the lot number matches the one on the thermos in the park."
- Fun job: the payoff of the park thermos plant.

**F. He watches the door** (`sl_1c_f`)
- Window: turns 0/2/4.
- Open while: `facility_proof` true, `transfer_window_missed` false.
- Earned by: "watches $theorist while the guards work the ramp".
- Exact: "$theorist says only, "Somebody has to watch the door.""
- Fun job: a clue to his past.

**G. The same statement** (`sl_1c_g`)
- Window: turns 0/2/4.
- Open while: `transfer_window_missed` false.
- Earned by: "listens to the air vents, the speaker or the sound from below".
- Exact: "Under the hum of the vents, a speaker below plays the emergency statement from the park, word for word. Nobody on the line looks up at it."

**H. The last line** (`sl_1c_h`)
- Window: turns 0/3/4.
- Open while: `captives_confirmed_alive` true, `transfer_window_missed` false, `designation_compared` false.
- Earned by: "compares the number she saw on the ramp with $friend's $coded_clue.noun, or reads the $coded_clue.noun again at the ramp".
- Commits: `designation_compared`, `friend_possible_sighting`.
- Exact: "$player unfolds $friend's sequence. Its last line, underlined twice, reads $friend_designation."
- Fun job: certainty costs a turn and settles nothing.

**I. Heard** (`sl_1c_i`, the calling-out mistake)
- Window: turns 0/3/4.
- Open while: `captives_confirmed_alive` true, `service_level_access_known` false, `transfer_window_missed` false.
- Earned by: "calls or shouts out loud to the hooded woman".
- Commits: `crossing_heard`.
- Exact: "The engine and the vents blur the words. The hooded head jerks up at the sound, then a guard shoves the woman on down the ramp and walks toward the pallets, and $player lies flat. His boots stop on the other side of the stack. Then the van's horn calls him back. The guards hurry the last captives down. $theorist's hand is shaking on her arm. "They heard a voice. Nothing more, I hope. But they will search here now. The service entrance is our only way in, and we have to go before the sweep.""

---

## FACTS (deliveries; cue and nudge lines stay with their fact)

| Fact | Must convey (`1C.match.yaml`, any word per group) | Cue | Nudge | World effect (`on_assert`) |
|---|---|---|---|---|
| facility_proof | [fresh tire tracks / humming air vents / heavy electrical service / recent tire tracks / working air vents / electrical load] + [active facility / underground complex / site remains active / the terminal is operating / working facility / operation beneath the terminal] | $theorist says, "Check the loading docks for signs of activity." | none | none |
| captives_confirmed_alive | [dock ramp / the ramp / transfer van / the van] + [captives are alive / prisoners are alive / living captives / they are alive / alive and walking] | $theorist says, "Get down behind the pallets. Something is backing up to the ramp." | none | player → loading_docks "crouched behind the water pallets"; hooded_woman → loading_docks "at the top of the dock ramp, right behind the stumbling captive" |
| possible_friend_reached | [watch] + [hand / hooded woman / woman on the ramp / her hand] | none | none | player_watch → hooded_woman "up her long grey sleeve" |
| service_level_access_known (`scene: 2A` delivery) | [$theorist / $theorist's help] + [transfer route / service entrance] | none | "$theorist keeps glancing at the service entrance while every guard works the ramp." (a 2A line; never eligible in 1C) | none |

Fallback texts stay exactly as in `1C.yaml`. They are shown only when the reply fails to convey the fact.

No 1C nudge line can show. The incident stays open until a choice ends the scene, and open incidents block nudges. Nudges start at the scene's nudge turn (8), after the door. The timed lines carry 1C's pointers.

Facts with no delivery, as in source:
- `transfer_window_missed` and `crossing_heard` both move hooded_woman and captives → holding_block "taken down behind the ramp door".
- No world effect: `theorist_urges_retreat`, `friend_possible_sighting`, `possible_friend_unreached`, `facility_infiltration_needed`, `dock_water_matched`, `theorist_watches_door`, `line_broadcast_heard`, `terminal_sweep_closing`, `designation_compared`, `ramp_closing_warned`, `crossing_signal_given`.

## TIMED EVENTS (word for word, appended after the reply; one line per turn)

`at_turn` means "at or after this turn in the scene". Every 1C beat has a `false` condition, so the game decides it after the reply.

| Beat | Turn | When (all) | Sets | Text |
|---|---|---|---|---|
| V `van_arrives_1c` | 2 | captives_confirmed_alive F, transfer_window_missed F | facility_proof, captives_confirmed_alive | "An engine growls beyond the loading docks, and $theorist pulls $player down behind the water pallets. A transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number under the fold. $player checks her watch without thinking. [WARNING]" |
| G `crossing_signal_1c` | 3 | captives_confirmed_alive T; possible_friend_reached, service_level_access_known, transfer_window_missed, crossing_heard F | crossing_signal_given | "The van's back doors bang shut, and the nearer guard turns to shout at the driver. $theorist leans close to $player, his hand tight on her sleeve. "I watched you in that park. You can move when you have to. Go now, while his back is turned. Put it in the hand you choose and come straight back. Say nothing. If he turns, I will give him something else to look at."" |
| `heard_closes_window_1c` | 4 | crossing_heard T; transfer_window_missed, possible_friend_reached, service_level_access_known F | transfer_window_missed | (silent: `say: []`) |
| W `ramp_closing_1c` | 4 | same as G | ramp_closing_warned | "The van's driver starts the engine for the drive out, and the roar fills the dock. Only a few captives are left at the top of the ramp, and the nearer guard turns toward the pallets before he looks away. $theorist whispers, "The engine will cover you. Whoever you are thinking of is still up top. This is the last chance."" |
| D `transfer_window_1c` | 5 | captives_confirmed_alive T; possible_friend_reached, service_level_access_known, transfer_window_missed F | transfer_window_missed | "The last captive goes down the ramp, and the ramp door rolls shut behind the line. $theorist says, "That chance is gone. We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep."" |
| S `transfer_nudge_1c` | 6 | transfer_window_missed T, facility_infiltration_needed F | theorist_urges_retreat | "A siren sounds somewhere below. The sweep is coming closer. $theorist grabs $player's arm. "We are almost out of time," he says. "The service entrance is still open. Follow me through it, or we leave with nothing."" |
| X `transfer_withdrawal_1c` | 8 | same as S | facility_infiltration_needed; delivers `k_bridge_1c_infiltration` | "The sweep reaches the loading docks. $theorist pulls $player back from the pallets. "We are leaving. Now," he says. They slip out the way they came, with no route. $theorist says, "We will have to find another way in."" |

Fun job of G and W: they plant and pay off. G promises "something else to look at", and the near miss pays it off with "I gave them the door instead of you". These are exact lines, so they stay exact.

## CARRIED FORWARD (unchanged, exact)

- **1A plant:**
  - `player_watch` placement: "on $player's wrist, a birthday gift from $friend"
  - catalog description: "A steel wristwatch, a birthday gift from $friend, engraved on the back: Right on time. Always."
- **2A entry additions:**
  - when `possible_friend_reached`: "$player's wrist is bare where her watch used to be. Somewhere past this gate is the hooded woman who has it."
  - when `service_level_access_known`: "$theorist knows the service approach. If they get past this man, he can take them around the second checkpoint."
- **3A payoff.** It appears in both `sl_3a_a` reached entries, right after "...above an intake tag stamped $friend_designation.": ""When I could finally look at it, I turned it over and knew it was the watch I gave you," $friend says. "I knew you were close.""
- **Removed from this list:** the 3C "unopened file" line. It is 3C's own delivery fallback, and no 1C fact feeds it.

## Kept from 2026-12-10 (owner decisions)
- Cue and nudge lines stay with their fact.
- The identity secret is a character-level matter, not a scene one. Today it is carried by `friend`'s protection and `leak_terms`. Scene-bound unknowns stay in the scene section.
- No new "withheld until" field. The identity stays withheld through `protected_entities` and the per-claim `leak_terms`.

---

## NARRATOR BRIEFING: how the model is told to read the render

What today's request really sends. This comes from a free render of the 1C entry snapshot, with a fake model and "Watch the ramp." each turn. Each command was its own line, which is `run_draft_line`'s default when no `line_index` is given. No caller outside the harnesses uses the new turn yet. The step4 harnesses put a sample's commands on one line, so their frozen payloads (for example `m7-1cd`) also carry earlier prose in `Just shown` and EARLIER IN THIS LINE. A line-by-line test must use the same line rule as the baseline it compares against.
- No situation, Place text, pressure, outline, brief or wants are sent.
- No storylet or beat text is sent before the reply.
- After turn 1, nothing of the earlier prose is sent. `Just shown` covers only the first command of the scene.
- From turn 3 on, the turn 2 van exists in the request only as two `Known:` lines.
- G and W never reach a later request.

So the form's lists are new lines. The trial must count them as content changes, not layout changes.

Briefing lines. These go in the system prompt, each sent only on turns that carry the matching list. Plain words, one idea each:

```
STANDING FACTS are true in this scene now. Use them as background.
ALREADY SHOWN is what the player has already read. Do not tell it again.
Do not retell it in other words.
NOT KNOWN YET is what nobody here knows yet. Do not say it.
Do not let any character guess it.
If the player asks, the answer stays unclear.
AFTER YOUR REPLY is text the game adds after yours. Do not write it yourself.
Do not contradict it.
```

There is no HAPPENS NOW list. Nothing in 1C is certain before the reply. The reply earns storylets, and the game decides beats after the reply. The fair version of that list is AFTER YOUR REPLY (decision 9). It lists the earned-beat texts as OPPORTUNITIES do today, plus a short note of a timed line that is already due.

Rendered example. This is the turn 3 request for a player who waited through V. Today's lines are kept, the new lines are marked "+", and variables are left unresolved:

```
CHARACTERS:
- hooded woman. Place: loading docks. State: free. An unidentified captive on the dock ramp, hooded, head down, and silent.
- $player. Place: loading docks. State: free. (catalog bio)
- $theorist. Place: loading docks. State: free. State: conscious. (catalog bio)
SCENE:
- Place: loading docks.
+ STANDING FACTS:
+ - A row of water pallets runs along the dock edge. It ends a few steps from the top of the ramp.
+ - The captives are alive. Only one blanket number has shown: $designation_group-06.
- Known: $player finds electrical load, fresh ventilation, and recent work that prove the abandoned terminal is still operating.
- Known: Guards walk living, sedated captives down the dock ramp; one stumbling captive's blanket reads $designation_group-06.
- Known: The regional facility is the immediate, dangerous destination.
+ ALREADY SHOWN:
+ - (excerpt) $theorist said, "Your call. If you go, crawl along the pallets to the last one. If they see you, we lose the entrance."
+ NOT KNOWN YET:
+ - The number under the hooded woman's hood.
+ - Whether the blanket numbers run in order.
- $player has handwritten number sequence. (custody lines as today)
THINGS: / PLACES: / OPPORTUNITIES: / PLAYER:  (exactly as today)
```

Mapping:

| Form part | Rendered as |
|---|---|
| Cast (world people only) | CHARACTERS rows, from the world and catalog bios, as today |
| Place, Standing facts | SCENE: STANDING FACTS (new) |
| Claim `says` of earned beats | SCENE: Known lines, as today (keeps the says text) |
| Earlier beat and timed texts | SCENE: ALREADY SHOWN (new; decision 8) |
| Not known yet | SCENE: NOT KNOWN YET (new; plain words only) |
| `earn_when` | OPPORTUNITIES, as today |

**Fun lens.**
- Richer:
  - The pallet row and Brandon's "Your call" reach the model on the turn the player decides. Today the model writes turn 3 knowing only two summary lines.
- Flatter, if done wrong:
  - a Place paragraph restated every turn
  - a NOT KNOWN YET line that names the mystery too baldly, and so draws the model to it
- The double telling of the handoff exists today: the model's prose and the appended text both narrate it. The form does not fix it.

---

## Files touched per story update, today vs the form

What a worker must do today:
- Edit source through the story CLI.
- Run `python -m storygame.runtime.sync_derived`. One command regenerates:
  - `entry/fingerprint.json`, which hashes every source file, so it changes on any edit
  - the 9 `entry/*.json` snapshots, which change only when entry world state changes
  - `step4-run/dry/payloads.jsonl`, `m6`, `m7`, with `dry-run.md` and `summary.json`; only `dry/payloads.jsonl` holds 1C cases, S-1C-first and S-1C-second
  - `frozen-sha256.json`
  - the schema pin in `tests/test_package_view_scope.py`
  - `.plans/qualification/coverage-ledger.md`
  - `tests/shard_durations.json`
- Not in `sync_derived`:
  - `tests/golden/continuity_universe.json` (`scripts/story_golden.py --write`), which holds storylet and knowledge counts
  - the m7-1c* proof payloads (`m7-1c`, `-1cb`, `-1cc`, `-1cd`). They hold 1C beat text (V's warning, G, W) in `Just shown` and EARLIER IN THIS LINE, so they go stale silently.

**Evidence from git history.**
- `5e409332`, a V-sentence edit, touched 14 files:
  - the source
  - 9 snapshots, from before the fingerprint moved out of them
  - `dry/payloads.jsonl`, `dry/m7-1c/payloads.jsonl` and `frozen-sha256.json`
  - a plan file
- Since `980ba914` (12-12), an edit that no frozen case reads is 2 files: source plus fingerprint. Examples: `8627acda` (catalog) and `72299239` (2B).

**Phrases grepped in the frozen payloads and in `tests/`:**

| Phrase | Synced frozen files | Proof-only files | Tests |
|---|---|---|---|
| the warning, "I watched you in that park", "The engine will cover you" | none | `m7-1cd` | none |
| "An engine growls" | none | `m7-1c`, `-1cb`, `-1cc`, `-1cd` | none |
| "engraved on the back" (catalog description) | `dry/payloads.jsonl`, `dry/m7` | | `test_1c_clock`, `test_richer_3a` |
| "ending a few steps from the top" (placement) | `dry/payloads.jsonl` | | `test_delivery_restatement` |
| "That chance is gone" | | | `test_1c_clock`, `test_1c_stall_exit` |
| "slams his palm" | | | `test_1c_clock` |
| "the watch I gave you" | | | `test_richer_3a` |

Most tests read text by address (`story_text("beat:...")`), so these phrase checks are the exceptions.

| Edit (1C) | Hand edits today | Hand edits with the form | Regenerated (same either way) |
|---|---|---|---|
| Reword $theorist's warning | 3 records in `1C.yaml` (V, B-r1, B-r2); 0 tests | 1 record, if texts can include a shared line (decision 1) | fingerprint; the `m7-1cd` proof goes stale (not synced) |
| Move the number from the blanket to a wristband | `1C.yaml`: 21 text records. They are the brief, 3 outline details, outline prose, the `captives_confirmed_alive` fallback, the `designation_compared` purpose, 2 placement texts, V, B `pressure_role`, `possible_realizations` and `protected_boundary`, B-r1 and B-r2 `says` and `text`, and H `participants`, `possible_realizations`, `protected_boundary` and `intent`. Also 5 claims in `1C.match.yaml` (`blankets in order/sequence` leak terms in 3 claims, plus `blankets` / `blanket numbers` / `stencils` evidence), 1 catalog item (`blanket_stencils` name and aliases), and 4 tests to review (`test_richer_1c`, `test_late_scene_repro`, `test_1c_clock`, `test_delivery_echo`). | `1C.yaml`: 20 records, because B-r1 includes V. With decision 2, 9 records: V, B-r2 text, 2 `says`, 2 placements, the fallback, the purpose and 1 standing fact. Match, catalog and tests are unchanged. | fingerprint, `entry/1C.json`, `dry/payloads.jsonl`, `dry-run.md`, `summary.json`, `frozen-sha256.json`; 4 proof payloads stale |
| Add a clue (new thing and storylet) | catalog item; `1C.yaml` items, placement, fact, reveal and claim, `order.knowledge`; `1C.match.yaml` claim; a new test; golden (by hand) | 2 fewer if items and order are derived (decision 4) | fingerprint, snapshots, schema pin, ledger, shard durations, frozen files if the thing is visible |
| Change a timed beat's text | 1 record; tests only if the beat is G, W or D ("That chance is gone": 2 tests) | 1 record | fingerprint; proofs stale |
| Change a timed beat's turn | 1 record; maybe SL-1C-D's conditions (loader recovery rule); `test_1c_clock` turn asserts | same | fingerprint |
| Add a nudge line | 1 record (`delivery.nudge_text`); it never shows in 1C | same | fingerprint |

**Honest size.**
- The form saves hand edits only where today's source says one plot fact many times: the warning, and the number, hood and row. Even there, decision 2 is needed to go from 21 to 9.
- The leak and match terms, the catalog and the tests stay where they are.
- Derived files are already one command, and the form cannot reduce them. The golden and the 4 proof payloads sit outside that command.
- Building the form itself needs new loader fields: `scene_fields.py`, `l1_scene.py` rules, `convert.py`, models, the loader and `test_scene_field_registry`.

---

## Gaps between the form and today's data

The form keeps every item below as-is in a side block, unless marked otherwise.
1. **Timed beats** (`at_turn`, meaning at or after; `when` facts set T/F; `sets`, `delivers`, `verbatim`; the silent `say: []`; two turn-4 beats with exclusive `crossing_heard`): side block, in the TIMED EVENTS table.
2. **Storylet guidance** (`window`, `available_while`, `boundaries`, all `notes`, `from_outline`, ids, titles): side block. The notes are compiled into the package but not sent in the new turn. They are kept because they record the author's intent.
3. **Variants** (`commits`, `helps_exit`, `outcome`, `claim_id`, `entities`, `reach`, `relevance`, `audience`, `voiceable`, `repeatable`, `when`, `text_when`): side block. `says` feeds today's `Known:` lines, so it must stay its own field.
4. **`1C.match.yaml`:** `aliases`, `action_evidence`, `must_convey`, `leak_terms`. Untouched by the form, so the leak guards stay whole.
5. **shown_once / recalled_by:**
   - Neither field exists in 1C.
   - Repeats of `Known:` lines are governed by `rested_ids` and `KnowledgeProjector.recalls`.
   - ALREADY SHOWN must use the same rule, or the render drifts.
6. **Pressure moments:** none in 1C. **Wants:** loaded, but I found no runtime reader. Header block.
7. **Placements.** World data with exact text. The Place paragraph must render from `situation` plus placements, not be a second copy. If it were a second copy, it would add an edit site.
8. **`situation`.** Sent by the old turn path (`scene_frame`) and scanned by the loader leak check. Never sent by the new turn.
9. **Threads:** none in 1C.
10. **Incident `i_1c_freight_transfer`:** reveal C, outcomes r1/r2, recovery D, missed window D-beat, `observed_by`, successor `t_1c_2a`. The loader requires the recovery storylet to carry the missed-window beat's conditions. Side block.
11. **Other side-block items:** bridge `bridge_1c_infiltration_needed`, whose claim is "Direct observation is no longer enough; the facility must be entered."; exit `t_1c_2a`; entry text and `entry_claims`; `order.knowledge`, `items`, `setting`, `prop_pool`, `scripted_opening`.
12. **`brief` and `outline`.** Kept for authors. Pre-existing clutter, not fixed here: the 1C.3 prose and SL-1C-G's `pacing_window` carry leftover Scene 2 headings.
13. **Deliveries:**
    - `cue_text`: I found no reader of it in the new turn. The old path reads it in `recent_cue.py` and `engine.py`. The new turn sends goal cue lines instead.
    - The `nudge_text` for `service_level_access_known` belongs to 2A.
14. **Guards.** No 1C entity. A cast line would describe people the world does not track. Needs a decision.
15. **Pre-existing leak, not fixed silently.** From turn 1, PLACES lists "dock ramp. People: detention captives. Things: stenciled numbers" before any van.

**Would make the trial unfair** (the render differs by more than layout):
- (a) Having the narrator write beat texts in place of the appended word-for-word texts. That also lowers quality.
- (b) Sending a timed line before the reply that the reply could cancel.
- (c) New content from STANDING FACTS, ALREADY SHOWN and NOT KNOWN YET, or a guards line.
- (d) Added bytes pushing a request past the 12 KB limit, which trims invented things.
- (e) Any hidden value in NOT KNOWN YET.

For a fair test of (c): compare the form against today's request with the same lines added, so only the layout differs.

## Render check (today's 1C request → its source in the form)

| Request section and line | Built from today | Source in the form | Changes on purpose? |
|---|---|---|---|
| System: instruction lines | `instruction_lines` flags | unchanged | adds the briefing lines (new) |
| System: goal cue lines | `choose_cue` | unchanged | no |
| System: example and reply format | `EXAMPLE`, `_reply_format` | unchanged | no |
| CHARACTERS rows | world `scene_view` and catalog bios | Cast, read from the world | only if decision 10 or 11 adds lines |
| SCENE: Place | world area name | unchanged | no |
| SCENE: Outline goal | only when off route | unchanged | no |
| SCENE: Pressure | only if it differs from the objective (never in 1C) | unchanged | no |
| SCENE: Just shown | the entry text on the scene's first command, else prose from earlier on the same line | entry text and records | no |
| SCENE: STANDING FACTS | (none) | Place and Standing facts | **yes, new** |
| SCENE: Known lines | claim `says` | variant `says` | no |
| SCENE: ALREADY SHOWN | (none) | earlier beat texts | **yes, new** |
| SCENE: NOT KNOWN YET | (none) | Not known yet | **yes, new** |
| SCENE: custody and Remembered | world | unchanged | no |
| THINGS | world, placement text, catalog description | Place placements | no |
| PLACES | world travel | unchanged | no |
| EARLIER IN THIS LINE, OPEN THREADS, REPAIR, PLAYER | records, threads | unchanged | no |
| OPPORTUNITIES | `earn_when` of offered reveals | beat "Earned by" | no |
| After reply: storylet, beat and nudge text | appended word for word | unchanged | no |

---

## Owner decisions

Largest consolidation first, then what the form cannot reach, then the trial's fairness and fun. Each is a yes/no question.
1. Should a shared line ($theorist's warning) be written once and included in V, B-r1 and B-r2? This needs a loader change.
2. Should the scene section be the one place for facts that today repeat across outline, brief, notes, `says` and placements (the number, the hood, the row)? Every authored text would still be kept.
3. The form cannot reduce derived files. Should `scripts/story_golden.py --write` join `sync_derived`, so one command refreshes every derived file?
3b. Should `sync_derived` also rebuild, or clearly retire, the m7-1c* proof payloads, which go stale on every 1C beat-text edit today?
4. Should the `items` list and `order.knowledge` be built from the records instead of being listed by hand?
5. Should every storylet and beat text stay appended word for word by the game, with no narrator-written beats?
6. Should the request carry a Place paragraph built from `situation` and placements, which it does not carry today?
7. Should Cast and Standing facts be read from the world and from facts, instead of from a hand-written `when:` on each entry?
8. Should the earlier beat texts (V's warning, G, W) be carried into ALREADY SHOWN on later turns?
9. Should the narrator be told before the call which timed line the game will add after its reply?
10. Should the request add a 1C voice line for $theorist?
11. Should the guards become a tracked group in 1C, rather than living only in the texts?
12. Should NOT KNOWN YET use plain words only, never a hidden value or leak term?
13. Should the 3C line stay dropped from CARRIED FORWARD?
