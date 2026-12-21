# Heist revision: the files become a prop (2026-12-21)

Owner direction: the middle must not be about reading records, copying files or
working terminals. The files are a MacGuffin, like the Death Star plans: one
object the player carries, that matters again in the final attack, and whose
contents nobody studies.

Owner choices: (1) 2B becomes a physical heist; (2) the drive is a bargaining
chip in 2C and the key to the broadcast in 3C; (3) every other screen beat in
2A through 3B is converted too.

## Rule that keeps this safe

**Keep the fact graph, change the carriers.** Every fact id below stays, so
the bridges, exits, gates, endings and the 3B confession keep working. What
changes is the action that earns each fact, and the prose. The thing
`copied_secret_system_files` keeps its id and its custody rules; its display
name becomes "evidence drive" with the old names kept as aliases.

## The drive (custody on every branch)

- Taken in 2B. It is carried through 2C (Rebecca asks for it), 3A (shown, never
  read) and plugged into the broadcast mast in 3C.
- Today the move to the player is tied to `theorist_name_kept` or
  `theorist_name_erased`. That stays, and the miss-window recovery path keeps
  giving it too.
- Rebecca's offer in 2C is Michelle in exchange for the drive. The player can
  only refuse (existing SL-2C-C answers: speak, bluff, threaten, refuse, stay
  silent). There is no hand-over branch, so the drive can never leave the
  player and the 3C mast beat is always reachable.

## 2B, new shape: "The Audit Office"

Entry: the sweep is already working down the aisles. The drive sits in a sealed
case on the glass-walled audit desk at the end of the stacks. The theorist
knows it is there because he built the case's lock. The clock is real: the
radio in 2B reports the knocked-out pump tech (U5), and the sweep starts
checking badges at the aisle ends. If the player took the tech's badge, that
badge is now a liability.

Storylets (all physical or spoken; no screens):

| New | Replaces | What the player does | Facts it commits |
| --- | --- | --- | --- |
| SL-2B-A The Sealed Case | Her Own File | Wait for the clerk to step out and take the case (r1), or tell the theorist to knock over the binder cart as a diversion and take it (r2). | `player_file_read` (kept id; meaning: she has the case) |
| SL-2B-B The Plate | $theorist's Name Is in the Records | The case carries a brass plate naming him as the system's architect. He asks to scrape it off before they leave; the player lets him or tells him to leave it. | the same facts as today (`theorist_name_kept` / `theorist_name_erased` and the facts both set) |
| SL-2B-E The Badge Checks | The Badge Checks | The theorist, hearing the sweep leader, recites the three things readers check; the player sees how he knew. | `badge_checks_read` |
| SL-2B-F The Held Carts | The Held Transfers | From the stacks window, the player sees transfer carts parked on the dock below, tagged for next week. | `held_transfers_seen` |
| SL-2B-C The Note | Friend Answers Once | A runner from the clerk's office, one of Michelle's recruits, slips Kristin a folded note with the nickname only Kristin uses. The player writes one word back. | `friend_resistance_known`, `friend_reply_received` |
| SL-2B-G The Same Hand | The Ticket Header | The note and the dock tags carry the same closing code in the same hand. | `ticket_header_matched` |

Carrier table for the reveals the terminals used to carry:

| Reveal | Old carrier | New carrier |
| --- | --- | --- |
| Kristin was bait; the calm voice is the antagonist | her file | the clerk, caught at the desk, says her photo has sat there for weeks and that "the Director" wanted her to come looking. The calm voice on the loop is the Director's. (`player_was_bait`, `loop_voice_named`) |
| The theorist wrote the system | reading the author record | his whispered confession between the shelves (outline 2B.3 already does this) and the plate. (`theorist_secret_system_role_known`) |
| Michelle is alive and working inside | typing on the medical terminal | the folded note (above). |
| Held transfers and the sensor-fault excuse | terminal queue and ticket header | the parked carts and the note's closing code. |
| The three things the readers check | the access section of the record | the theorist's own mouth. |

## Other screen beats (inventory)

| Where | Beat | Becomes |
| --- | --- | --- |
| 2A SL-2A-F | reads the alarm log | asks the supervisor how often the alarm has fired; he tells the forty-closed-alarms story out loud |
| 2A SL-2A-H | watches the camera | unchanged (looking, not a terminal) |
| 2C SL-2C-D r3 | starts sending the files from the uplink | keeps the drive and refuses Rebecca; the facts stay |
| 2C SL-2C-G | reads the cart tags | asks the people in the carts; a captive answers through the slats |
| 2C SL-2C-H | checks the uplink monitor light | cut (no uplink in the middle act; `uplink_eye_seen` retired) |
| 3A SL-3A-B r1 | reads the monitor script | listens to the captive say the script |
| 3A SL-3A-J r1 | the official reads his own entry in the copied files | the theorist stands before the official and says what he wrote; r2 and r3 unchanged |
| 3B SL-3B-A | uses the inspection console to feed false alarms | trips the pull stations along the corridors |
| 3B SL-3B-D | reads the antagonist's remote channel | hears him on the intercom locking down the office |
| 3C SL-3C-A | sends evidence from a screen | plugs the drive into the broadcast mast (the payoff) |
| 3C SL-3C-B, 3C-E | the executive's archive backup, opening the Phase One file | unchanged (final act, separate object) |

## Tests (test-first)

1. One class-level guard: no `earn_when` or `intent` from 2A through 3B may use
   terminal, console, screen, log, queue, copy, upload, record or file verbs.
   3C is exempt for the mast.
2. Structural tests for each new storylet (facts committed, evidence routes,
   no ties), in the style of `tests/test_middle_act_u3.py`.
3. The drive's custody: it is held by the player after each 2B route, still
   held on entry to 2C, 3A and 3C.
4. Canon journey and the 3C prefix builder updated to walk the new steps.
5. `prose-for-review.md` is regenerated after the rewrite.

## Cost

2B is a rewrite of seven storylets plus an outline and a new character (the
clerk). Everything else is a one-storylet edit each. The fact graph does not
change, so downstream scenes need prose edits, not rewiring.
