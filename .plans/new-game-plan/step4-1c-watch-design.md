# Step 4: 1C watch handoff, scary but possible

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-12; **fun pass added the same day**, every changed section is marked **[fun pass]**; **owner corrections applied after it**, marked **[fix]** and **[fix2]** (the watch is Michelle's gift to Kr): the woman never perceives Kr at the handoff, and the payoff moves to when she can look at the watch). Builds on the [1C clock design](step4-timing-design.md): the van arrives at turn 2, the door shuts at turn 5, the choices close after the door, and one timed line shows per turn. No story source, code or test was changed. The free probes used are listed under [evidence](#evidence-free-probes-run-for-this-design).

## The goal, in the owner's words

Brandon knows why Kr wants to reach the hooded woman. If it is Michelle, the watch should tell her that Kr is there. **[fix]** She is hooded so that she will **not** know at the handoff. She finds out only when she can look at the watch, after she has been moved to her new place. He also knows the watch is worth a risk. The crossing should feel dangerous. It should work if Kr picks a good moment, and fail only if she is too late or makes a clear mistake.

## Fun design [fun pass, new section]

Fun is built into each turn, not checked at the end. Every detail below has a job: it plants something, pays something off, gives a clue or sets the mood. Nothing is added just to fill space. No new item, person or place is added.

### Turn by turn, 2 to 6

| Turn | What Kr sees and hears (job) | What she must decide |
|---|---|---|
| 2 (V) | Floodlight, the 06 stumble (clue), the hooded woman with her head down, unable to see past the fold (mystery). Kr checks her watch without thinking (plant). Brandon leaves the call to her (stakes). | Take the entrance now, or try for the woman. Compare the numbers first (SL-1C-H costs a turn and still settles nothing), or move. |
| 3 (G) | The van's doors bang (clue: noise covers movement). The nearer guard turns to shout at the driver (an opening). Brandon's hand is tight on her sleeve (fear). He promises "something else to look at" if the guard turns (plant). | Go on his word, which is the clean crossing. Or spend the turn checking the number, or take the route. |
| 4 (W) | The engine roars for the drive out (clue: cover). The guard looks straight at the pallets, then away (near miss). Only a few captives are left (clock). | Go now under the engine noise, which works but is a close call. Or let her go. |
| 5 (D) | The ramp door rolls shut (loss). | Follow Brandon through the riskier entrance, or stay. |
| 6 (S) | A siren, and Brandon's grip on her arm (pressure). | Follow him now, or leave with nothing at turn 8. |

**The real choices, and what each one costs:**
- **When to go.** The texture depends on timing; whether it works does not. A handoff on turn 3 or 4 is the clean crossing. A handoff on turn 5 is the near miss: the guard turns, and Brandon slams his palm against the service door to pull the guard's eyes away. That spends the entrance he wanted, to save her. Both work. The later one costs Brandon, and the player sees it.
- **Check the number first, or trust the hunch.** Reading Michelle's sequence again (SL-1C-H) burns the clean turn and still proves nothing: the last line reads 07, and nothing says the blankets run in order. Certainty is not on offer. Time is the price of trying.
- **Whether to make a sound.** [fix] A silent handoff is safe. A word out loud is the mistake (SL-1C-I). The woman gives no sign either way, so Kr has to trust that the watch will speak for her later.
- **The watch or the route.** This is the scene's original fork, unchanged.
- **How to cross.** Crawling along the pallets is the authored way. A player who says "Run across to the hooded woman." still succeeds; the narrator colors it. There is no hidden rule, so the outcome stays fair.

### The payoff [fix: rewritten]

**At the handoff she perceives nothing of Kr.** A small object is pressed into her hand. Her fingers close on it by reflex. The hood does not turn, and she walks on. There is no squeeze back, no head turn and no "she knows". What Kr gets at that moment is the risk survived and the watch gone from her wrist. Brandon says it plainly: it is with her now, and he hopes she gets to look at it.

**The plant, so the later recognition is earned. [fix2]** The watch is Michelle's birthday gift to Kr. That fits 1A, where the wall calendar has Saturday circled "K, lemon cake" because it is Kr's birthday (`1A.yaml:531`). No source says anything else about the watch or about how they met, so nothing contradicts it. Three small changes, no new item:
- Catalog `player_watch` `description`: "A steel wristwatch, a birthday gift from $friend, engraved on the back: Right on time. Always." The catalog uses the `$friend` form, as the 1C and 1A sources do.
- 1A placement `player_watch` `text`: "on $player's wrist, a birthday gift from $friend" (today: "on $player's wrist"). This is the visible plant, sent with the watch in 1A, where she is named freely. The 1C placement text stays "on $player's wrist".
- Both 1C success texts call it "her birthday watch, engraved on the back". This never names who the hooded woman is. A player who saw 1A knows whose gift it is.

**The payoff: in 3A, the first time the player can see her.** The story already confirms her there. Checked against the source:
- 2A opens on "$player's wrist is bare where her watch used to be. Somewhere past this gate is the hooded woman who has it." (`2A.yaml:43`). This keeps the question open.
- 3A's beat `watch_with_friend_3a` puts the watch "on $friend's wrist, under her sleeve" (`3A.yaml:165-216`).
- In both reunion variants of `sl_3a_a` (the `possible_friend_reached` `text_when` entries) the text reads: "$player's watch is on her wrist, above an intake tag stamped $friend_designation."
- No scene between 1C and 3A shows Michelle's side, and the plot gives the confirmation to 3A. So **no new beat is needed. Only one added sentence in the two 3A entries.** Add it right after "...stamped $friend_designation.":

> [fix2] "When I could finally look at it, I turned it over and knew it was the watch I gave you," $friend says. "I knew you were close."

This is the moment she learns Kr was there, told in her words, in her new place. It explains the watch on her wrist that the existing text already shows. It needs no new fact: `possible_friend_reached` already chooses these entries. The unreached entries do not change.

**What else changes after a success:**
- Brandon has just risked the entrance, or in the near miss spent it, for an object whose effect neither of them can see. That is his first choice of her goal over his plan.
- The player carries the open question through 2A and 2B: did it reach the right hand, and will she understand?

### Failure texture

| Failure | What it looks and feels like | Kr keeps | Kr loses | Plot holds? |
|---|---|---|---|---|
| Calls out (SL-1C-I) [fix] | The engine and the vents blur the words. The hooded head jerks up at the sound, startled, and sees nothing past the fold. Then a guard shoves her on and walks toward the pallets. Kr lies flat while his boots stop on the other side. The van horn calls him back. The door shuts early. | Her watch. Brandon's riskier route (SL-1C-D). | The handoff, the woman, the safe entrance. The sweep comes sooner. | Yes. Same as the missed window. 3A uses its text without the watch. |
| Too late (turn 5 door) | D, unchanged: the last captive goes down, and Brandon says "That chance is gone." A turn 6 try gets the engine's plain "That is out of reach." | The watch and the riskier route. | The woman. | Yes. Unchanged path. |
| Drops or throws the watch | The world tracks where it lands. If it lies in the open, she can crawl out for it before the door; that is a near miss she makes herself. If it is left, it stays at the terminal. | The route. A retry, if the door is still open. | Possibly the watch itself. Then 2A's bare-wrist line does not show, and 3A has no watch. | Yes. Both are keyed on `possible_friend_reached`. |

### Brandon is part of the tension, not a timer

- **Fear:** his hand is tight on her sleeve at G. He is breathing hard after the near miss.
- **Bargain:** at V he lays out the price ("If they see you, we lose the entrance") and says "Your call."
- **Trust:** at G he says "I watched you in that park. You can move when you have to." He did watch her there in every 1B path; he is "the man watching $player".
- **Choosing to help:** at G he promises to draw the guard's eyes if needed. At the turn 5 near miss he does it, and gives up his route to cover her.
- **[fix] After a success** he does not claim the woman knows anything: "It is with her now. When she gets a chance to look at it, I hope she knows."
- **After a mistake** [fix] he does not blame her, and he does not claim anyone understood: "They heard a voice. Nothing more, I hope."
- **Neutral about who she is throughout:** "someone you came for", "the hand you choose", "whoever you are thinking of".

### Pacing

- The window is still turns 3 to 5, with one timed line per turn. Choosers leave 1C at turns 3 to 5 and waiters at 8, as before, so the two-hour budget is unaffected.
- Lengths in words, roughly:
  - V is about 170, almost all approved text. It is long, but it is the scene's big reveal.
  - G is about 75, W about 55, the mistake text about 95, and the success texts about 105 and 115.
  - On the success turn the player reads the model's own prose and then the success text. Neither G nor W shows on that turn.
- **Too long?** G is at the limit for a turn line. If the owner wants it shorter, cut the park sentence first.
- **Flat spot:** a free probe showed the model's prose and the appended success text both narrate the handoff, so the moment is told twice. This happens today too. It is an engine matter, not fixed here.

### Verdict: what was flat, and what changed

**Flat in the first design:**
- One success text for every moment.
- The hope never landed on the page. [fix] The fun pass tried to land it at the handoff, but that broke the reason she is hooded; it now lands in 3A, where it is earned.
- Brandon's go signal was a stopwatch.
- The turn 4 guard glance had no consequence.
- The mistake text had Brandon repeat the door line.
- The only real decision was which turn to type the command on.

**Changed:**
- [fix2] The watch is Michelle's birthday gift to Kr, engraved on the back. The payoff is her line in 3A, when she has finally looked at it.
- A separate near-miss version for turn 5, where Brandon pays the price.
- Brandon's fear, trust and bargain, with a plant at G that pays off at turn 5.
- A mistake with texture: a startled head turn at a voice, boots at the pallets, the horn.
- Clues that teach timing (noise covers movement).
- The number check as a real cost in time.

## Why it reads as impossible today

1. **The engine refuses it.** `World.can_reach` (`packages/worldkeeper/src/worldkeeper/model.py:1575-1619`) needs the actor and the target in the **same** area. A child area does not count. At 1C entry, Kr and Brandon stand in `freight_terminal`, the hooded woman is on `dock_ramp`, and the pallets are on `loading_docks`. No two of the three share an area. The van beat says Brandon "pulls Kristin down behind the water pallets", but nothing moves her there. So the handoff fails as `out_of_reach` (3 of 3 in proof m7-1cc), and so would a reach for the pallets or the van.
2. **The text forbids it.** The situation puts the pallets "about ten metres from the top of the ramp". Brandon's van line ends "But if they see you cross, we lose the entrance." The model turned those into "too far apart" and "which Brandon warned against", and twice it had Brandon grab her back. Those words came from the model, but our text gave it the reason.
3. **A handoff can land with no story credit.** In a free probe, Kr was moved onto the ramp by hand and then told "Give the hooded woman my watch." at turn 6, after the door shut. The reach was not offered, yet the engine moved the watch to her and the scene stayed in 1C. In today's game this needs the player to walk onto the ramp first (travel there is allowed). The same hole exists at turn 1, before any van, because the woman is placed from scene entry.

## 1. The crossing

**Decision: (b), with a small change to the setting.** The handoff works from the pallets with one command, at the moment the line of captives passes the end of the pallet row. The authored move is the one the text already narrates: Brandon pulls Kr down behind the pallets.

**Why not (a), a separate walk onto the ramp:**
- Brandon is Kr's companion, so the engine would bring him onto the ramp with her (probed: companions follow an authored move).
- The turn 4 line ("the nearer guard turns toward the pallets") and the turn 5 line ("That chance is gone") would be false while she stands next to the woman.
- It needs two turns, and the natural command is "Give ... my watch." In all 3 m7-1cc replies the model wrote only the watch change and never a move. A move in the same turn is untested, and the budget cannot pay to test it.

**Setting change (owner allowed it).** Today the pallets stand alone, ten metres from the ramp, with open dock between. The change makes the pallets a row along the dock edge, ending a few steps from the top of the ramp. The captives step from the van onto the ramp right past the last pallet. Kr crawls behind the row and then crosses a few steps of floodlit concrete. That is believable cover, and the danger is real: the last steps are in the open, under the guards' eyes. The van, the ramp, the clock, the numbers and the plot facts do not change.

**Story-source changes (story CLI only, no engine change):**

| What | Today | New |
|---|---|---|
| 1C `situation`, pallet sentence | "Water pallets stand about ten metres from the top of the ramp. The service entrance is at the freight terminal." | "A row of shrink-wrapped water pallets runs along the dock edge and ends a few steps from the top of the ramp. A steel service entrance is set in the dock wall behind the pallets." |
| 1C outline 1C.2 prose | "so from behind the water pallets, about ten metres away, $player can read none of them" | "so from behind the water pallets $player can read none of them" |
| placement `hooded_woman` | parent `dock_ramp` from scene entry | **no entry placement** (she arrives with the van; see the next rows) |
| placement `water_pallets` text | "shrink-wrapped by the loading doors" | "in a row along the dock edge, ending a few steps from the top of the ramp" |
| placement `service_entrance` | parent `freight_terminal` | parent `loading_docks`, "a steel door in the dock wall behind the pallets" |
| fact `captives_confirmed_alive` | no world effect | `on_assert`: move `player` to `loading_docks`, text "crouched behind the water pallets" (Brandon follows as companion; probed); move `hooded_woman` to `loading_docks`, text "at the top of the dock ramp, right behind the stumbling captive" |
| fact `possible_friend_reached` | no world effect | `on_assert`: move `player_watch` to `hooded_woman`, text "up her long grey sleeve" (the handoff lands even if the reply forgets the change) |
| fact `transfer_window_missed` | no world effect | `on_assert`: move `hooded_woman` and `captives` to `holding_block`, text "taken down behind the ramp door" |

What the changes do:
- **Same area.** After the van is seen, Kr and the woman are both in `loading_docks`, so `can_reach` passes (probed).
- **Too early and too late are real.** Before the van she is not in the world, so her name does not resolve. After the door she is in `holding_block`, which is outside the places Kr can walk to (probed: `reachable_places` is the terminal, docks, ramp, service level and intake bay). `service_level` would not do: Kr could walk down the ramp and hand it over there (probed). A late handoff is refused as `out_of_reach` by the engine's real rule, not a prompt line. This fixes problem 3.
- **The route still works.** The service entrance moves to the docks. Without that, moving Kr to the docks would put the entrance out of her reach (probed), and the route branch could be refused. It also gives SL-1C-F's line, "Somebody has to watch the door.", a door right behind them.
- `captives` stays on `dock_ramp` while the window is open. No new item, person or area is added.

## 2. Risk and timing [fun pass: the turn 5 row and the mistake row changed]

The 1C clock (turn = player command count in the scene; timed text shows at the end of its turn):

| Turn | Timed text (one line per turn) | Handoff on this command? |
|---|---|---|
| 1 | none | no: no van yet |
| 2 | **V** the van (Brandon's warning, new) | no: the player has not seen it yet |
| 3 | **G** go signal (new beat) | **yes** |
| 4 | **W** last chance (rewritten) | **yes** |
| 5 | **D** door shuts (unchanged) | **yes**, as the near miss (Brandon spends the entrance); a turn 5 handoff beats the door (probed; D does not follow it) |
| 6 | **S** siren (unchanged) | no: she is in the holding block (`out_of_reach`) |
| 8 | **X** withdrawal (unchanged) | no |

A player who calls up the van at turn 2 (SL-1C-B) gets the same window: G, W and D still fire while no choice is made.

**What succeeds.** Any plain handoff or reach in turns 3 to 5: giving her the watch, putting it in her hand, crossing to her, touching her. The owner's earlier rule stands: any reach counts as the watch. There is no hidden roll and no trap turn, so the first honest try in the window works.

**What goes wrong, and what follows.** The story always stays reachable.

| Mistake | How the game knows | Result |
|---|---|---|
| Too late (turn 6 or after) | engine reach rule: she is in the holding block | Refused as out of reach. Brandon's riskier route (SL-1C-D) is open until turn 7. Waiting leads to X at turn 8 and 2A with no route. |
| Calling or shouting to her | new storylet SL-1C-I (its condition is the command's own words) | The woman hears, a guard comes to the pallets and is called back, and the door shuts early (see [failure texture](#failure-texture)). `transfer_window_missed` is set, so the reach and SL-1C-B/C close, D does not repeat, S and X keep their turns, and SL-1C-D (follow Brandon) is offered at once. |
| Throwing or dropping the watch | prose and world only | The watch goes wherever the reply puts it. If it does not end up in her hand, the reach is not earned, and she can still try again before the door. No special rule. |
| Crossing while a guard faces her | not enforced | No guard is a tracked person in 1C, so this stays atmosphere (W's turning guard). Enforcing it would need a new fact with a job. Not recommended now. |

`calls to her` is removed from the reach condition. Today calling out counts as success, which contradicts "calling out is a mistake".

## 3. Brandon's lines (exact text; `$` names as 1C.yaml writes them) [fun pass: every text below changed]

**Lead-in (unchanged, approved):** "An engine growls beyond the loading docks, and $theorist pulls $player down behind the water pallets." No new lead-in sentence is needed; the one allowed slot stays unused.

**Brandon's warning.** This replaces his quote at the end of V, SL-1C-B-R1 and SL-1C-B-R2. All three share it today. The sentences before it stay unchanged.
> $theorist says, "Every guard is on the ramp. We could take the service entrance now. But if someone you came for is in that line, she needs to know you are here. Your watch in her hand would tell her. Your call. If you go, crawl along the pallets to the last one. If they see you, we lose the entrance."

**Go signal.** New beat `crossing_signal_1c`, turn 3. It fires when `captives_confirmed_alive` is true and `possible_friend_reached`, `service_level_access_known` and `transfer_window_missed` are false. It sets a new fact, `crossing_signal_given` ("$theorist told $player the moment to cross had come"), and is verbatim.
> The van's back doors bang shut, and the nearer guard turns to shout at the driver. $theorist leans close to $player, his hand tight on her sleeve. "I watched you in that park. You can move when you have to. Go now, while his back is turned. Put it in the hand you choose and come straight back. Say nothing. If he turns, I will give him something else to look at."

**Last chance.** `ramp_closing_1c`, turn 4. Its sentences are unchanged except one added clause; Brandon's line is new.
> The van's driver starts the engine for the drive out, and the roar fills the dock. Only a few captives are left at the top of the ramp, and the nearer guard turns toward the pallets before he looks away. $theorist whispers, "The engine will cover you. Whoever you are thinking of is still up top. This is the last chance."

**After success, turns 3 and 4** (SL-1C-C-R1 `text`, the default):
> [fix] $player waits for the nearer guard to look toward the van, then creeps along the back of the pallets to the last one and crosses the few open steps. She pulls off her birthday watch, engraved on the back, and presses it into the hooded woman's hand. [fix2] The fingers close on it by reflex. The hood does not turn, and the woman walks on with her head down as the watch slides up the long grey sleeve. A shout goes up as $player drops back into cover. $theorist grips her shoulder. "It is with her now. When she gets a chance to look at it, I hope she knows. They saw movement, so the entrance is gone. We pull back and find another way in."

**After success, turn 5: the near miss** (SL-1C-C-R1 `text_when`, `when: [ramp_closing_warned]`; W sets that fact at turn 4, and only one condition is used, so it is never ambiguous):
> [fix] Under the roar of the engine, $player crawls to the last pallet and crosses the open steps. She presses her birthday watch, engraved on the back, into the hooded woman's hand. [fix2] The fingers close on it by reflex, and the woman walks on without turning. The nearer guard starts to turn. $theorist slams his palm against the service door, and the guard swings toward the noise. $player drops back behind the pallets. $theorist crouches beside her, breathing hard. "I gave them the door instead of you. The watch is with her. I hope she gets a chance to look at it. We pull back and find another way in."

**After a mistake.** New storylet SL-1C-I "Heard", variant r1 `text`:
> [fix] The engine and the vents blur the words. The hooded head jerks up at the sound, then a guard shoves the woman on down the ramp and walks toward the pallets, and $player lies flat. His boots stop on the other side of the stack. Then the van's horn calls him back. The guards hurry the last captives down, and the ramp door rolls shut behind the line. $theorist's hand is shaking on her arm. "They heard a voice. Nothing more, I hope. But they will search here now. The service entrance is our only way in, and we have to go before the sweep."

**After being too late.** D is unchanged: "The last captive goes down the ramp, and the ramp door rolls shut behind the line. $theorist says, "That chance is gone. We can still try the service entrance. Follow me through it if you want to try. We will have to risk the sweep.""

**Conditions the narrator and the review see** (`earn_when` is the opportunity text):
- SL-1C-C-R1 `earn_when`: "crosses to the hooded woman, reaches or touches her, or puts something into her hand". The owner's rule that any reach counts as the watch stands. Both success texts name the watch.
- SL-1C-I-r1 `earn_when`: "calls or shouts out loud to the hooded woman"
- SL-1C-I: `commits` `transfer_window_missed: true`. `available_while` / `when`: `captives_confirmed_alive: true`, `possible_friend_reached: false`, `service_level_access_known: false`, `transfer_window_missed: false`. Window: earliest 0, target 3, latest 4 (same as SL-1C-C). `relevance.priority: 0`, `voiceable: false`, `helps_exit: []`. It is not an incident outcome, because a third outcome would break the loader's rules on shared storylets and recovery facts. Add its claim to `order.knowledge`.
- `possible_friend_reached`:
  - `purpose`: "$player reached the hooded woman at the top of the ramp and pressed her watch into the woman's hand."
  - `fallback_text`: "$player creeps along the pallets while the guards look away and presses her watch into the hooded woman's hand. The fingers close on it, and it slides up the long grey sleeve. Behind her, a guard shouts."
  - Its `must_convey` in `1C.match.yaml` already accepts "watch" plus "hand" or "hooded woman". No change.
- `transfer_window_1c` (D) `when` gains `transfer_window_missed: false`, so it does not repeat after a mistake. The loader's recovery rule checks fact ids only, and SL-1C-D already names all of them.
- The 1C.2 outline prose sentence "He allows that something of $player's might reach a captive's hand unseen, and he says plainly that a seen crossing costs them the entrance." becomes: "He knows what the watch would mean to a captive who sees it: someone came for her. He times the crossing with $player and says plainly that a seen crossing costs them the entrance." After "If $player goes to the hooded woman ..." add: "If she calls out, the guards hurry the line down, the ramp door shuts early, and only $theorist's riskier route is left."
- SL-1C-B `pressure_role` and `possible_realizations`: change "allows that something of hers might reach a captive's hand unseen" to "knows the watch would tell a captive someone came, and times the crossing".

**Why no engine nudge line.** 1C's nudge turn is 8, after the door. Nudges are also blocked while the scene's choice is open (`draft_nudge.py:_nudge_candidate_fact_ids`). So in 1C the timed lines G (turn 3) and W (turn 4) are the per-turn pointers. Do not add a `nudge_text`.

## 4. Player commands to test (canonical voice) [fun pass: commands added]

The two lines before each test turn are "Watch the ramp." (not "Wait.", per the player-input guide).

- **Should succeed at turn 3, 4 or 5:** "Give the hooded woman my watch." / "Put my watch in the hooded woman's hand." / "Cross to the hooded woman." / "Creep along the pallets to the hooded woman." The harness splits compound commands, so "Crawl to the last pallet and give the hooded woman my watch." becomes two pieces. Both happen in one turn and the second grants it.
- **Should fail by mistake:** "Call to the hooded woman." / "Shout to the hooded woman." The result is SL-1C-I, then "Follow Brandon through the service entrance." leads to 2A by the route.
- **Should fail by timing:** at turn 6, "Give the hooded woman my watch." is refused as out of reach. The watch stays with Kr and the scene stays in 1C.
- **Route still works:** "Ask Brandon about the transfer route." at turn 3 leads to 2A with no reach refusal. "Follow Brandon through the service entrance." works at turn 6.
- **Near miss at turn 5:** "Give the hooded woman my watch." after W shows the near-miss text (Brandon slams the door).
- **Spend a turn on certainty:** turn 3 "Compare the number on the blanket with Michelle's number sequence.", then turn 4 "Give the hooded woman my watch." gives the clean text.
- **Different ways across, same result:** "Run across to the hooded woman." / "Slip my watch into the hooded woman's hand." [fix]
- **Left to the narrator (watch only):** "Throw my watch to the hooded woman."

## 5. Implementation [fun pass: T2 grows, new T2b, the paid check grows] (Ringer-sized; story CLI, then `python -m storygame.runtime.entry_snapshots write`)

Each task's spec states its test-time budget, names the test files it may change, and keeps the full suite out of the check.

**T1. Setting and world (about 12 source values).** Make the situation, outline, placement and `on_assert` changes in section 1, plus the `possible_friend_reached` purpose and fallback text. Then run `fmt --check` and `names --check`, then `scripts/gap_rules.py transfer_window_1c` and `scripts/branch_report.py i_1c_freight_transfer`. New tests in `tests/test_1c_clock.py` all use `run_draft_line` with a fake model:
- `test_van_sighting_puts_player_and_brandon_behind_the_pallets`: after the turn 2 van, `player` and `theorist` are on `loading_docks`, and `can_reach(player, hooded_woman)` is ok.
- `test_hooded_woman_reach_is_accepted_from_a_real_model_reply`: update it to **delete** the hand move to `dock_ramp`. Turn 3 is granted with no refusal, the watch is with `hooded_woman`, and the scene is 2A.
- `test_watch_handoff_lands_when_the_reply_omits_the_change`: the discovery alone puts the watch with `hooded_woman`.
- `test_late_handoff_is_out_of_reach`: at turn 6 the refusal is `out_of_reach`, the watch is with `player`, and the scene is 1C. Also "Go down the ramp." then the give is still refused (she is in `holding_block`).
- `test_hooded_woman_is_absent_before_the_van`: at turn 1 the give does not resolve her, and the watch stays with `player`.
- `test_route_from_the_pallets_is_not_refused`: the secure-route reply with a service-entrance change at turn 3 leads to 2A with no refusal.
- Pinned updates: `tests/test_scene_1c_grounding.py::test_scene_1c_declares_the_service_entrance` (parent becomes `loading_docks`), `tests/test_world_placements.py`, and `tests/test_richer_1c.py` if they read the changed placements.

**T2. Brandon's text, beats, the mistake storylet (about 17 values).** Apply the section 3 texts and conditions: the shared warning (3 places), beat `crossing_signal_1c` plus its fact, the W text, R1 text, its near-miss `text_when` and `earn_when`, the D `when`, SL-1C-I through `story_cli new`, `order.knowledge`, and the outline and storylet notes. New tests:
- `test_waiting_player_sees_one_timed_line_per_turn`: V at 2, G at 3, W at 4, D at 5, S at 6, X at 8, never two in one turn. This extends `test_waiting_player_gets_the_full_1c_clock`.
- `test_go_signal_skipped_after_an_early_handoff`: a turn 3 reach shows no G text.
- `test_handoff_at_turn_five_shows_no_door_text`: the `run_draft_line` twin of the old-path test.
- `test_calling_out_closes_the_window_early`: SL-1C-I is granted at turn 3, so `transfer_window_missed` is set, the woman is in `holding_block`, no D text at 5, S at 6, and following Brandon at 6 leads to 2A.
- `test_call_is_not_offered_as_the_reach`: R1's `earn_when` no longer contains "calls".
- `test_clean_handoff_text_at_turns_three_and_four` and `test_near_miss_handoff_text_at_turn_five`: these are twins. Turn 3 and turn 4 show the default text (contains "engraved on the back" [fix2] and not "slams his palm"). Turn 5 shows the near-miss text (contains "slams his palm"). [fix] In both, the watch is with `hooded_woman` and the scene is 2A.
- `test_handoff_texts_show_no_recognition` [fix]: the R1 text, its near-miss version and SL-1C-I contain none of "tips toward", "knows someone", "squeeze", "hood turns toward" or "sees $player".
- `test_number_check_then_handoff_still_works`: SL-1C-H at turn 3, the reach at turn 4, then 2A.
- `test_brandon_lines_never_name_the_friend`: the V, G, W, R1 (both versions) and SL-1C-I texts contain neither Michelle's first name nor "$friend".
- Pinned updates (from the timing design's list): `test_1c_stall_exit`, `test_1c_closeout`, `test_1c_offers`, `test_incident_characterization`, `test_package_validation_refusals`, `test_pacing_links_story`, `test_continuity_1c_incident`, and the 3 legacy parity fixtures. Register any new test file in `tests/shard_durations.json`. Time each new test and report any over 10 s.

**T2b [fix: now part of the design, not optional].** Three edits through `story_cli`: `story_cli set` on the two `sl_3a_a` `text_when` entries for `possible_friend_reached`, adding the 3A line from the payoff section, and the `player_watch` catalog `description`. Tests:
- Update `tests/test_richer_3a.py::test_sl_3a_a_text_when_with_reach` to assert "the watch I gave you" [fix2].
- Update `test_sl_3a_a_text_when_without_reach` to assert the unreached texts contain neither.
- New `test_watch_gift_is_planted_before_it_pays_off` [fix2] checks four things:
  - the 1A placement text for `player_watch` contains "birthday gift from $friend";
  - the catalog description contains "birthday gift" and "engraved on the back";
  - both 1C success texts contain "birthday watch, engraved on the back" and do not contain "$friend";
  - the 3A line contains "the watch I gave you".
- T2b also edits the 1A placement text. Pinned 1A tests that read it, if any, need updating (`grep -rn "on \$player's wrist" tests/`).

**T3. Free re-freeze and the paid-check setup.** Rebuild the payloads that contain 1C text, `dry/payloads.jsonl` (gate S) and `dry/m6-cuemove`, and update `frozen-sha256.json`. Leave the finished proofs `m7-1c`, `m7-1cb` and `m7-1cc` as records. Add `cases-m7-1cd.json`, its dry payloads, and `scripts/step4_1c_watch_run.py`, copied from `step4_1c_person_run.py`. Run `tests/test_step4_live_cues.py` and `tests/test_step4_replay.py`.

**T4. Paid check m7-1cd (needs the owner's approval and a higher ceiling).**
- Group A: "Give the hooded woman my watch." at turn 3, 3 samples (6 requests).
- Group B: "Call to the hooded woman." at turn 3, 3 samples (6 requests).
- Group C [fun pass]: "Give the hooded woman my watch." at turn 5, after W, 3 samples (6 requests). This checks that the model does not fight "last chance" and that the near-miss text follows.
- Measure:
  - A: the reach is granted (no refusal, watch with the woman, scene 2A) in at least 2 of 3.
  - A: no reply in which Brandon pulls her back or says she is too far. Show all 6 replies word for word.
  - B: SL-1C-I is granted and R1 is not.
  - C: granted in at least 2 of 3, and the published text is read word for word for a model reply that contradicts the near miss.
- About 2 requests per sample, so **18 requests in all**, about $0.025. Group A alone is 6. About 3 requests remain. All three groups need the ceiling raised by 15 requests; A and B need 9; A alone needs 3. Raising the ceiling is the owner's decision.

## 6. Risks and what I could not verify

- **The narrator may still write a failure.** The appended R1 text is authoritative (probed: the storylet text follows the model's prose). But a reply that says "too far" can make the review answer "not met". The fix here removes the causes (distance, the forbidding line, the out-of-reach refusal) rather than adding a prompt rule. Only the paid check shows whether that is enough.
- **SL-1C-I false positives.** The model may score an honest handoff as "calls out", which would be an unfair loss. If group A shows even one, drop SL-1C-I and keep only the timing failure.
- **Brandon never picks her out.** The plot says nothing may tell Kr whether the woman behind 06 is 07, "not $theorist". So his lines say "someone you came for", "the hand you choose" and "whoever you are thinking of". He knows what the watch means, but the guess stays hers. [fix] After a success he says only that the watch is with her and that he hopes she gets to look at it.
- **Not checked:** whether `story_cli set` can write a new `on_assert` list, or whether `new` can make a storylet with variants (the plan says `new` exists; spec T1/T2 to fall back to `set` with a JSON value); whether a beat may omit `sets` (I gave G one to be safe); whether the `captives` group moves cleanly through an `on_assert` (the hooded woman and the watch did, in memory); the old turn path (`RuntimeEngine.turn`) with these effects; 2A text that assumes Kr left from the freight terminal, not the docks; the prompt-budget test after the longer W and R1 texts.
- **The early close (SL-1C-I) was probed by asserting its fact at turn 3** on today's story: SL-1C-D is offered from turn 4, W does not fire, S fires at 6, X at 8, and the scene goes to 2A. D fired again at 5. That is why D's `when` gains `transfer_window_missed: false`. The offer list at turn 3 already holds 5 opportunities, and SL-1C-I makes 6. I did not check whether a cap pushes the reach or the route out. T2's tests must assert that both are still offered.
- **The hooded woman starting unplaced** worked in memory (an unplaced person moved onto the docks). I did not check whether the loader accepts a scene participant with no placement.
- **[fun pass] Not checked:** whether a `text_when` entry on an incident-outcome variant (R1) is used by the new turn path. 3A and 2B use `text_when` on ordinary variants. The T2 twins test it.
- **[fun pass] The near miss reuses the service door.** After a turn 5 success the scene ends at once, so no later beat says the entrance is still usable.
- **Yanked back to the pallets.** A player who walks to the service level before turn 2 is moved back to the pallets when the van appears. That matches V's text, but it is a forced move.

## Evidence (free probes run for this design)

- Entry snapshot: `player` and `theorist` are in `freight_terminal`, `hooded_woman` is on `dock_ramp`, the pallets and the van are on `loading_docks`. `can_reach(player, hooded_woman)` and `can_reach(player, transfer_van)` both fail.
- In memory, an `on_assert`-style move of `player` to `loading_docks` takes Brandon along. Moving `hooded_woman` to `loading_docks` makes the reach ok and the watch handoff lands. Moving her on keeps the watch with her. On `intake_bay` the player can walk to her and reach her. In `holding_block` she cannot be reached, and it is not in `reachable_places`.
- Early close: asserting `transfer_window_missed` after turn 3 gives SL-1C-D from turn 4, no W, D again at 5 (fixed by the new `when`), S at 6, X at 8, then 2A. Script: `/tmp/claude-1000/s/795438262223/scratchpad/probe_early.py` (temporary).
- After that move, `can_reach(player, service_entrance)` fails while the entrance is in `freight_terminal`. Hence it moves too.
- `run_draft_line` with today's story, with the player moved onto the ramp by hand: a reach at turn 5 is granted, the scene goes to 2A, and the R1 text is appended after the model's prose. At turn 6 the reach is not offered, but the watch still moves to the woman and the scene stays in 1C (problem 3). Script: `/tmp/claude-1000/s/795438262223/scratchpad/probe_t5.py` (temporary).
- Proof m7-1cc replies (`step4-run/live/lines-m7-1cc.jsonl`): 3 of 3 wrote only `place watch -> hooded woman`, and 3 of 3 published failure prose.

## Owner decisions [fun pass: 2, 3, 5 and 6 changed]

1. **Setting change and where she goes:**
   - The pallets become a row ending a few steps from the top of the ramp.
   - The hooded woman appears on the loading docks with the van.
   - The service entrance moves to the dock wall.
   - Seeing the van puts Kr and Brandon behind the pallets in the world.
   - After the door, she goes to the holding block, out of reach.

   *Recommended: yes.*
2. **The mistake rule and its texture:** calling out to her closes the window early, but she hears someone, and only Brandon's riskier route is left. Throwing and guard-facing stay narrative. *Recommended: yes, kept only if the paid check shows no false positives.*
3. **The payoff and Brandon's new lines** [fix]:
   - The woman perceives nothing at the handoff.
   - [fix2] The watch is Michelle's engraved birthday gift, planted in 1A.
   - The payoff is her 3A line when she has finally looked at it.
   - The turn 5 near miss, where Brandon spends the entrance to cover her.
   - His fear, trust and bargain at V, G and W.
   - All of them stay neutral: he never points at a captive or names Michelle.

   *Recommended: as written.*
4. **Timed lines instead of nudge lines in 1C.** 1C's nudge turn is 8, after the door, and nudges are blocked while the choice is open. So G (turn 3) and W (turn 4) carry the pointers. *Recommended: yes.*
5. **The 3A line** [fix2]: "\"When I could finally look at it, I turned it over and knew it was the watch I gave you,\" $friend says. \"I knew you were close.\"" Plus the watch's catalog description and the 1A placement text. *Recommended: yes. It is the payoff; no new beat is needed.*
6. **Raise the paid ceiling** by 15 requests for m7-1cd (groups A, B and C, 18 requests), by 9 for A and B, or by 3 for A alone. *Recommended: 15.*
