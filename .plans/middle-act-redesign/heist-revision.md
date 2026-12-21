# Heist revision v2: one case, real choices, decisions laid out in prose (2026-12-21)

Owner direction, in order:

1. The middle must not be about reading records, copying files or working
   terminals. The files are a MacGuffin (Death Star plans): one object, never
   studied, back at the end.
2. Choices: 2B is a physical heist; the case is a bargaining chip in 2C and the
   key to the broadcast in 3C; every other screen beat in 2A through 3B is
   converted too.
3. **Narration lays out the major decisions in prose**, as Kristin working out
   her options herself, or reading non-verbal hints from the theorist or the
   friend, or conferring with a companion where the plot allows. The theorist
   must never have to explain each next step. (Owner, 2026-12-21.)

This version folds in the Opus editor's review of v1 (fake 2C choice, three
evidence objects in 3C, bait told not found, passive 2B verbs, dangling plants).

## Rule that keeps this safe

**Keep the fact graph connected; rename a fact when its meaning changes.** The
bridges, exits and endings keep working because the facts they read still get
set. A fact whose meaning changes gets a new role-based id, with every reader
swept in the same edit (never leave `player_file_read` meaning "has the case").

## One MacGuffin: the data case

The thing `evidence_backup` ("Portable data case", 3C) and the thing
`copied_secret_system_files` become **one object, the data case**, id
`evidence_case`. It is the sealed case on the audit desk in 2B. It holds the
system's files and the prisoner locations; nobody opens it on screen.

- 2B: the player takes it (physical).
- 2C: Rebecca wants it. Three real choices (below).
- 3A: held up as the official's proof when the player still has it.
- 3B/3C: it is on Rebecca's desk, in her hands as she flees, or still with the
  player; in every branch the player's last act is plugging it into the
  broadcast mast. `finale_evidence_package` and `phase_file` fold into it. The
  optional Phase Two epilogue (N-3) becomes "the one file on the case nobody
  opened", reached the same way as today (`archive_copies_distributed`).

Custody is by fact `on_assert` moves, as the 2B name facts do today. The three
2C branches each set a custody fact.

## Decision prose (new rule, applies to every decision point)

Each decision point has an authored, deterministic line (a scene beat or entry
addition, verbatim) written as Kristin's own deliberation or a wordless hint,
so the player sees the options without anyone explaining them. The line names
each option in the world's own nouns. Decision points:

| Where | Options named in the prose | Hint carrier |
| --- | --- | --- |
| 2A gate | talk the supervisor in; take the county tech's badge | Kristin sees the badge on the lanyard and the supervisor's raised voice at the manifold |
| 2B case | fake radio call; binder-cart diversion; the badge past the reader | Kristin counts the clerk's habits; the theorist's glance at the cart |
| 2B plate | scrape it off or leave it | the theorist's thumb on the plate (wordless) |
| 2C Rebecca | hand over, hand over a swapped case, refuse | the theorist's hand on the latch (wordless), Rebecca's tablet |
| 3A official | show the case; Michelle vouches; the changed word | Michelle's look at the radio; the case's seal |
| 3B office | the pull of the case on the desk, the guards at the door | Kristin reading the room |

A structural test checks each decision beat names every option noun.

## 2B, new shape: "The Audit Office"

Entry: the sweep is already working down the aisles; the sealed case sits chained
to the audit desk under the eye of an audit clerk. The clock is real: the radio
reports the knocked-out tech (U5) and the sweep starts checking badges.

| Storylet | Replaces | Player verbs | Commits |
| --- | --- | --- | --- |
| SL-2B-A The Chained Case | Her Own File | r1 send the clerk away with a fake radio call; r2 have the theorist topple the binder cart and take the case; r3 (only if `badge_taken`) have the theorist walk the badge past the sweep's reader to draw the clerk | `case_taken` (was `player_file_read`) |
| SL-2B-B The Photo and the Plate | $theorist's Name Is in the Records | Lifting the case, her own photo is pinned under it, stamped RETAINED over the loop voice's title (she finds the bait reveal herself). The case's brass plate names the theorist as the system's architect; he scrapes it off or she tells him to leave it | the same reveal facts as today, set by r4 keep / r5 erase |
| SL-2B-E The Reader | The Badge Checks | the theorist walks the badge past the handheld reader (a live demo of the three checks, which she watched at the gate) | `badge_checks_read` (needs `badge_taken`) |
| SL-2B-C The Note | Friend Answers Once | a runner slips a folded note with the nickname only Kristin uses; she writes one word back | `friend_resistance_known`, `friend_reply_received` |
| SL-2B-D Caught by the Sweep | The Audit Reaches the Stacks | recovery path now costs something: the supervisor's radio says "Let the woman walk. Coordinator's orders." and the badge is confiscated; Rebecca opens 2C already knowing (`sweep_let_them_walk`) | recovery still commits the case and the reveals |
| SL-2B-F, SL-2B-G | Held Transfers, Ticket Header | cut; their readers (2C-G gate, 2C-D and 3A wording) are rewired in the same edit | n/a |

## 2C, new shape: the case is the price

Rebecca's offer stands (help remove the Director, get Michelle), the theorist's
cold yes stays, and she does not leave. She names her price: the case, for the
carts held and Michelle's block opened.

| Branch | What the player does | Result |
| --- | --- | --- |
| Refuse (r3) | keeps the case | Rebecca seals the detention sectors as she leaves (`detention_sectors_sealed` finally has a cause); the carts roll (`carts_gone`); player keeps the case |
| Hand over (r4) | gives it to Rebecca | carts held; the case moves to Rebecca; the player must win it back in 3B/3C |
| Swap (r5) | the theorist, who can open his own lock, swaps the contents; hands her an empty case | carts held; player keeps the real case; in 3B Rebecca's guards are waiting (`executive_expects_decoy`) |

The uplink item, SL-2C-H (monitor light), `uplink_eye_seen` and the "send the
files" wording are retired. SL-2C-G (cart tags) becomes "ask the people in the
carts"; a captive answers through the slats. `committed_to_transmit`,
`committed_to_rescue`, `evidence_not_transmitted` are renamed by their new role
(`case_kept`, `case_handed_over`, `case_with_executive`); their readers (the
purge nudge, 3A and 3B entry wording) are swept.

## Other screen beats

| Where | Beat | Becomes |
| --- | --- | --- |
| 2A SL-2A-F | reads the alarm log | asks the supervisor how often it has fired |
| 2A SL-2A-B, -H | gauge, camera | unchanged (looking, not a terminal) |
| 3A SL-3A-B r1 | reads the monitor script | listens to the captive say it |
| 3A SL-3A-J r1 | the official reads his entry | holds up the case; he knows the seal. Available only while the player holds the case; r2, r3 unchanged |
| 3B SL-3B-A | uses the inspection console | opens the relief valves (keep the water chain) |
| 3B SL-3B-D | reads the Director's remote channel | hears him on the intercom |
| 3C SL-3C-A | sends evidence from a screen | plugs the case into the broadcast mast (new fixed thing) |
| 3C SL-3C-B | takes the backup from Rebecca | same, plus a branch where the player keeps it from her grip |
| 3C SL-3C-E | opens the file in the archive copies | "the file nobody opened" |

## Tests (test-first)

1. Class guard: no `earn_when` or `intent` from 2A through 3B may use device
   nouns (terminal, console, screen, uplink, queue, upload, monitor, log).
   Exemptions are a short named list.
2. Structural tests per storylet: facts committed, no command ties, every
   fact a bridge needs has a delivery.
3. Custody: the case is held by the player after each 2B route; each 2C branch
   moves it as stated; 3C plugging in is reachable from all three branches.
4. Decision prose: every decision beat names each option noun.
5. Canon journey, 3C prefix builder and the old pinned tests updated.
6. `prose-for-review.md` regenerated.

## Order of work

V1 2B heist (red tests, story, green) → V2 2C dilemma and case custody →
V3 3A/3B/3C conversions and the single payoff → V4 costs (`carts_gone` in the
ending, the sweep, the plate readers) → full suite once → prose for review.
Stretch only if time allows: `blocks_sealed_late`, `theorist_hurt_at_relay`.

## Honest limits

The three-way 2C choice and the 2B pacing need a playthrough. Whether a
conditional placement or a recovery that commits a cost fact is supported is
proved first by a structural test (V2 red task).
