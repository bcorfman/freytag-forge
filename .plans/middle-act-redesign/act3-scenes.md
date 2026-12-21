# Act 3 redesigned: 3A The Block, 3B Corridors and Office

Part of [the middle-act redesign](../middle-act-redesign.md). Read this for 3A
and 3B, the "what to do next" audit from 3A to the start of 3C, and the fixes
for the experiment records and the transit token.

Naming note: 3A uses "transfer slip" for the paper on the empty cabinet. 2B
uses "printout" for Michelle's reply, so that two things never share one
word.

Kept from the plot: the reunion and its unhurried moment, the watch, the wrist
tags, Michelle's code words riding inside the loop, the lemon-cake proof, the
experiments, the conditioned "survivors", the framed official and his
one-use gate authorization, the theorist opening the reader on the first
pass, the signal, JANUS predicting their moves, Rebecca's office and bargain,
Charles's betrayal and the deluge, and the theorist's relay sacrifice.

## 3A The Block

**Entry:** they come down the transfer stairs (opened with the token, or
forced) into Michelle's block. The reunion is kept word for word. New entry
lines read the earlier choices: `carts_gone` (Michelle asks after the cart
captives), `committed_to_rescue` (the freed captives are here, kept),
`detention_sectors_sealed` (kept), and `transfer_door_forced` (the speaker
already calls a lockdown).

**One spine, stated as Michelle's problem.** After the reunion she says what
she cannot do, not what Kristin should do. Sample: "They'll rise on your word.
But not into a sealed building. The surface gates need an authorization, and
the one man down here who has it won't give it to me. He thinks I'm another of
their tests. They had him in the treatment wing tonight." Michelle withholds
nothing about the people. She is the expert on them. She does not offer a
plan.

**Two more signals for the same gate:**

- The gate-status panel on the wall shows "AUTHORITY TRANSFER 02:40" and
  counts down. This is Charles's new authority going live, the same clock
  that voids the codes in 3C. It is a real cross-scene clock.
- The speaker counts holding blocks being sealed: "Block F secured." This is
  the 3A clock.

**The official, moved to the treatment wing** (owner decision 3). Going to
him walks Kristin through the experiments, so the medical level is on the way
to the codes rather than an unexplained gate in front of them. In the
treatment room:

- Headsets hang on chairs, and a monitor loops a script: "Say: the rescue
  teams saved us." One captive in a chair repeats Charles's line word for word
  in a calm voice. This is the conditioned "survivor", shown and heard, not
  read.
- The records cabinet stands open and empty. A transfer slip is taped to it:
  "All C-series treatment files to Executive Office, R.J., tonight." That is
  the reason the records cannot be found here, and the pointer to where they
  are.

**Winning the official** (he is the person in the way; his want is to be
believed). Any one of these works:

1. Show him the copied JANUS files. His own entry reads that he was framed for
   public blame. Hook: he says, "They told the whole country I did this. Show
   me one piece of paper that says otherwise." Kristin is carrying paper. This
   is the copied files' first real use.
2. Have Michelle vouch for Kristin after he has seen Kristin react to the
   treatment room.
3. If Kristin has heard the loop's changed word (`radio_loop_known`), say it
   to him. He has heard it too, and it is how he knew someone was still
   fighting.

He gives the codes and keeps watching the panel (kept text: they expire when
Charles's authority goes live). `military_override_codes_available` no longer
needs `behavioral_experiments_known`. It needs `official_believes`.

**The signal:** Michelle holds out the radio (kept nudge). Kristin gives the
signal. The theorist opens the checkpoint reader on the first pass (kept,
optional, and it pays off the three checks).

**Clock and cost** (a new incident `i_3a_signal`): the blocks seal. If the
signal has not come by the missed-window turn, Michelle gives it herself. The
recovery happens, but the cost is `blocks_sealed_late`: two blocks never
open. If Kristin never won the official, he presses the codes into Michelle's
hand in the rush. That reuses the existing 3C state
`gate_authorization_with_friend`, so no dead end.

**Optional texture, unchanged:** the wrist tags, the loop in the radios, the
lemon-cake proof and the reader. None of them gates anything.

**Conversation hooks**

| Hook | The player can ask or say | What it unlocks | Companion stance |
| --- | --- | --- | --- |
| Michelle's problem | Ask about the gates or about the official | Where he is, and why he won't talk to her | Michelle argues for the people and for speed |
| The panel countdown | Ask what it is counting | Charles's authority; the codes' life | The theorist knows the system's name for it and says so, coldly |
| The empty cabinet | Read the slip | The records went to Rebecca's office | The theorist: "Then that's where we're going anyway." (This reacts to what she found. It is not an instruction.) |
| The chanting captive | Talk to him | The conditioning, heard | Michelle stops Kristin from shaking him awake |
| The official's challenge | Show him the files, or the loop word | His codes | He decides; nobody decides for him |
| The calendar (if read in 1A) | Ask Michelle about it | Lemon-cake proof (kept) | |

## 3B Corridors and Office (lighter pass)

**JANUS is visible.** The entry shows prediction, not a mention of it: doors
ahead slam shut before they reach them, and a camera swings to where they are
about to go. The theorist: "It isn't following us. It's waiting for us."
Michelle: "Then give it somewhere else to wait." That is two signals and no
instruction.

**Decoys with the hands** (SL-3B-A gets new variants; the console stays as one
of them):

- Open the pressure-relief valves in the empty outer service corridors. Army
  infrastructure. Real alarms, with water on the floor. This is the false
  emergency that Charles later makes real, so her own act becomes the
  deluge (it fits 3B.3).
- Use the radio to have Michelle's people make noise in the wrong wing.
- Let the theorist feed JANUS a ghost route with his old login. The cost is
  that it flags his identity, which is why Charles knows exactly where to seal
  him later.
- The console: fix co-location. Place a wall maintenance panel of "the same
  model as the inspection console" in `security_corridors`, or move the
  console. The badge or supervisor login from 2A still works on it.

**The office chain asks for things the player can't know.** Today SL-3B-B is
earned by "confronts $executive with approvals" (3B.yaml:361). The word
"approvals" first appears in that storylet's own text. SL-3B-D is earned by
reading Charles's screen or "finds $antagonist.first's flood order"
(3B.yaml:441, 470). SL-3B-C is earned by "asks or tells $theorist to send a
confession" (3B.yaml:524). No earlier line suggests a confession. The fixes:

- **Approvals:** the 3A slip already says the treatment files went to
  Rebecca's office. On her desk the records lie open under her signature
  (visible). Michelle confronts her (Michelle's want: make Rebecca own it).
  Kristin's part is to pick the records up or hand them to Michelle. That
  earns it, and the player never has to say "approvals".
- **Charles's screen:** the remote channel marked with his name chimes while
  Rebecca bargains, and she glances at it and goes pale (two signals). Answer
  it, or let it ring: at the scene's nudge turn he speaks anyway (stuck
  ladder, step 3). His betrayal is never earned by reading.
- **The confession:** the theorist raises it himself. This is his arc, not
  the player's chore. Standing at the relay panel he says, "They'll call it
  fake. Unless the man who built it says it isn't." Kristin's part is to let
  him go or argue against it. Either earns the relay. Her 2B name choice
  shapes his goodbye (kept).
- **Records as evidence:** Kristin can take the records from the desk
  (`records_taken_from_desk`, read by the 3C broadcast-list wording). Michelle's
  approval confrontation and Rebecca's bargain are kept.

**Relay clock** (owner decision 7): the existing `relay_power_3b` beat gets a
reader. A second fixed-turn beat, guarded by `broadcast_started: false`, makes
the relay drop once if the broadcast has not started by then. Recommended
cost: the theorist is hurt re-opening it (`theorist_hurt_at_relay`, read by
3C wording). His confession stays whole, because it is what makes the
evidence believable in the protected ending. Charles's betrayal and the
sacrifice are kept.

**3B conversation hooks**

| Hook | The player can ask or say | What it unlocks | Companion stance |
| --- | --- | --- | --- |
| Doors slamming ahead | Ask the theorist what JANUS is doing | "It's waiting for us." | He offers his old login only at stuck step 2, and names its cost |
| The radio | Call Michelle's people | The radio feint | Michelle picks the wing; the player picks the moment |
| Rebecca's bargain | Bargain, refuse, or point at the records | Site locations (kept) | Michelle won't let her off; she argues with Kristin if Kristin softens |
| The chiming screen | Answer it, or ignore it | Charles's betrayal; the deluge | Rebecca begs them not to answer |
| The theorist at the relay panel | Let him go, argue, or go with him | Relay open; his confession | He insists. The player can delay him, not stop him |

## "What to do next" audit, 3A to the start of 3C

| Branch the player may take | What tells the player it exists | What moves the story forward | Today's fault, and the fix |
| --- | --- | --- | --- |
| Stay with Michelle and talk | The reunion | Her problem (gates, official) | Fault: today she "points toward the medical level". Fix: she states her problem instead |
| Look for the experiment records | Michelle's line; the treatment room | The empty cabinet and its slip point to the office; the conditioning is seen and heard | Fault: the records don't exist until a fact places them, and "experiment records" is not an alias. Fix: in 3A the cabinet and slip are world things, and the records live in the office |
| Go to the medical level | The official is there; the chanting is audible from the block | Meeting the official | Fault: it was a hidden gate on the codes. Fix: it is now the way to him |
| Talk to the official | Michelle's problem, his place, the panel he watches | Showing proof wins the codes | Fault: gated with no reason. Fix: his want, plus three ways to meet it |
| Read the tags, listen to the loop, ask about the cake | Visible tags, radios, a calendar memory | Texture; the loop word can win the official | No fault. Keep them optional |
| Give the signal early | Michelle holding the radio out | Signal before the codes: Michelle says "Not into a sealed building." The signal waits, and the clock keeps running | Fault: today it is simply unavailable. Fix: she refuses with her reason |
| Use the transit token | The stair lock in 2C; Michelle's ticket | Opens the transfer stairs (2C to 3A), which is part of the 2C exit. In 3A Michelle notices "You kept it." (wording only) | Fault: no use after 1C. Fix: one use and one callback |
| Rush 3B without decoys | Doors slam ahead | JANUS keeps closing doors; the stuck ladder escalates to the theorist offering his login | Fault: needed console work in another room. Fix: four decoy options, all in place |
| Confront Rebecca | Her signature on the records on her desk (signalled since the 3A slip) | Picking up the records, or handing them to Michelle | Fault: earned by saying "approvals", a word the player never met. Fix: an object on the desk |
| Find Charles's order | The chiming channel; Rebecca's fear of it | Answering it, or the nudge turn | Fault: earned only by reading a screen. Fix: it rings, and then he speaks anyway |
| The confession | The theorist raises it himself at the relay panel | Letting him go, or arguing | Fault: earned by an idea the player had no reason to have. Fix: his own line |
| Ignore Rebecca's desk | The records were signalled since 3A | The broadcast goes out without the experiment records (wording cost) | New optional reward; no dead end |
| Into 3C: the escape | 3B exit bridge: relay open, water rising | 3C as written (kept) | Out of scope; reads the new cost facts only |

## Transit token: function, clue, payoff

- **Function:** a transfer-route key. It is how guards move captives between
  the freight route and the holding blocks. Michelle took it from a transfer
  guard and left it under the bench. This fits 1B and 1C, where its notches
  line up with the freight-terminal row and it opens the 1C service entrance.
- **Clue to its use:** Michelle's 2C ticket ("the notched key I left you"),
  plus the stair door's three-notch lock, which matches the rubbing on the
  number sequence Kristin carries.
- **Payoff:** it opens the way down to Michelle in 2C. In 3A Michelle sees it
  in Kristin's hand: "You kept it." That is a small, private reunion beat.
- **Fallback:** forced door, `transfer_door_forced`, an earlier lockdown.
- **Cleanup:** drop `route_clue` from 2A `items` and add it to 2C. Check
  custody before building: 1B's `on_assert` moves it to the player, and 1C-R2
  only says the theorist "uses" it.
