# Act 2 redesigned: 2A The Gate, 2B The Archive, 2C The Corridor

Part of [the middle-act redesign](../middle-act-redesign.md). Read this for each
Act 2 scene's goal, how the player learns it, its fun beat, its clock and its
conversation hooks. Sample lines only show the tone. Claude drafts the real
prose for each work unit after approval.

Kept from the plot as written: the supervisor, the real cooling fault, the
camera turning to the theorist, the three badge checks, RETAINED, the build
record, the name choice, Michelle's one reply, Rebecca's offer, the purge
order, the theorist's yes, send-or-save, and Michelle's combined plan.

## 2A The Gate

**Bridge from 1C** (replaces the "one night ... two inspector badges" entry):
they spent the night arguing at the hideout about how to get through the gate.
They have two hi-vis jackets, a work order the theorist printed for the
cooling fault, and no badges. On the "secure the route" branch, the entry adds
that the service door they opened is now chained and watched. That explains
why they are at the front gate instead.

**Goal:** get through the gate. **How the player learns it:** the gate reader
blinks red at anyone without a badge, and a guard sits in the booth (visible).
The supervisor is in the way, in person.

**What the scene offers** (two people, two approaches, one incident):

| Approach | Signals before it matters | What it takes | Outcome facts |
| --- | --- | --- | --- |
| Talk in | The supervisor on his radio: "Forty times. And upstairs closes it as a sensor fault again." His want: someone to believe him. | Kristin names his problem in her own words: pressure is bleeding off the return line and the vents are hiding it. He may test her once ("Then what's the gauge telling you?"). One check, not a chore. | `gate_talked_in` (advantage: he signs them in under his own badge); a vague answer gives `cover_suspected` |
| Take a badge | Down the fence from the main gate, a county pump tech works alone at the pump-shed side gate, earbuds in, his badge swinging on a lanyard. That side gate has its own reader and no guard. The theorist, looking at it: "The readers only check three things. A face isn't one of them." | Distract him (send him off with a fake call), trick him (ask for help, lift the badge), or knock him out and hide him (in the pump shed or his pump truck). Then badge through the side gate. One badge gets two people in: the gate stays open long enough for the theorist to catch it. This keeps them away from the supervisor. | `badge_taken` (advantage: `stolen_badge` held); costs `tech_knocked_out`, then `tech_hidden` or `tech_left_in_open` |
| Do nothing (missed window) | The supervisor's patience shows in beats: he checks his watch, then waves the guard over | The guard escorts them in to the manifold under watch, and the supervisor keeps the work order | existing `inspection_window_missed` route; cost `cover_suspected` |

**Fun beat:** a con. The player chooses a voice (smooth talk) or a hand (lift
or knock out). Either way, Kristin's Army infrastructure background is the
weapon: on the talk path it is the content of the bluff, and on the badge path
it is how she knows which truck is a pump tech's. On the badge path the
supervisor never meets them at the gate. He is met later, in the 2B sweep.

**The theorist's stance:** he wants to get in without being looked at (keep
`wants.theorist`). He contributes the three-checks line, which keeps the 2A to
2B to 3A thread (SL-2A-E, SL-2B-E, SL-3A-I) with a better reason. If Kristin
knocks the tech out, he reacts. He is shaken, says "I didn't come here to hurt
anyone," and cools toward her. That is an existing trust effect, not a
lecture. He does not suggest the knock-out.

**Plants kept, delivered by speech instead of chores:** the supervisor's rant
includes "if that pressure goes, the pumps that keep the lower levels dry go
with it." That plants the 3C pumps without the optional return-line trace,
which stays available as a bonus. At the inspection console inside, whoever
logs in sees what it can do. The theorist, with an odd smile: "It cycles
doors and lights. Nothing that matters." That plants 3B. The camera turning
to the theorist stays as is.

**Exit signal:** inside the corridors, the cooling-service panel is stencilled
"COOLING SERVICE: RECORDS ARCHIVE" (visible). The entry already says the
records are why they came. So the archive is signalled twice before the exit,
not explained after it.

**Conversation hooks**

| Hook the scene plants | The player can ask or say | What it unlocks |
| --- | --- | --- |
| The supervisor's radio rant | Ask the supervisor what upstairs keeps closing, or tell him it isn't a sensor fault | The talk-in path; his trust |
| The tech's badge and pump truck | Ask the tech for a hand, tell him the supervisor wants him, or take the badge | The badge path |
| The red reader | Ask the theorist about the reader | The three-checks line (plant) |
| The camera | Look at the camera | It stays on the theorist (plant; no explanation) |

## 2B The Archive

**Entry** (replaces the theorist's "Pull your own file first"): the panel
opens on a dark archive. The terminals are asleep, and each shows one search
box marked DESIGNATION / NAME (visible). Kristin still carries the paper with
C-118-07, underlined twice (her own goal, from 1B and 1C). What the sweep is
doing depends on 2A:

- `tech_hidden`: a radio at the far end crackles, "Pump-shed tech found
  zip-tied. Badge missing. Check every badge." The body has been found, and
  the sweep starts because of it.
- `tech_left_in_open`: the same, but it was found sooner, so the sweep starts
  two rows closer.
- `cover_suspected`: the supervisor's own log started it, and it starts close
  (the existing variant, now with a real row number).
- `gate_talked_in`: a routine count. It starts far away, and the supervisor
  leads it.

**Goal:** find Michelle's record before the sweep reaches their row. **Signals:**
the search box and the number in her pocket. Searching her name works too.

**One search, three reveals:** Michelle's record reads "HELD: onward transfer
pushed back under a maintenance ticket, code sensor fault." That folds the
held-transfers clue into the record she came for. It also reads "LINKED:
SCHWEITZER, K." Following the link gives RETAINED, predicted to lead
investigators to the theorist. Below it is the build record, with the
theorist named as author. That is the same major reveal as today, reached
from the player's own goal instead of the theorist's instruction.

**Fun beat:** the whispered fight, played while hiding. The sweep is physical:
shelf ends carry row numbers, and the supervisor reads badge numbers aloud
row by row. The player can act, not only talk:

- Move to another row, or kill the aisle lights at the panel (Army
  infrastructure). Either buys one row.
- Let the theorist walk out as "the inspector" and stall the auditors. This is
  his skill and his choice to risk being seen. It buys two rows and gives him
  a debt to repay in 2C.
- Settle the name choice: keep his name, or let him erase it (kept as is).
- Read the access section (optional): it shows the three checks, which is her
  sharpest line to him (kept).

**Clock:** the row count (beats with `verbatim: true`, each one guarded by the
facts above): "Row nine." "Row seven." "The next row." If the sweep reaches
them, the supervisor sees them. He does not raise the alarm, because he is
Michelle's recruit (kept). But he says he has to call something in within five
minutes. If they carry the stolen badge, he reads it, knows the number, and
pockets it. **Costs:** `archive_alarm_raised` (2C opens with Rebecca already
told), `stolen_badge` lost, and the name choice is made by default (kept).
Michelle's reply still arrives, because 2C needs it. The supervisor hands
Kristin the printout and says only "This came through for you." That hints
at whose side he is on without saying it.

**Michelle's reply:** the medical terminal prints its line (kept). The ticket
header matches the "HELD" code on her own record. Kristin saw that code in her
first search, so the match is easy to notice and needs no extra reading beat.

**Conversation hooks**

| Hook | The player can ask or say | What it unlocks | Companion stance |
| --- | --- | --- | --- |
| The build record names the theorist | Confront him, in whispers | His admission and reform claim (kept) | He argues back, then asks to erase his name. He withholds how he knows the readers. |
| The access section | Read it to him | The three-checks confrontation | He says nothing (kept) |
| "LINKED: SCHWEITZER" | Ask him why she was left behind | He doesn't know, and says so. That is honest, not a hint. | |
| The sweep's row count | Ask him to stall them | His bluff buys two rows | He goes, and is seen |
| The printed line ending "Shelly" | Type one reply | Michelle answers once (kept) | |

## 2C The Corridor

**Entry:** kept: the guards close both ends, and Rebecca walks in and makes
her offer. New wording reads the earlier choices:

- `tech_knocked_out` and found: "You left one of my contractors in a pump
  shed," Rebecca says. "I can make that go away, or I can make it the only
  thing anyone remembers about you." The body becomes leverage.
- `archive_alarm_raised`: she already knows what they read.
- The theorist stalled the sweep: she greets him by name. "I saw you in my
  archive."

**Goal:** decide what to do with the evidence, then get down to Michelle.
**Signals for the choice**, all in the world and not in a speech:

- The uplink sits at one end, its amber monitor light steady (kept).
- At the other end the carts stand loaded. A hand shows through a cart's
  slats, and a voice asks, "Is someone there?"
- A guard starts unstrapping the first cart to roll it to the freight lift.
- The theorist argues for one side only: "Send it. Everything else is a
  gesture." That is his want, not a menu. The `theorist_choice_2c` recital is
  removed.

**Fun beat:** Rebecca, face to face, the purge order, and the theorist's cold
or warm yes (kept). Then a real choice made with the feet.

**Clock:** the carts leave one by one. The beats say "One cart rolls into the
freight lift. Two left." and then "One left." If Kristin commits to neither
before the last cart goes, the cost is `carts_gone`. 3A's entry then has
Michelle ask after the people in those carts, whose transfers she had held for
weeks, and the answer is that they were moved out. (Don't name a group number
here: Michelle's own group is C-118, and she is in the block, not in a cart.) The purge alarm still drives them out (kept). This replaces
"nothing is gained or lost" with a loss the player can feel.

**Exit signal (the transit token's job):** Michelle's ticket arrives on the
nearest panel (kept). It now says the way down is the transfer stairs, and
that the doors there "take the notched key I left you." At the corridor's end
is a steel stair door with a lock cut in three square notches (a new visible
object). The token's own description already says its notches match the
rubbing. That is two signals. Fallback if the token is gone or broken: the
theorist runs a card through the reader ("three checks") and the door opens,
but its alarm sounds. The cost is `transfer_door_forced`, so 3A's lockdown
starts sooner.

**Conversation hooks**

| Hook | The player can ask or say | What it unlocks | Companion stance |
| --- | --- | --- | --- |
| Rebecca's offer | Bargain, bluff, threaten, refuse, or stay silent | Her purge order and the theorist's yes (kept) | The theorist negotiates for himself, not for Kristin |
| The body (if any) | Deny it, own it, or turn it back on her | Her leverage or her respect (wording only) | |
| The voice in the cart | Answer it | The rescue choice made concrete | |
| The amber light | Ask what it means | "Whatever goes out will be seen" (kept) | The theorist: "Good. Let them see." |
| Michelle's ticket | Read it, then try the stair door | The token's use | The theorist recognises the notched lock and says nothing about the token. Kristin carries it. |

**The stairs are part of the exit.** The 2C exit needs a new fact,
`transfer_stairs_reached`. Two bridges commit it: one from
`transfer_door_opened` (the token) and one from `transfer_door_forced` (the
card). The purge-alarm recovery commits `transfer_door_forced`, so a player
who never touches the door still gets out, at the forced-door cost. If the
player says "go down the stairs" while holding the token, the engine should
perform the unlocking step itself (the prerequisite-steps rule). Check that
the token's held state is visible to that rule.
