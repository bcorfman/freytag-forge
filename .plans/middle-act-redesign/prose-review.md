# Prose for the owner's final review (Daniel / theorist lines)

Rule: existing Daniel jokes stay as written. Anything below is **new** prose added in PR26 (additive, in his dry voice) or a proposed change not yet applied. Review these last.

## New Daniel lines in PR26 (already on the PR branch; change or cut on request)

1. 1B, gate tried before the bench (`lines.gate_held_1b`): Daniel has the keypad cover up, then stops with his thumb over the first key. "Not yet." He tips his head back at the bench. "She didn't send you to a park for the scenery. Whatever she left is still under that bench, and I only get to open this gate once before somebody notices." Boots scrape somewhere down the service path.
2. 1B, bench found after that hold (variant of the bench find): ends "At the gate, Daniel already has the keypad cover up. "Now we go," he says."
3. 1B, bench found, Daniel already introduced (no hold): "Daniel watches her pocket them and lets out a breath he seems to have been holding all morning."
4. 1B, player waits after the hold (first take-over variant): Daniel gives up waiting, fetches the clues from the bench himself. "When I say not yet, I mean hurry."
5. 2C, Daniel's reaction after the case choice (new one-line variants; kept/erased his name in 2B):
   - keep case: kept name "Daniel's jaw sets, and he watches the latch." / erased "Daniel looks at Claire, and some of the stiffness goes out of his shoulders."
   - hand over: kept "Daniel's jaw sets. He does not look at Claire." / erased "Daniel glances at Claire and away again, as if he had expected nothing else."
   - swap: kept "Daniel's jaw sets, and he says nothing." / erased "Daniel looks at Claire a beat too long, then drops his eyes."

## Owner decision

Daniel (owner) said "keep all the new Daniel lines" on 2026-12-24: every line above stays.

## New lines from the final full playthrough (2026-12-25, for owner review last)

- 1B, Daniel already at the service gate after the bench (new take-over variant; the default variant had Claire go back to the bench): "Boots pound up the service path. Daniel is already at the secured service gate, punching in a code no civilian should know. The storm-drain grate lifts without a sound. Claire does not like how well he knows it, but the boots are close, and she follows him down. Just before the grate closes over them, a flashlight finds Claire's face, and a patrol radio starts reading out her description."
- 2A, side gate after any of the four ways to get the badge: "The card plate by the side gate takes the county badge, and Claire and Daniel are through before the shift supervisor looks up from the work order."
- 3C, pumps and barrier out of reach from the broadcast chamber: "The pumps and the watertight barrier are two levels down in the maintenance network. From the broadcast chamber, all Claire can do is watch the water seep under the outer doors."
- 3C, Claire's own answer on air: "Claire leans into the microphone and holds up her own photograph from the data case, stamped RETAINED. "This is what he calls a terrorist," she says. "Everything you just saw came out of his own files." Preston keeps talking, but the country is watching the files now."

- Daniel's bio (lasting trait, new sentence after "goes quiet about his own past"): "He knows the freight terminal's service entrance and the transfer route below it, and he will not say how." It stops the model from having him say he does not know the route in 1C, then open the entrance one turn later.

- 3A, giving the one-use authorization to Josephine (new storylet SL-3A-L, approved with the fix on 2026-12-25): "Josephine pushes it back into Claire's hand. \"The gates are yours. I have the radio.\"" It keeps the authorization with Claire, as the 3B and 3C text assumes. Not written (backlog): the same for handing it to Daniel.

- 1C, three hints about the hooded woman (owner-directed redesign, owner picked 1c, 2c, 3b, 2026-12-25). The blanket now shows only "118-06" (letter and first dash faded). Daniel gives exactly three hints on turns 2, 3 and 4 and never names the watch, a hand, the pallets or the crossing:
  1. Turn 2: "No faces. No names. No clipboard," Daniel breathes. "Either those guards are psychic, or every one of those people was picked out long before tonight. I've met guards. They're not psychic." (after: the steel service entrance sits dark and unwatched; a guard's flashlight sweeps the pallets each time the line stalls.)
  2. Turn 3: "Here's a long shot," Daniel whispers. "You knew people in this city. I knew a database. Have you got anything on you that could tell one of them from another? No? Then that door is looking better every minute."
  3. Turn 4: Daniel breathes, "Turn it around. We can't name them. So give one of them something that names you. Last chance, and the engine's loud."
  Also: the bench-clues path no longer reads C-118-07 aloud or turns the watch over for her (she only finds the folded paper in her pocket); "Claire checks her watch without thinking" is removed. Dropped from Daniel: the offer to give the guard something to look at (can return as a line on hint 3).

- 1C polish after Opus scored the three-hint beat (2026-12-25): (a) hint 2 now ends "Think. Otherwise that door is looking better every minute." (the "No?" that answered for her is gone); (b) crawl success line "She's got it. And now they're looking at the pallets, which are right next to our door. Come on. We'll find another way in." replaces "They're watching the service entrance now."; (c) the wait path's withdrawal text moves from turn 8 to turn 7, so the repeated filler turn is gone and the hand-off to 2A follows on turn 8.

- 1C clock beat (owner-directed, 2026-12-25): a new turn-4 beat between the long shot and the last chance: Daniel whispers urgently, "Claire, the clock is ticking." He points to his watch. (Skipped if she has already acted or called out.) The last-chance hint, the door shutting, the nudge and the withdrawal each move one turn later; 1C minimum turns is back to 8.

Daniel's pump-and-barrier call itself is unchanged: its words now live once in the 3C `lines:` and play before the choice when the call has not come yet.

## Proposed changes to existing Daniel lines

None so far.

- 2B entry (owner-directed, 2026-12-25): the last sentence "His hand is already moving the way a man's does for a lock he drew himself." became "His fingers are already moving, tracing the motions that open that kind of lock." The old line claimed Daniel made the lock, which the story never says.

- 3A rewrite (owner-directed, 2026-12-25; design `3a-rewrite-design-2026-12-25.md`). Everything the player does now happens in her own room: the senior official stands behind the wired window of the treatment-wing door, and the medical-level trip and records cabinet are gone. New or changed prose, in play order:
  - Josephine's pointer (friend_points_3a): "...The surface gates need an authorization, and the one man down here who has it will not give it to me." She tips her head toward the treatment-wing door at the far end of the floor. "He is behind that window. He thinks I am another of their tests."
  - Official at the window (turn 2): "Another test," he says through the glass. "They wrote me a part in this. I would love to see who wrote it down." (replaces the old "framed official" line; no mention of the whole country, which the validator treats as unearned knowledge)
  - Runner report (turn 3): "A second team just walked past his door," Josephine tells Claire. "They are counting the doors they mean to close. His is on the list."
  - Lockdown called (turn 5): the calm voice says, "Lockdown of the lower blocks begins at the next count." Daniel's roll-call joke after it is kept word for word.
  - NEW Daniel, trust_or_door (turn 7): "He doesn't trust you," he whispers. "He doesn't trust me either, which shows excellent judgment. So who down here has he been watching all night?" And, once the official believes her: "Readers like that one have alarms like that one," he mutters. "Just so we're all clear on what it costs."
  - Three ways to win the official (SL-3A-J): shows his own entry ("Then someone was keeping count."), Josephine vouches ("You have watched me all night... She is who I was waiting for."), the changed radio word ("I have heard that word through the wall for weeks."). All hand over the authorization through the gap under the door.
  - Refusals that hint: official ("Show me something they did not write for me."); Josephine ("Not into a sealed building... Get me that authorization first."); after the count, NEW Daniel: "That one doesn't have a reader anymore. That one has a padlock."
  - NEW Daniel, freeing him (SL-3A-N): "Same make as the one at the top of the block. Good bones." Then two taps and a swipe of a card he should not have, the alarm, two blocks sealed, and: "In order. Nobody does anything in order unless somebody wrote it down first." Josephine to the freed official: "You had better be worth them."
  - The count (turn 8), with and without the authorization: two blocks seal, the treatment-wing door is bolted, the runner brings the paper if he was never won; "He said you can thank him upstairs."
  - NEW Daniel, after the signal (cameras_dark): "Thirty years I've wanted a camera to stop looking at me. I thought it would feel bigger."
  - Signal outcomes (SL-3A-C): freed official goes up "saying his own name to every camera he passes"; signal on time leaves "the senior official's hand flat on the glass"; signal late leaves two blocks shut and Josephine not looking at her while she counts them.
  - Removed (atmosphere, for your review): the turn-2 line about a captive tugging a long sleeve down over the plastic tag on his wrist, "as if the date stamped on it cannot come true while nobody reads it." The official at the window now owns turn 2.

## 3A radio-listening line (2026-12-25, staging fix)

Scene 3A, "Listen to the radio" (SL-3A-G) is now authored text instead of model narration, because the model improvised the message on staging and the word path could not be reached.
New text: "Claire tunes in to the stolen radio. It is the same calm message, looped. Josephine's code words ride inside it and change one word. The captives know it by heart, and the guards no longer hear it. Josephine says that when it stops, everyone will know."

## 3A radio offer after the official is won (2026-12-25, blind-player fix)

New beat, 3A, first quiet turn after Claire holds the authorization and before the count: "Josephine holds the stolen radio out between them, her thumb off the key. "You have the paper," she says. "Whatever else you mean to try first, the word is yours to give.""
Why: both blind players won the official, then spent four turns trying the authorization on the door reader instead of giving the signal.

## 3A free-him line and unreached signal (2026-12-25, blind-player fix)

Scene 3A, free-him line (SL-3A-N): "a swipe of a card he should not have" became "a swipe of a pass he should not have", and "the lock gives at once" became "the reader's light goes green". The old words are guarded by earlier scenes, so the game threw the whole line away and the player saw a refusal on staging.
New line, signal tried before Josephine is reached (SL-3A-M, second version): "The stolen radio is in Josephine's hand, across the floor. She meets Claire's eyes over the captives' heads, shakes her head once, and points at the ground in front of her. "Here first," she mouths."
Why: a blind player who called for the signal before walking to Josephine got model improvisation; now the story answers.

## 3A Daniel stops the authorization being spent on a door (2026-12-25, Opus finding)

New line, Scene 3A (SL-3A-P), when Claire tries to use the one-use authorization on a door or reader: "Daniel stops Claire with two fingers on the paper before it reaches the reader. "That opens the surface gates, once," he says. "Do not spend it on a door. I can do the door.""
Why: on staging the model invented the paper opening the detention door, which contradicted later text in 3B and 3C. The senior official can also now be called "the grey-haired man" or "grey-haired captive" (his own description), so those commands reach his authored lines.

## 3A the word comes first (2026-12-25, Opus finding from blind runs 6 and 7)

Scene 3A, three new authored lines (SL-3A-P) and one changed line:
- Carrying or showing the authorization to the gates or the armed guards before the signal. Daniel: "The gates are at the top of every stair they still hold," he says. "The word first. Then we carry that paper up together."
- Following the freed senior official up the stairs before the signal. The official: "Not without the word," he says. "Up there they are waiting for one man. I would rather they met a crowd."
- Josephine's radio offer, changed: "You have the paper," she says. "The word goes first, and the paper goes up with us. Whatever else you mean to try before then, the word is yours to give."
- "Free the captives", "Open the detention cells" and "Release the prisoners" now play the real reunion with Josephine (the embrace, the tag) instead of model text. Josephine's radio offer and "the authorization stays" line now wait until she has been reached.
Why: blind players won the official then tried to walk the paper to the gates; Josephine acted before the player had met her.

## 3A free-him choice on the win turn; 3C not-yet; 3B valves (2026-12-25, Opus finding from blind runs 8 and 9)

Scene 3A, win turn (the shared hand-over line) now ends with the choice, said at the moment the official is won: "He presses one hand flat to the glass. "If that door ever opens, I am walking up those stairs beside you," he says, "and I am saying my own name to the first camera I see." Daniel eyes the panel beside the door. "Doors like that one have alarms like that one," he mutters. "Just so we're all clear on what it costs.""
Why: both players won the official on turn 2 and signalled on turn 3, so the turn-7 beat that offers the choice never played. The turn-7 beat now only plays for players who have not won him.
Scene 3C, new line (SL-3C-K), for trying to use the one-use authorization on the surface gates before the water is handled: "Josephine catches Claire's wrist before the paper reaches the controls. "Not yet," she says. "The gates open once, for the last captive through. The water first: the pumps, the barrier.""
Why: the model invented "needs a specific terminal" and "the way to the Los Angeles surface is shut". The ending text is unchanged.
Scene 3B: "Open the water-main relief valves" and "Turn the red valve wheels" now reach the authored valve line; the model had refused them.
Scene 2C entry rewritten (redesign step 1, 2026-12-25): Daniel goes still at the sight of Diana ("Preston's wife. Her company built this place, and paid me to build JANUS. I have never seen her keep a promise after it stopped paying."), and Diana now says why she turns on Preston ("He has decided I am a loose end"), what the case is ("everything he did, and everything I did for him, and every place a prisoner is held. On my desk, it keeps me alive"), and her terms (the carts go back down to the blocks; help finish Preston and get Josephine).
Why: owner said Diana "comes out of nowhere" with no sign of who she is or why she turns on Preston. New Daniel joke: "I have never seen her keep a promise after it stopped paying."
Scene 2C, case-choice beat rewritten: "On the air it ends Preston. In Diana's safe it buries everything, her part too." plus Daniel: "She won't open it until she's behind her own door." Outcome tails added: hand-over and swap now show the cart captives walked back toward the blocks ("My office, when you have her... Preston goes on the air at dawn. So do we."); refusing adds "Then we are not partners. Go find Josephine. I will find you." The turn-5 alarm now has Diana say "I chose."
Why: the swap had no visible stakes and walking away drew no reaction.
Scene 2C, new line (SL-2C-J) for walking away before choosing: "Two guards step into Claire's way. "We were not finished," Diana says, without raising her voice. "The case, or the carts. Choose, or I choose for you.""
Scene 3C entry rewritten (redesign step 2, 2026-12-25): the scene opens with Preston already on the national feed calling everyone in the chamber terrorists, the broadcast controls under Claire's hands, and Josephine: "Answer him. Everything is in that case." The cut-in beats and the friend's "he's on the air" warnings were removed.
Why: owner wanted 3C fast, with one clear first move (answer Preston with the case) instead of a ladder of things to try.
Scene 3C, new tunnel-run line (`tunnel_run_3c`, plus a sealed-blocks variant): "Josephine grabs Claire's hand, and they run. Down in the maintenance tunnel the water is knee-deep and rising, the captives packed along the wall." Daniel, "hoarse and coughing on the fumes from the scorched housing", gives the pumps/barrier/seal choice; sealed variant adds "Two blocks never opened. "I know every name in there," Josephine says. "We come back for them.""
Why: Claire and Josephine become a team at the barrier; the player always knows where she is and what the choice is.
Scene 3C, gate authorization (SL-3C-I): "Claire presses the gate authorization into Josephine's hand. "You open the gates. I've got the door."" ... "The barrier is Claire's." If Claire holds the barrier without handing it over, Josephine takes it: ""Then the gates are mine,"" and counts the captives out loud over the radio ("so Claire can hear every number").
Why: Josephine frees the prisoners because they trust her; Claire's part is the barrier and the case.
Scene 3C, ending addition: "Josephine opened the surface gates with Claire's paper while Claire held the barrier, and she counted every one of them through out loud, so Claire would hear."
Scene 3C, friend's call at turn 5: "Josephine's voice comes over Claire's radio, with water loud behind it. "Claire, barrier or gates. I need you now.""
Scene 3C, collapse line (gap variant) reworded so it no longer names the system: "Water seeps under the outer doors. With Daniel's name scraped off the case, nothing in it says whose hands built any of this." (was "...who built JANUS.")
Scene 3B, entry rewritten as two clear options (design 3A-3C redesign, step 3): "I still have a login it trusts. One ghost route, and it chases me instead of you. After that it will know exactly who I am." / "Or my people make noise in the wrong wing. They are very good at noise."
Why: the player sees exactly two ways to start, and each has a visible price; the diagnostics-box option and the valve-look chores are gone.
Scene 3B, Diana's bargain: "Leave my name out of your broadcast. This is Preston's story. Do that, and Josephine gets my list: every site, every transfer." Accept: "The broadcast will not carry Diana's name." Refuse: Josephine reads the signature aloud and the list goes into the shredder. Swapped case: "You gave me an empty box." (no deal, no list).
Why: the stakes of the case choice and of walking away are now spoken in the office, with a real price on each answer.
Scene 3B, Daniel's call and send-off: "Nothing goes out while he holds the relay... Claire. Tell me to go." / "Thank you for not arguing. I would have won, and I would have been unbearable about it." / if she tries to stop him: "Somebody built this thing. Somebody ought to have to stand in it." / idle: "Don't argue. I'm already gone." Josephine: "Without him they'd have called my people terrorists, and everyone would have believed it."
Why: Daniel's sacrifice is the player's choice to let him go, and it still lands if the player stalls.
Scene 3B/3C endings: accept "Every site on Diana's list was opened within the week. Her name was never in the broadcast. The prisoners who held her said it for her."; refuse "Diana's list went into her shredder. Josephine is finding the sites the slow way, one door at a time."
Scene 3C, Josephine lines added (Rev 4): "They put the guns down because of what you put on that screen." / "They'll go where I go. But I can't hold a door and open a gate." / "None of them got out without your paper and your door, Claire. Remember that when they thank me." / ending: "The captives thanked Josephine. Josephine told them who to thank: a woman who walked in from outside, and a man who stayed at the relay."
Why: Josephine credits Claire and Daniel out loud, so the team-up and the sacrifice are the last thing the player hears.
Removed from the catalog with the diagnostics-box option: corridor_diagnostics_box (gray wall box with a fault panel and manual alarm trigger).
Scene 3A rewritten (redesign step 4, 2026-12-25): the scene is now three beats. Entry: Claire crosses a detention floor where Josephine is already coordinating the captives; Daniel: "Roll call. Except they are calling the doors, not the people."; the captives from the 2C carts sit in the front row if she handed over or swapped the case ("One of them lifts a hand to Claire.").
Why: owner said 3A had too many things to try; the reunion is the one beat that landed, so everything now points at it.
Scene 3A, reunion tail (SL-3A-A): "Get me that paper, and I'll get them moving. Before that count." (Josephine sends Claire for the official's authorization; she will not start the rise into a sealed building.)
Why: the player always knows the next move.
Scene 3A, the paper turn (SL-3A-J): the official passes the one-use authorization under the door ("They write parts for the people down here ... Nobody writes one for a woman who walked in from outside."), Daniel's offer to spend his login on the door, and Josephine's tail: "Six weeks I couldn't get that paper out of him. You did it in a minute. That's our way out. Say when."
Why: Claire and Josephine become the team; Daniel's atonement offer is on the table before the word.
Scene 3A, free the official (SL-3A-N): "The reader clears on the first pass and the door swings wide." Daniel: "Easy is how they find you." / "learned my name"; the official falls in beside Josephine. Costs Daniel's login only, no blocks.
Why: Daniel's sacrifice begins here and carries into 3B.
Scene 3A, the word (SL-3A-C, four variants by freed/sealed): Josephine keys the radio and says the word; Daniel runs a card through the checkpoint reader; "Still three"; "One word... shouting on the internet"; spare radio ("So I can find you"); sealed variants add "Two blocks stay shut behind the lockdown."
Scene 3A, Josephine's answers: before the paper, "Not into a sealed building... Get me his paper."; before the reunion, "Here first"; paper spent on a door, "Last one out, remember. The word first."
Scene 3A, clock lines (T1-T6): Josephine sees Claire and comes over; auto reunion; loop-word note from Daniel ("They all moved on one word"); "Right on time ... Do not start being late now."; the count (freed / unwon / won) with "Now. Before they take another."; at T6 Josephine keys the radio herself and two blocks stay shut.
Why: an idle player still reaches 3B by turn 6 with the cost visible.
Scene 3B, flagged login (new): if Daniel spent his login on the 3A door, 3B opens with "Scratch the login. I spent it on his door. Your turn, Josephine."; the login option is refused ("It already knows my name. Every reader on this level is waiting for me. ... people, then."); Josephine's runners draw fire. Scene 3C entry then adds "Josephine counts her runners at the barrier. Two are missing."
Why: the 3A choice is paid off in 3B and 3C.
Removed from the catalog and story with 3A: checkpoint_reader, records_transfer_slip, the wrist tags, radio-loop, records-follow-up and five other side finds (storylets B, F, G, I, K, L).

Blind-15 polish (2026-12-25), for owner review:
- 3A, Josephine's ask: "Get us that paper, and I'll get them moving. Before that count." (was "Get me that paper").
- 3A, door opening: Daniel's "Do not tell anyone that was easy" now comes after the door swings wide; the senior official "crosses to" Josephine instead of standing at her shoulder. The "I'm told that's how fame works" joke is still live and unreviewed.
- 3B, Diana returns the case as "good faith": "Take it. That is my good faith. The list comes when my name is out of your broadcast." The later duplicate "waiting where Claire left it" sentences are removed.
- 3C, "Josephine has counted her runners since the barrier. Two are missing." (she is in the broadcast chamber at that point).
- 3C, the speakers' calm voice "for a while does not start again" (it returns for the farewell).
- 3C, early gate refusal: "One of us holds the water and one of us holds the gates. Take the pumps and the barrier, and I'll take the paper."

## Polish batch 4 (blind-17 fixes)

- **1B, new line when the player questions, follows or shows the memory card to the waiting man:** "The man gives Claire nothing. His eyes go to the bench, then back to her, and he says nothing at all." Points at the bench instead of model filler.
- **1A, new line when the player answers the officer or the front door before he is in:** "Boots stop outside the front door. The knob turns, and Claire has one breath to look like she belongs here." Leads into the existing "The front door opens" beat.
- **Photograph name:** the catalog name is now "Josephine's photograph" (was "photograph of an unknown person"). The old descriptor is gone everywhere.
