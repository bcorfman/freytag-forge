# Middle-act redesign: from the gate to the escape (2A to the start of 3C)

Status: design for owner review, 2026-12-21. Nothing here is built. No story
source, code or test has changed. After the owner approves, Claude drafts the
prose one work unit at a time. Each unit goes in through the story CLI, then
`python -m storygame.runtime.entry_snapshots write`.

Scope: from the facility gate (2A, `source/scenes/2A.yaml`) to the start of
3C, where the captives are ready to escape. 3B is the climax, so its structure
is kept. Its office chain and decoys get the same fixes as Act 2. The 3C
finale is kept. Only its wording reads the new cost facts.

## Owner decisions and scope (2026-12-21)

- All eight decisions below accepted as recommended (owner).
- Scope for the two-day push: **U1 to U5 plus an emotional pass** (one deliberate
  emotional beat per scene, written into U3, U4 and U5). U6 to U9 wait for a
  playtest. Work runs on branch `story/middle-act-redesign` in its own git
  worktree (`/home/bcorfman/dev/freytag-middle`); nothing is pushed or merged
  without the owner's word.
- Method per unit: red structural tests first (Ringer, must fail on assertions
  only), then the story edits through the story CLI, then a Ringer task that
  updates old pinned tests, then targeted checks. Full suite once at the end.
- Status: see [work units](middle-act-redesign/work-units.md#status).

## Detail files

- [Diagnosis](middle-act-redesign/diagnosis.md): read this for the evidence behind each owner complaint, the story-coherence faults, and why the October redesign still plays dull.
- [Act 2 scenes](middle-act-redesign/act2-scenes.md): read this for the redesigned 2A, 2B and 2C, with each scene's conversation hooks.
- [Act 3 scenes](middle-act-redesign/act3-scenes.md): read this for 3A and 3B, the "what to do next" audit table, and the fixes for the experiment records and the transit token.
- [Pressure and engine](middle-act-redesign/pressure-and-engine.md): read this for every clock, what fires on timeout, how the player recovers, and what the engine can and cannot do today.
- [Work units](middle-act-redesign/work-units.md): read this for the files, keys and tests each change touches, and the build order.

## What is wrong, in one paragraph per complaint

1. **Boring.** The October redesign ("open in motion, one hands-on set piece, a
   person in the way") was the right idea. But each set piece still turned back
   into reading: a gauge, a tablet log, terminals, a transfer queue, cart tags,
   a monitor light, a console. Each person in the way can be satisfied by
   reading something to them. Of the 33 `earn_when` lines in 2A to 3A, 19 are
   earned by reading, checking, looking at or listening to something.
2. **Pressure with no teeth.** Every missed window's recovery hands the player
   the full outcome. The audit recovery in 2B commits the name choice, the
   files and Michelle's reply. The purge recovery in 2C "gains nothing and
   loses nothing" (2C outline). The two clocks in Act 3 are set and never read:
   the 3A lockdown (`detention_lockdown_spreading`) and the 3B relay failing
   (`relay_power_failing`). The doubted-cover cost from 2A changes one 2B
   sentence. The theorist's "Two minutes" line counts nothing.
3. **Nothing says what to do.** Where the story does say it, an advisor recites
   the steps. The supervisor lists "lines, gauge, vent" (2A entry). The theorist
   says "Pull your own file first" (2B entry). The theorist lists both 2C
   options (`theorist_choice_2c`). Michelle "points toward the medical level"
   (3A). Elsewhere the only guide is a nudge line after the player has stalled.
4. **Act 3 loses the thread.** The framed official's codes are locked behind
   visiting the medical level, with no in-world reason. The experiment records
   do not exist in the world until a fact puts them there, so "read the
   experiment records" finds nothing. The project history records nine
   repeated tries. The transit token's only use is optional and ends in 1C. The
   player carries it to the end with nothing to do with it.

Full evidence, with file and key names: [diagnosis](middle-act-redesign/diagnosis.md).

## The five biggest changes

1. **The gate is a con, not an exam (2A).** There are no forged badges. The pair
   arrive with hi-vis jackets and a printed work order. Two ways in show
   themselves. One is fast talk: the supervisor is shouting into his radio about
   his fortieth alarm that "upstairs" closed as a sensor fault, so whoever
   believes him wins him. The other is taking a real badge from a county pump
   tech working alone at the pump-shed side gate: distract him, trick him, or
   knock him out and hide him. Then badge through the side gate, away from the
   supervisor, with the theorist slipping through on the same opening. The
   theorist's line "The readers only check three things. A face
   isn't one of them." now explains why a stolen badge works, and it keeps the
   three-checks thread that pays off in 2B and 3A.
2. **What you did comes back to bite you.** A hidden tech is found in 2B, and
   that is what starts the audit sweep. Rebecca knows his name in 2C and uses
   it. Each clock is a count the narration reports aloud: the sweep's row
   number, the carts leaving one by one, holding blocks sealing. Each runs out
   into a real loss that a later scene reads. No loss is a dead end.
3. **The player's own goal is the breadcrumb.** In 2B, Kristin searches for
   Michelle's number, C-118-07, which she has carried since the park bench.
   Michelle's record links to "RETAINED" and to the build record. Nobody tells
   her which file to pull.
4. **Act 3 gets one spine: get the gate codes from a man who trusts no one.**
   Michelle states her problem, not the next step. The official is held in the
   treatment wing, so the experiments are on the way to him, not a gate in
   front of him. He wants to be believed. Kristin can show him his own
   "framed" entry in the copied files, which is their first real use. Or
   Michelle can vouch after he sees the treatment room. The experiment records
   are missing for a reason: Rebecca had them sent to her office tonight. A
   transfer slip on the empty cabinet says so, and 3B pays it off on her desk.
5. **The transit token is a key with a job.** Michelle's 2C ticket says the
   transfer stairs take "the notched key I left you." The stair door has a lock
   with three square notches, the same shape as the rubbing. The token opens
   the way down to her block. Reaching the stairs is part of leaving 2C, so
   the token cannot be skipped by accident. Without it, the theorist forces
   the door with a card and the alarm starts 3A's lockdown sooner. That is a
   cost, not a dead end.

## Rules that apply to every scene in the span

- **Two signals before every gate.** Before a fact gates anything, the player
  meets at least two separate in-world signals for it. One is a visible
  thing, which goes in the placement text or the entry. The other is a
  person's want or problem said aloud, which goes in `wants`, a speaker line,
  or an overheard line. A callback to the player's own goal can count.
- **The stuck ladder.** A stalled player gets in-fiction nudges that escalate,
  never a bare instruction. Step 1, at the nudge turn: the world moves, and the
  thing in question changes visibly. Step 2: a companion acts on it or argues
  for it, using `pressure_moments` and `nudge_text`. Step 3, at the missed
  window: the world forces the issue, and the player pays a cost.
- **Companions react, contribute, argue or hold back. They never recite.** The
  theorist and Michelle each have a want that sometimes runs against the
  player's. Asked "what now?", a companion gives one opinion tied to something
  visible, and keeps their reason. They do not give the list of steps.
- **Every "hurry" is a count.** Delete each urgency line that has no counter
  behind it. Each clock is a series of beats the narration reports, and its
  timeout sets a cost fact that a later scene reads.
- **Reading is the prize, not the task.** The main action of each scene is
  social or physical. A document arrives as what that action wins.

All five use fields that already exist and are tested: placement text,
`entry_additions`, `wants`, `pressure_moments`, `nudge_text`/`cue_text`, beats
with `when:`, incidents, and outcome costs. None needs a new narrator rule.

## The redesigned flow at a glance

| Scene | Player's goal | How the narration shows it | Fun beat | Real clock and its cost |
| --- | --- | --- | --- | --- |
| 2A The Gate | Get through the gate | The badge reader blinks red, the supervisor rants on his radio, and the pump tech's badge swings on its lanyard | Bluff the supervisor, or take the tech's badge (distract, trick or knock out and hide) | Supervisor's patience runs out: he escorts them in under watch and keeps the work order |
| 2B The Archive | Find Michelle's record | She carries C-118-07, and the terminals show a designation search | Search for her number: RETAINED and the build record, a whispered fight, then hide or let the theorist bluff the auditors | The sweep reads badge numbers row by row. Caught: the supervisor lets them go but must call it in, so 2C's guards are already waiting |
| 2C The Corridor | Send or save, then get down to Michelle | The amber light on the uplink; a voice from a cart; a guard unstrapping the first cart | Rebecca's offer, with the hidden tech used as leverage; the theorist's cold yes; the choice | Carts roll out one by one. Too late: those captives are gone, and 3A says so |
| 3A The Block | Get the gate codes so the block can rise | Michelle's problem; the official watching the gate panel; blocks sealing over the speaker | Reunion; the treatment room; win over the official with his own file; give the signal | Blocks seal. Too late: Michelle gives the signal herself, and fewer blocks rise |
| 3B Corridors and office | Reach the broadcast controls | Doors slam ahead before they reach them; JANUS waits rather than follows | Physical decoys (relief valves, the radio, the theorist's old login); grab the records from Rebecca's desk; the theorist's goodbye | Relay lights fail. Too late: the relay drops once (owner decision 7 on the cost) |

Turn budget for 2A to 3B today: 41 turns minimum and 69 at handoff (sum of
each scene's `turns`). The redesign removes about 12 reading beats and adds
about 8 action beats: hiding the tech, stalling the sweep, the stair door, the
treatment-wing walk, and the decoys. The proposed starting values hold the
budget flat or lower: 2A 6/7/10, 2B 7/8/13, 2C 7/8/13, 3A 8/9/13 and 3B 9/10/14
(min/nudge/handoff). That is 37 minimum and 63 at handoff. These are targets,
not measurements. Each unit sets its scene's final values after the bench run.

## Engine fit

Almost all of it is content work on proven parts. Three needs are new and are
flagged, with an approximation that needs no engine work. Detail:
[pressure and engine](middle-act-redesign/pressure-and-engine.md).

1. A beat that fires "N turns after fact X." Approximation: use fixed `at_turn`
   beats in the next scene, with a `when:` guard. Real fix: a worldkeeper
   `World` method that returns the turn a fact was set, plus a beat field.
   Untested.
2. A condition on where a body actually lies, not on a fact. Approximation:
   the hiding command earns a fact. Real fix: a worldkeeper place query used in
   `when:`. Untested.
3. Whether a missed-window recovery may commit a cost fact. The loader rules
   seem to allow it, because a cost is not an outcome fact. Verify this in the
   first work unit that uses it.

## Owner decisions

Each lists the most fun option first. My recommendation is marked.

1. **Cut the forged badges and use stolen or talked-in entry?** Recommended:
   yes. It fixes the "one night turned years of documents into badges" line,
   gives 2A a real con, and keeps the three-checks thread. Note: the current
   2A plot says Kristin's Army experience, "not the forged credentials", gets
   them in. On the talk path that stays true. On the badge path it becomes
   "her eye for which truck is a pump tech's, and the theorist's knowledge of the
   readers." That is a plot change, so it is your call. Cost: the 2A rebuild is
   the largest unit.
2. **Allow the knock-out at all?** Recommended: yes, with consequences. The
   theorist is shaken by it, the tech is found, and Rebecca uses it. This is
   the owner's own example. Fallback: distract or trick only, with no violence.
3. **Should the official sit in the treatment wing?** Recommended: yes. One
   destination gives two payoffs and removes the unexplained gate. Fallback:
   keep him in the block and simply remove the gate.
4. **Should a late signal in 3A cost captives?** Recommended: yes. Only the
   ending's wording changes ("Two blocks never opened."). The rescue still
   happens. Fallback: a late signal costs trust, not people.
5. **3B decoys: physical options alongside the console, or the console only?**
   Recommended: physical options, with the console kept as one choice. The
   relief valves tie Kristin's own decoy to the deluge Charles makes real.
6. **Build the two optional engine pieces (timers that count from a player's
   action, and conditions on where a thing lies)?** Recommended: not now. Ship
   the approximations, play it, and then decide.
7. **What does a dawdle in 3B cost when the relay is failing?** Most fun: the
   theorist's confession is cut short. That bites, but it weakens the
   confession that makes the evidence believable in 3C, which is part of the
   protected ending. Recommended: the relay drops once and the theorist is
   hurt re-opening it, so his confession stays whole and his fate stays
   uncertain. That respects the ending.
8. **Should captives lost in 2C (the carts leaving) show in the ending?**
   Recommended: yes, as one line in 3A ("those people were moved out") and one
   line at dawn. Fallback: show it in 3A only.
