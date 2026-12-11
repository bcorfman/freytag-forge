# 1C second half: The Watch (revision 4)

Status: design only. No story, source, test or code file was edited.

**Changes from revision 3:**
1. The height cue is removed. The reason to risk the watch is now a partial
   match between a group number in $friend's handwriting and a large number
   stenciled on a captive's blanket.
2. The captives wear long-sleeved grey intake uniforms under the blankets, so
   a watch can be hidden on a wrist. Wrist tags go on at intake.
3. $theorist does no matching. He argues for the service entrance, allows the
   other choice, and states the risk. The group's hidden canon now comes from
   $friend's own card files, so nothing new is said about him.

## The number chain, built from what exists

### What the sources give

- 1B: under the park bench $player recovers $friend's transit token
  (`route_clue`), a "handwritten number sequence" (`coded_clue`,
  `catalog.yaml:432-438`) and the photograph. All three move to $player together
  (`1B.yaml:125-138`). 1B's exit needs the token (`1B.yaml:832-834`), so on
  the normal path into 1C she holds the sequence too.
- Matching token and sequence "identifies a freight route out of the city"
  (`1B.yaml:85`, `:371`). That route is what brings them to the terminal
  (`1C.yaml:32`, "$friend's lead").
- The 1B notes leave part of the sequence open on purpose: "The
  $coded_clue.noun remains unresolved context for later interpretation"
  (`1B.yaml:341`).
- 1B hidden canon: $friend's confidential source was $theorist
  (`1B.yaml:72`).
- 1A has no number tied to $friend herself. Her phone passcode is never stated
  (`1A.yaml:85`), and the card's files are about centres, not codes.

**Verdict: the existing sequence can honestly carry this.** It needs one NEW
detail: an unresolved last group.

### The clue number

- **NEW, in 1B's route-match text:** the sequence ends with one group that fits
  nothing on the token, a letter and three digits, `$coded_clue.group`
  (catalog value, e.g. `C-118`), underlined twice. Proposed sentence for SL-1B
  route-match: "One group at the end, $coded_clue.group, underlined twice, fits
  nothing on the token."
- **What it is (hidden canon, NEW; the player is not told in 1C):** the
  transfer group $friend found her own name under, in the program files she
  copied onto the card she hid for $player in 1A (`key_evidence`). She wrote it
  at the end of the sequence and underlined it. This needs no new fact about
  $theorist.
  - Text touched: the hidden-canon notes only, in 1A's `brief` (the card's
    files) and in 1B's `brief` (the sequence). No player-facing 1A text
    changes.
  - Optional later reveal: in 3A, $friend can say where she found it.

### How she learns the group matters before the ramp (1C first half)

- **NEW, in the 1C first half:** a dispatch board on the loading docks lists
  tonight's transfer groups in the same letter-and-three-digits format, with
  times: "C-114 21:50 · C-118 22:40 · C-121 23:30". Placement: `dispatch_board`,
  `parent: loading_docks`, `text: chalked by the loading doors, beside the water
  pallets`.
- **Plant realization** (new small storylet, or a line added to SL-1C-A's
  activity proof). Earned by reading the board, or by comparing it with the
  sequence. Text: "One line on the board matches the group at the end of
  $friend's sequence: $coded_clue.group, 22:40. It leaves tonight." Fact
  `friend_group_matched`. This tells her the group is a transfer group, that
  $friend wrote it, and that it leaves tonight. It does not say $friend is on
  it.
- The cue for the board rides on $theorist's existing dock cue: "Check the
  loading docks for signs of activity." (`1C.yaml:91`). No new pointer is
  needed.

### What she sees at the ramp

- A transfer van at the dock ramp under floodlights, about ten metres from the
  water pallets. Captives in long-sleeved grey uniforms and grey blankets, hoods
  up, groggy, walking: alive.
- Each blanket's back is stenciled in white with its group, letters about 15
  centimetres tall. That is readable at ten metres under floodlights, the way a
  parking-bay number is. Most read C-114.
- One woman's blanket reads "C-11", with the last digit lost in a fold of the
  hood. It is the same prefix as $friend's group: a real match, but not a
  conclusive one. It could be 114 or 118, and a group holds dozens of
  people. 1C stays uncertain.
- The watch is touched once: $player checks the time against the board's 22:40.

### $theorist's line (fires at the ramp once the blankets are shown)

He does no matching. $player compares the stencils with the board and the
sequence herself. He argues for the entrance, allows the other choice, and
states the risk. His knowledge of the guards' habits is the only hint of his
past.

One line for every player (no gate; the player and $theorist are both here for
$friend, and the clue-number match is the evidence):

> $theorist says, "Every guard is on the ramp, so the service entrance is ours if
> we go now and nobody sees us. If you think she's down there, you might be able
> to slip something of yours in her hand without being seen. But if they see you
> cross, we lose the entrance."

### Stall line (turn-4 beat, gated on no outcome yet; no `nudge_text`)

> The van's driver starts the engine. The hooded woman reaches the foot of the
> ramp, and the nearer guard turns toward the pallets before he looks away.

The beat sets `van_departure_warned`.

### Accepted actions (unchanged from revision 3)

Any plausible way of reaching her earns the beat: crossing to her, touching
her, calling to her, or handing her something. Handing something over gives the
watch (r1, `player_watch_given`). The watch goes under her long sleeve. Reaching
her without a hand-over is r2. Offering any other item counts as reaching her,
and $player keeps the item. Either way the route is lost.

## Payoffs

- **2A carry:** r1, "$player's wrist feels wrong without the watch."; r2, "$player
  can still feel the rough blanket under her fingers."
- **2B (neutral):** the held transfer queue lists group $coded_clue.group,
  pushed back like the rest. It names a group, not a person.
- **3A, at arm's length (r1):** $friend's sleeve rides up as she steps back.
  $player's watch is on her wrist, above an intake tag stamped
  $coded_clue.group. She checks it before the next message in the loop. The tag
  shows the full group number the hood hid. The watch shows it was her.
- **3A (r2):** $friend says someone touched her hand at the ramp, and she
  thought she had dreamed it.
- **Wrist tags:** they go on at intake in the detention block, which is where
  the trip's dose wears off (`3A.yaml:67`). In 1C the wrists are under the
  sleeves and are not described. The "week old" date becomes "already past"
  (3A `:67`, `:111`, `:178`, `:631`; 2C `:79`, `:629`, `:649`). 3A.1 gains the
  clause "tags go on at intake".

## NEW to declare

- `$coded_clue.group` (catalog value on `coded_clue`). The 1B route-match
  sentence. The hidden-canon notes in the 1A and 1B briefs: she found her own
  group in the card's files.
- Items and placements: `dispatch_board` (1C, loading docks), `transfer_van`
  and `dock_ramp` (1C), `player_watch` (catalog, held by $player). The captives'
  uniforms and stenciled blankets are placement text on `captives`.
- New facts, exactly four:
  1. `friend_group_matched`: $player matched the dispatch board to the last
     group of $friend's sequence.
  2. `possible_friend_reached`: $player reached the hooded woman at the ramp.
  3. `player_watch_given`: $player put her watch into the woman's hand.
  4. `van_departure_warned`: set by the turn-4 stall beat.
- Existing facts reused: `service_level_access_known` (route branch),
  `facility_infiltration_needed`, `friend_possible_sighting`.

Removed: the observation-shaft view, `prisoner_number_record`,
`processing_numbers_copied`, `evidence_gap_processing_numbers`, the old SL-1C-B
offer, and the 3C `collapse_3c` gap variant.

## Why earlier designs were dropped

1. Copy the numbers: no motive, and it claimed a records match that does not exist.
2. Her number from the shaft: unreadable at that distance, and a bare number means nothing.
3. Glasses gesture: kept the flawed shaft set-up with a faint cue.
4. Height cue: too thin a reason to risk anything on a hooded stranger.
5. Lesson: a cue large enough to see, tied to something $friend left her, and a
   choice she makes for her own reasons.
