# Diagnosis: why the middle plays dull and lost

Part of [the middle-act redesign](../middle-act-redesign.md). Read this for the
evidence behind each owner complaint. Every claim cites the current
`data/stories/continuity-initiative/source/` files or the output of a local
tool: `scripts/impact_report.py`, `scripts/branch_report.py` or
`scripts/gap_rules.py`, run 2026-12-21. `.plans/game-path-completion-matrix.md`
is stale (it uses old ids and storylets that are gone), so nothing here cites it.

## Why the October redesign did not fix it

`.plans/game-reimagination/act2-redesign.md` and `whole-story-pacing.md` shipped
the right rules: open in motion, one set piece done with the hands, a person in
the way. Two things undid them in practice.

- **The set pieces turned back into reading.** The 2A set piece is "feel the
  cooling lines, read the gauge, trace the vent" (2A.yaml:314). Its optional
  beats are reading the alarm log (2A:550), tracing the return line (2A:608),
  looking at the badges (2A:491) and looking at the camera (2A:669). In 2B,
  five of seven earn lines are terminal work (2B:317, 505, 655, 710, 771). In
  2C three of six are labels or lights (2C:593, 650, 705). In 3A six of
  thirteen are reading or watching (3A:362, 448, 535, 683, 742, 860).
- **The people in the way recite the solution.** The supervisor's opening line
  is the answer key: "Put your hands on the lines, read the gauge, trace the
  vent, and tell me exactly what is failing" (2A.yaml:40). The theorist's 2B
  opening is too: "Use the archive terminals. Pull your own file first"
  (2B.yaml:32). So is his 2C line, which lists both options and ends "Pick one"
  (`lines.theorist_choice_2c`, 2C.yaml:815). A person who tells you exactly
  what satisfies them is not in the way.

## Problem 1: boring

| Where | What the player does | Evidence |
| --- | --- | --- |
| 2A | Plays building inspector: touch, read, trace, explain | 2A.yaml:40 entry; SL-2A-B, SL-2A-C, SL-2A-F, SL-2A-G |
| 2A | Clicks a console that "cannot open detention cells or change the main flood controls" | `inspection_console_used` delivery, 2A.yaml:155-161 |
| 2B | Pulls a file, reads an access section, opens a queue, compares a ticket header, types a reply | 2B.yaml:317, 655, 710, 771, 505 |
| 2C | Reads cart tags and a monitor light before choosing | SL-2C-G, SL-2C-H |
| 3A | Reads records, tags, a panel; listens to a radio; watches a reader | 3A.yaml:362, 448, 535, 683, 742, 860 |
| 3B | Uses the inspection console to make false alarms | SL-3B-A, 3B.yaml:240 |

Hiding is only ever a whisper rule ("every word has to stay a whisper",
2B.yaml:240). The player never actually hides, moves, distracts or bluffs
anyone. The only bluff anywhere in the span is "answers $executive's offer by
... bluffing" (2C.yaml:307), and the scene goes on the same way whatever the
answer.

## Problem 2: pressure with no teeth

- **Every recovery gives the whole outcome.** `sl_2b_d` (2B.yaml:536-596)
  commits `theorist_name_kept`, `secret_system_evidence`,
  `friend_reply_received` and every other archive fact. The missed audit costs
  only the name choice, which is quietly made for the player. `sl_2c_e`
  (2C.yaml:482-535) commits the combined plan. The 2C outline says outright
  that "nothing is gained or lost" (2C.yaml:79). `sl_2a_d` grants corridor
  access plus `cover_suspected`.
- **`cover_suspected` changes one sentence.** The impact report says its only
  reader is "scene 2B picks entry wording by it". The sweep is not faster or
  closer in any beat.
- **Clocks nobody reads.** The impact reports show no reader at all for the
  two Act 3 clock facts, `relay_power_failing` (3B) and
  `detention_lockdown_spreading` (3A). When they fire, nothing changes.
  `purge_clock_started` is read only by a bridge gate. (Observation facts
  such as `alarm_log_read` and `supervisor_convinced` also have no reader. The
  story-gap guide says that is intended, because those facts only record that
  something happened, so they are not counted as faults here.)
- **Hurry lines with no count behind them.** The theorist says "Two minutes...
  Then we go, with it or without it." and "do it in the next minute"
  (2B.yaml:898-899). Diana says "I can keep them looking at me for one more
  minute" (2C.yaml:807). The 2B entry says "a few minutes" and "barely a
  minute" (2B.yaml:32, 36). The purge "begins within hours" (2C.yaml:814). No
  number goes down, and nothing happens when it would run out.
- **Clocks are fixed scene turns.** Every beat uses a fixed `at_turn` (for
  example `audit_window_2b` at 5, `purge_window_2c` at 5). Nothing escalates
  from something the player did.

## Problem 3: nothing in the narrative says what to do

| Gate (what a scene needs) | What tells the player today | Fault |
| --- | --- | --- |
| 2A diagnosis | The supervisor's opening line lists the steps | Recited, not discovered |
| 2A → 2B: go to the archive | Exit bridge only: "Behind it, the cooling-service panel leads into the records archive" (2A.yaml:827) | Said after the fact; nothing before it points at the archive |
| 2B own file | The theorist: "Pull your own file first" | Recited; the player's real goal (Josephine) never leads there |
| 2B reply to Josephine | Text appears only inside the SL-2B-B realization | OK, but only after the name choice |
| 2C choice | `theorist_choice_2c` lists both options | Recited |
| 3A medical level | "She points toward the medical level, where the experiment records wait" (3A.yaml:909, 919) | An instruction, and the records are not there (see below) |
| 3A official | "The senior official waits among the government prisoners" (3A.yaml:910) | No reason given to talk to him |
| 3A signal | Only `nudge_text` after stalling: Josephine "is holding the radio out" | Fine as a nudge, but nothing earlier says why now |

## Problem 4: Act 3 branches with no way forward

- **The official is behind a gate with no reason.** `sl_3a_d` (the codes)
  needs `behavioral_experiments_known` (3A.yaml:458-460). The only in-world
  hint is that he "waits". Nothing says the codes exist until he speaks.
- **The experiment records are a dead end, for three reasons.**
  1. The item `detention_medical_records` is placed only by an `on_assert`
     effect of `behavioral_experiments_known` (3A.yaml:129-132). Before that
     fact is set, the world holds no records, so the narrator, which may only
     show what the world holds, cannot find any.
  2. The narration says "experiment records" (3A.yaml:909, 919), but the
     item's aliases are "medical records" and "survivor records"
     (catalog.yaml, `detention_medical_records`). "Experiment records" matches
     only as match-evidence words in SL-3A-B-R1 and SL-3A-E-R1
     (3A.match.yaml:87, 148).
  3. Once "enters the medical level" (SL-3A-B-R2) uses up SL-3A-B, only the
     optional SL-3A-E is left, and it closes at turn 7 (3A.yaml:395-398). The
     project history (docs/project-history.md:57) records a player typing
     "read the experiment records" nine times with nothing happening and no
     reason given. Even when it works, `conditioned_release_plan_known` is
     read by nothing after 3A (impact report).
- **The transit token has no job after 1C.** It is found in 1B and used once,
  in 1C, only on the "secure the route" branch, where the theorist "uses the
  $route_clue.noun to open it" (1C.yaml:521). 2A still lists `route_clue` in
  `items` (2A.yaml:20), but nothing in 2A to 3C uses it. Its catalog entry
  keeps a `destroyed` state and a "matches the rubbing" description
  (catalog.yaml, `route_clue`) that promise a use the story never delivers.
- **The 3A deadline fires before it has been earned.** `override_deadline_3a`
  (3A.yaml:197-203) has no `when:`. At turn 9 it says "The emergency-gate
  authorization will expire soon" and sets `override_codes_deadline_known`,
  even if the player has never met the official.
- **An earn line that is not a player action.** SL-3A-C-R1's `earn_when` is
  "Players may lead the prisoners to the checkpoints or surface gates."
  (3A.yaml:592). The surface gates are in `facility_escape`, not in this scene.

## Story-coherence faults

1. **The badges.** "One night in $theorist's hideout has turned years of leaked
   ... documents into two inspector badges" (2A.yaml:40). The real explanation
   is hidden until 2B, where the readers check three things he designed. Until
   then the player is asked to accept a night's forgery that defeats a federal
   facility.
2. **The 1C route is thrown away.** On the "secure the route" branch the
   theorist opens the service entrance and says "We know the way now. We come
   back ready" (1C.yaml:521). 2A then walks in through the front gate as
   inspectors. The only trace of the route is one 2A entry line about "the
   second checkpoint" (2A.yaml:47).
3. **3B co-location.** 3B places the player in `security_corridors` and the
   inspection console in `infrastructure_corridors` (3B.yaml:168-175). Its
   entry still says warnings "flash on the inspection console" (3B.yaml:30),
   and SL-3B-A expects her to use it. `gap_rules.py destruction_3b` reports
   nothing, so the tool does not catch this. Whether the engine lets her use
   the console from another place is untested.
4. **Plants that land only if the player reads optional text.** The return
   line feeding the pumps (needed by the 3C pumps and barrier) is only in
   optional SL-2A-G, which nothing reads. The console's limits (needed by
   3B's decoy) arrive only inside the 2A outcome text.
5. **Pressure says hours and minutes, but the game counts turns.** The purge
   "begins within hours" (2C), and the codes "will expire soon" (3A). The
   facts never connect these to anything the player can see go down.
