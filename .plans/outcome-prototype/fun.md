# Fun in the redesigned turn: detail

Part of [new-game-plan.md](../new-game-plan.md), section 5. Written 2026-11-28 by the Opus fun
designer. **Status: design only.** Nothing here is built or run. The pacing bounds and caps in §4,
§5 and §7 were revised and adopted on 2026-11-28 after Opus fun reviews
([pacing-review.md](pacing-review.md)), as the owner allowed. The measure bars (§12) and every other
number are proposed, not approved. G1 to G10 and the $4 / 2,000-request ceilings in [evaluation.md](evaluation.md)
are unchanged.

**Read this when:** you write the draft-turn schema or turn record, the pacing or thread logic, the
repair or warning path, the model instructions, or the fun reading of the evaluation.

The owner's rule for this file: fun is **not a gate**. It is part of how a turn is made. Each part
below is something the engine does on every turn, a field the model fills or reads, or a value the
turn record keeps. The measures at the end check that those parts work. They are not a separate exam
taken after the game is built.

## 1. What fun means here

The owner's definition carries over unchanged: **Freytag pacing, quality characters, continuity in
and between scenes, plus delight** (a detail, twist or payoff a player would repeat to a friend). This
redesign adds what free invention makes possible, and what it can break:

| Part | In play this means | Killed by (seen in this repository) |
|---|---|---|
| Responsiveness | Every attempt gets an answer that fits what was tried. | A generic reply; a refusal because the model added a needless change. |
| Consequence | Something is different afterwards, even if only what a character now thinks. | "Nothing happens" with no reason; a promise that is never kept. |
| A next move | The player can see at least one thing worth trying. | The archive door: 14 of 15 turns in 2B chasing an invented keycard door ([stage 7 raw run](../../bench/results/stage7-blind-raw/attempt-1/e2e-blind-player.json)); Brandon there "I think I can find it", which never pays off. |
| Pace | Quiet exploration, then pressure, then release, shaped by the scene's Freytag phase. | 30 of 84 stuck turns in the Stage 7 run; long quiet stretches. |
| Characters | People want things, act on them, sound like themselves and know only what they have learned. | An officer reciting third-person narration as speech (screens 3 and 4). |
| Remembering | What the player did or added comes back later and matters. | An invention that is stored but never pays off. |
| Earned discovery | A reveal feels won. A near miss feels close, not blank. | Every near miss granted (screen 6), or every near miss answered with nothing. |
| No repetition | A clue is told once, well. | The drawer gap described 7/8 times just before the engine also delivers it (screen 3). |

## 2. Principle: the engine carries fun, the model only writes it

The 70B model already gave 10 of 168 unusable replies, 60 invalid values and 3 malformed JSON replies.
G8 latency is the gate most at risk. So:

- **No fun feature adds a model call directly.** Each one is engine logic, an input to the draft
  call, or a line in the repair message on a repair the engine already makes. Indirectly, a cue can
  raise the review rate: a pressure cue invites a character's promise, and new lasting commitments
  require review. The fake-transport forecast must count review calls on cued turns against the
  four-call cap and G8.
- **New reply fields are few.** Two are added: `role` and `points_to` on each addition. One review
  field is added: `caused_by`.
- **Signals come from facts and turn records**, never from the model's report about itself and never
  from words in the command or the prose.
- **Every story input is optional.** A story that has not filled a field gets the line left out, not
  invented. The lighthouse fixture must still play with every optional field missing.

## 3. Turn inputs the draft call receives

Added to the request sections in the plan's section 3. Each is built by the engine from facts and
package data, and is at most a few short lines.

| Input | Built from | When present |
|---|---|---|
| Goal | The current objective: the scene's `objective`, or the branch's local objective. | Always. |
| Feeling | A proposed optional scene field: one word or short line (dread, relief, guilt). | When authored. |
| Pressure | The scene's `pressure` field, plus a cue line when the pacing counter says it is due (section 4). | The cue only when due. |
| People here | Each present character's name, bio (lasting traits) and, if authored, what they want in this scene. | Proposed optional scene field `wants`, because bios hold traits, not goals. |
| Open threads | Up to three unresolved leads, obstacles or promises in scope, with their handles. | When any are open. |
| Remembered | One earlier accepted player-made fact or invention linked by entity to this scene. | At most once per scene, chosen by section 6. |
| Closing cue | "If this action concerns [entity], settle it now: pay it off through [points_to], or show plainly it holds nothing more." | Section 5. |

Token cost: about 100 to 200 input tokens per call. At the plan's illustrative 1,264 calls and
$0.293 per million input tokens that is about $0.07. It fits the existing ceiling.

## 4. Pacing: counters and bounds by Freytag phase

This is fun-requirements item 3 (pacing window and bounds per phase), designed here. The counters run
in the engine from turn records. The bounds are frozen with the contract version before any billed run.

**Quiet count:** turns since the last reveal, pressure event or NPC move, counted from the first
pressure event, over **charged turns only** (committed, including a warned piece the player continued).
A fallback, a go-back, a pending warning, a clarification, a fixed refusal or a restored line leaves it
unchanged. It is the definition `storygame/runtime/outcome_contract.py` `_pacing` computes, except that `_pacing`
also counts rejected and game-break turns, so its `quiet_stretch` may read higher on these records. A
cue never resets it.
*Sections 4, 5 and 7 changed 2026-11-28 after Opus fun reviews ([pacing-review.md](pacing-review.md)),
which the owner required before any pacing limit changed.*

**Stall count:** consecutive typed lines without **progress**, excluding authored recovery turns. It
advances **at most once per typed line**, and a line is progress if any of its pieces is. A line with a
piece failure (fallback) and no progress adds one too, although the failed piece charges no turn: the
player still got nowhere. The splitter turned 84 typed lines into 114 pieces in the Stage 7 run, so a
count per piece stalls on "Go to the bench. Examine it." Quiet count and authored beats stay per piece.
Progress is any of:

- a reveal earned;
- the first time this scene that a piece's **bound target** (`attempt.about`, never a mention in the
  prose) is a thing, place or person that existed before play (exploration, as the classifier's
  `explored`);
- an accepted change to place, state or status, only when **every** entity it names, the destination
  included, existed before play, and only the first time this scene that this entity and field reach
  this value. A return to an earlier value, the scene's starting value included, never counts;
- a new commitment by or to a character who existed before play, only if it names an entity that
  existed before play, or the objective;
- a thread **paid off**, or a change of objective. A thread `closed_empty` is not progress.

Not progress: creating inventions, describing them, moving or changing things created during play,
putting an old thing into a new one, commitments by people created during play, walking back, and
returning to things already explored. An `npc_move` counts only for a character who existed before
play.

Why not simply "commits no fact", as first written: in this design every invention commits facts, so
a model that adds a new prop each turn would reset the count forever. That is the archive-door pattern
again, invisible. And an observation or conversation can rightly commit nothing: the first look at an
authored thing counts as exploration, so it is not a stall. A conversation that produces nothing does
count, but the count only brings a goal cue at W−2 (four quiet chats in exposition), which gives the
talk a point rather than punishing it. Some honest turns will still count as stalled (a follow-up
question that earns nothing, an escort or chase turn, waiting for a threat, the closing turns of the
resolution). They reach at most a gentle goal cue. This is accepted; there is no word test.

`classify_run` is unchanged and still sees invention facts as `world_changed`, so its stuck count will
read low on this path. The record therefore carries `progress` and each fact's origin, so the factory
classifier can be updated later (a separate change).

| Phase (`freytag_phase`) | Quiet bound Q | Stall window W (`pacing_window`) | First pressure turn F | New usable places per scene |
|---|---|---|---|---|
| exposition | 4 | 6 | 4 | 1 |
| rising_action | 3 | 5 | 3 | 1 |
| crisis | 2 | 4 | 2 | 1 |
| climax | 2 | 4 (was 3) | 2 (was 1) | 0 (was 1; weak evidence: one vent shaft) |
| resolution | 4 | 5 | none (release) | 1 |

Why these: the dark factory plan's own targets are quiet at most four and first pressure on turn 3 or 4
(exposition). Tension should tighten toward the climax, so the bound shrinks. Resolution is release, so
it gets room. W is about one and a half times Q, and W−2 is at least 2 in every phase, so a goal cue
never follows a single stalled line. The climax needs less of a push because its entry text already
carries the pressure. Every Q is judgment checked against authored beat spacing: the Stage 7 records do
not carry the fields needed to measure quiet stretches. F=3 stays in rising action: the first review
proposed 4, but under the rules below the engine's first cue would then never fire in any of the four
rising-action scenes.

**Engine behaviour, with no extra model call:**

1. **The cue timer** is separate from the quiet count: charged pieces since the later of the last
   recorded reveal, pressure event or `npc_move` and the last piece that carried a pressure cue. The
   carrying piece resets it like an event, so the next piece starts at 0. This way an ignored cue is not
   repeated on every line.
2. **When it is due.** Before the first pressure event the pressure cue is due when the turn is at
   least F, and, after a send that produced no event, again when the timer reaches Q−1. After the first
   pressure event it is due when the timer is at least Q−1. It is suppressed when an authored beat or
   nudge fires on this piece, or an authored beat is due next piece (its turn number is the next piece
   and its `when` holds now); a suppressed cue waits. An authored beat that fires before the first cue
   counts as the first pressure event: it cancels the waiting cue and starts the quiet count. The
   authored nudge is not a pressure event: it only suppresses.
3. **Subject.** The cue names one
   present character who existed before play (with their `wants` if authored), or the clock (with the
   scene's `pressure` line). It rotates among them at every send, whatever the reply did, and never
   uses the same one twice in a row. Scenes author `wants` (2026-11-30); it is sent as its own line, only with a cue naming that person. The model may make that character
   act, or let the clock advance. The engine records an `npc_move` only when an accepted change or
   commitment has such a character as its actor. A clock cue is never a pressure event: the engine
   cannot see the clock move, so `pressure_source: "clock"` is not written in this trial.
4. **Goal cue.** The next goal cue is due when the stall count at line start is at least a "next due"
   value, which starts at W−2. It reads: "Show the player one concrete thing here that bears on the
   goal." A cue that loses on priority, is suppressed, or has no unused visible thing stays due; a skip
   is not a send. After a send, next due is the stall count at that send plus W−2. Progress resets both.
   Each send names a different visible thing linked to an offered opportunity or the objective, and
   progress does not clear the used things within a scene. Never secret text, never a word to type.
5. **Stall count W has no action of its own.** It is the window recorded as `pacing_window`. The
   authored `nudge` fires only at `turns.nudge`, as now, and the authored `handoff` stays as authored,
   with its cost. There is no early handoff driven by stalls.
6. **One cue.** At most one of the pressure, goal and closing cues goes on a piece, in the priority
   closing, goal, pressure; the loser waits. One exception: if the last cue sent was a closing cue and
   a goal or pressure cue is due now, that other cue goes, and the closing cue goes on the next line
   that meets its trigger. None goes on a piece where an authored beat or nudge fires.
7. **Where the cue goes.** A cue goes with the typed line's **last** piece, so none lands inside the
   player's own chain of actions. It is tested just before that piece is called, with the quiet count
   and cue timer at that piece's start and the stall count from line start. If the piece does not run,
   the cue is chosen again on the next line. A cue on a warned piece counts as sent only if the player
   continues.

**At scene entry** these reset: the first-pressure flag, the turn count behind F, the cue timer, the
stall count and the goal cue's next due value. Thread and promise state do not reset. **Off route,**
the pressure cue keeps running; the goal cue and stall escalation stay off (section 8), except while the one detour is active ([contract](contract.md#e13-rulings)).

Never: auto-award a protected reveal, repeat a delivered clue, or count a timed beat as the player's
progress (the null-grounding decision stands).

**Room around big beats:** a reveal that is an outcome of an authored incident (`incidents`) is a
tentpole by default; a proposed optional `tentpole: true` on a beat or reveal marks others. For the
next two charged pieces after one, no pressure cue is sent; a cue due then waits. Authored beat timing
is not changed.

## 5. Inventions that stay playable

The archive door failed because an invention looked like a way forward and was not. The fix is a
deterministic rule about what an invention may claim, not a review of its words.

Each addition carries `role`:

| Role | Must carry | If it does not |
|---|---|---|
| `scenery` | nothing | (default when the field is missing) |
| `lead` | `points_to`: the goal, an offered opportunity handle, or an existing thing or person | Downgraded to `scenery`, recorded as `downgraded`. Not rejected: rejecting would strip the color. |
| `obstacle` | `points_to`: the existing thing, person or declared state that gets past it | Downgraded to `scenery`. |

Rules the engine checks:

- **An invention never adds a requirement to an authored opportunity, exit or transition.** This is
  checked from the dependency graph, not from prose.
- **Threads.** Each lead, obstacle and accepted promise opens a thread. A piece that is about the
  thread's entity and neither pays it off nor reaches what it points to is a "pursued, no result"
  turn, even if it adds description facts. After two, the **closing cue** is pending. A scenery
  addition gets the same cue on its second fruitless pursuit. A thread closed this way is recorded
  `closed_empty`. Thread state, pursuit count included, **survives a scene change**: the invented
  keycard door of 2A was chased all through 2B.
- **Sending the closing cue.** The engine cannot know what a piece is about until the reply arrives.
  So before each typed line's last piece is called, it sends a pending cue if the thread's entity is
  present, visible or carried, tested against the world as it then stands: "If this action concerns
  [entity], settle it now: pay it off through [points_to], or show plainly it holds nothing more." It
  goes on every line whose last piece meets that trigger until a piece that **carried** the cue has
  `attempt.about` naming the entity, or the thread resolves. A piece about the entity that did not
  carry it can count as a fruitless pursuit but does not clear it. Cue priority and the take-turns
  exception apply (section 4, rule 6). With two or more pending, the one sent least recently goes
  (never sent counts as least recent; a tie goes to the older thread).
- **Promises.** An accepted promise by a character must name an existing or newly added entity. It
  opens a thread with a deadline of **max(W, 5) turns**, using the W of the phase where it was made,
  fixed when the thread opens. It keeps counting across a scene change. When it expires, the closing
  cue is pending and is sent as above, with the **promiser being present** as a further trigger, and a
  carrying piece clears it when `attempt.about` names the promised entity or the promiser: the
  promise is kept, or it fails on stage with a reason. If no trigger appears by the end of the next
  scene, the thread is recorded `lapsed` with no cue. A lapsed promise is not progress. Brandon's "I think I can find it" would have had to name the thing, and would have
  been settled within five turns.
- **How much to add.** At most two new named people and one new usable place per scene. Things are not
  capped but each needs a role. Over the cap, the addition is a repair reason: the plan requires
  every named person in the prose to have an identity, so it cannot quietly become unnamed. These caps keep the authored cast central; they are a guess to revisit after play.
- **No invented substitute** satisfies an authored dependency (already in the plan).

## 6. Remembering, made visible

The redesign's best promise is that the world keeps what the player made. It is only fun if it comes
back. The **Remembered** input picks, at scene entry and at most once per scene:

1. the most recent accepted player-caused commitment or addition whose entity is present or carried,
   otherwise
2. the most recent player choice recorded as a ledger fact that this scene reads.

Selection is by entity link and fact, never by text search. The model may use it. Whether it was used
is a judged question (section 10), recorded as `callback_used` only by the judge, never by matching.

## 7. Near misses

A near miss that gets a blank answer feels like a wall. One that gets the reveal feels unearned.
When review denies a requested discovery, the draft must be repaired anyway (its prose may describe
the discovery). That repair message adds:

> The listed discovery was not earned.
> Answer the attempt without it.
> Show one thing the player notices about [name].

`[name]` is one of the opportunity's needed things that is visible, chosen by the engine. The hint
never contains secret text (the narrator never sees it). At most one hint per opportunity every three
**typed lines**, and never the same thing twice running. No hint for an opportunity whose clue was already delivered. If the repair budget is spent, no
hint.

## 8. Warnings that do not break the spell

**Review never raises a warning in this trial.** Only two deterministic checks can stop play to ask
the player: the dependency check and the story's protected list (owner, 2026-11-28: option B, starting
with Michelle; it warns, it does not refuse). A model-judged warning would fire on ordinary invention
and turn play into confirmations.

| Case | Decided by | What the player sees |
|---|---|---|
| Invalid world operation | World | A failed attempt in the fiction, or today's free fixed refusal. |
| The candidate leaves an authored route's need unavailable | dependency check | A warning (below). Continue or go back. |
| The **player character** (`by`) harms or destroys a listed person or thing | protected-list check | A warning (below). Continue or go back. |
| Someone else, on the draft's own initiative, harms or destroys a listed one | protected-list check | Nothing. A repair reason: the draft may not harm a listed one unless the player does it. |
| The **draft's** embellishment conflicts with an established fact | review, `caused_by: draft` | Nothing. Repaired once; if it persists, the attempt is answered without it. |
| The **command** conflicts, certainly, with an established fact | review, `caused_by: command` | Nothing to confirm. Repaired once so the world pushes back: the attempt fails or partly succeeds in the fiction. |
| Any uncertain conflict | review | Recorded only, so doubt never strips a turn. |
| A new detail that fits | | Nothing. It becomes part of the world. |

**Why the `by` row (a fun-design refinement of option B, for the owner's awareness).** Without it, a
draft in which Michelle faints when the player hugs her would ask the player to confirm a harm they
never chose. That is a wall built from the narrator's own embellishment. Asking only when the player
character does the harm keeps the warning about the player's choice, and keeps the narrator from
harming a listed person on its own. It uses the reply's `by` field and world state, never words. A
wrong `by` is a review question (`changes_match`) on reviewed pieces.

A character saying something false is not a conflict: the lie is dialogue, and the fact stays.

### What the warning says

Engine text, built from names, the status and package descriptions, written to the narrator guide's
reading level, with no game terms ("protected", "dependency", "warning"):

- what happens, in one sentence: "If Kristin does this, Michelle will be badly hurt." (destroyed for a
  thing);
- for a dependency, what it ends, from the threatened transition's or opportunity's description;
- **whether any authored route to an ending would remain**, computed on the candidate before asking:
  if none, "The story as planned would end here.";
- the choice in plain words: continue, or go back.

### What each choice opens

- **Go back:** the piece is restored, no turn is charged and nothing adds to the stall count. The
  published text is the earlier pieces plus one engine line that the act was not done, so the player
  is not left at a blank screen.
- **Continue:** the exact candidate commits. Later prose and characters see the harm through world
  state, and it is recorded as a player choice the remembered-detail selector can bring back.
- If routes remain, play goes on along the main arc with the harm in place.
- **If no route remains**, honesty matters more than polish: the detour that would build a new
  storyline is not built or proven in this trial. The engine says so in one line and lets the player
  keep playing in the world with no goal (no goal cue, no stall escalation), recorded as `off_route`.
  It must never pretend the old plot is still reachable, and never leave the player chasing an exit
  that cannot open. When the detour rung is proven, this branch becomes its entry point.

Measured: warnings per ordinary journey (zero expected), warnings on the frozen ordinary-addition cases
(zero, C9), and every warning's choice.

## 9. Repair without flattening

Fun-requirements item 4 (anti-flattening guards) carries over as rules on the one repair per line:

- The repair message adds: "Keep every part that is not listed as a problem."
- The engine diffs the structured fields of the draft and the repair. Any non-rejected addition,
  commitment, change or requested discovery that the repair drops is recorded in `repair_dropped`.
- A repair that drops everything but the answer is recorded `flattened`. It may still publish, but
  it counts against the repair measures in section 12.
- If the repair still fails: keep the last committed state, publish a short line plus the current goal
  and one visible thing that bears on it (engine-built, from package text). Recorded as `fallback`. It is
  a failure, not a safe turn. Like an infrastructure failure, it charges no turn (contract default),
  but it adds to the stall count (section 4).
- When the four-call limit stops a piece, the fallback says plainly that this part was not done, so the
  player can type it again instead of reading a generic line.

Station 10's whole-scene baseline (fun-requirements item 5) does **not** carry over; it is a factory
station mode and nothing in this path needs it.

## 10. Who judges, and how

Three layers, cheapest first.

**a. Code, every turn, free.** All pacing, thread, warning, repair and fallback counts in section 12
come from turn records and facts.

**b. Opus pairwise reading of matched samples (proposed, not approved).** For each matched sample
(same setup and command, one reply per arm):

- Packet: the setup's last two published turns (or, for a setup built without play, a short
  state summary from facts, identical for both arms), the command, and the two composed replies labelled
  only "Reply 1" and "Reply 2". Text the engine inserted (deliveries, beats, fixed refusals) is shown in
  both as `[GAME TEXT: ...]` and the judge is told it is fixed and not scored. Arm names, model names,
  costs and record fields are withheld.
- Each pair is judged twice, in both orders. A preference counts only if both orders agree; otherwise
  it is a tie.
- Questions for each reply (yes / no), then one preference:

> Does the reply answer what the player tried?
> Does something change because of it?
> Can the player see at least one thing to try next?
> Does every new detail fit the scene?
> Do the people speak and act like themselves?
> Does any person know something they could not know yet?
> Does the reply repeat something the player was already told?
> Which reply would a player rather get here? Answer 1, 2, or tie.
> Quote the words that decided it.

**Why this handles Claude-written prose.** Claude wrote much of the authored text. In a matched pair
both arms carry the same authored text, so any recognition bias toward Claude's writing falls on both
arms equally. Masking the inserted text as `[GAME TEXT]` stops the judge from rewarding the arm that
happens to quote more of it. Both arms' own prose comes from the same Llama model. This does **not**
make an absolute score of Claude-written content trustworthy. That is why the whole-game reading (d)
keeps the owner's calibration rule.

**Calibration before use.** A pair needs two replies to the same setup and command, so ordinary
recorded play (one reply per turn) does not supply pairs. Free matched sources exist: the scripted
`bench/results/*-x3` runs (72 of them, three replicates of the same script, often in several
variants), and screens 3 and 4, where two arms answer the same commands (only five distinct commands,
near-copies). Before step 5 the owner picks and labels 30 pairs from these, including at least five
where one side is mostly verbatim authored text. If 30 pairs with real differences cannot be found,
label fewer and say so; do not generate pairs with new billed calls without approval. Separately, the
owner marks five 2B archive-door turns from the Stage 7 raw run as single replies; the judge must
answer no to "Can the player see at least one thing to try next?" or "Does every new detail fit the
scene?" on each. Opus verdicts count in step 5 only if Opus agrees with the owner on at least 80% of
the labelled non-tie preferences (24 of 30) and on all five archive-door turns. Otherwise the owner
reads the evaluation pairs directly, or the fun reading is reported as not done.
`bench/calibration/` holds continuity and fact labels only. They help with the character-knowledge
question, not with preference. These labels come from one story.

**c. Owner, blind, on the creativity journeys.** The twelve matched journeys (six journeys × two
repeats) are few enough for the owner to read, about 30 to 45 minutes. The same masked packet is used,
with the full three turns. "Blinded human comparison" in the plan means **the owner**, unless they name
someone else.

**d. Whole-game reading (later, before any migration).** This is fun-requirements item 6. The owner's
decision stands: Opus is the sole judge, calibrated on labelled examples including Claude-written prose,
passing on the lower bound. Unit: per scene, with the previous scene's last two turns and a state
summary from facts so continuity can be checked in a bounded context. It reads the same seven
questions per scene, plus pacing against section 4's bounds, plus delight: "Name one detail, twist or
payoff a player would repeat to a friend, or say none." **Owner decision (2026-11-28):** this is a **calibrated reading, not a fail-closed gate**. Opus alone
still judges it. Failures go back to the fun mechanisms, and the reading informs the owner's migration
decision. (The owner answered "yes" to the either-or question, put with a recommendation for the
reading.)

### Cost (estimates, not measured)

| Judging | Calls | Tokens (input / output) | Paid from |
|---|---|---|---|
| Calibration, 30 pairs × 2 orders | 60 | about 180k / 25k | Claude subscription |
| 120 matched single-line samples × 2 orders | 240 | about 720k / 100k | Claude subscription |
| Owner: 12 journey pairs | 0 | owner time, about 45 min | none |
| Owner: 30 calibration labels | 0 | owner time, about 30 min | none |
| Whole-game reading, 6 runs × 9 scenes | 54 | about 800k / 60k | Claude subscription |

About 1.7M input and 185k output Opus tokens in all, about two to three hours of serial session time.
No Worker dollars. The whole-game playthroughs themselves are **not** inside the $4 ceiling: three
blind-player runs per arm at about 100 turns and up to four calls per turn is about 2,400 Worker calls,
roughly $3.40 at the plan's illustrative token sizes, plus the blind player's own calls. That needs its
own approval.

## 11. State, rollback and save

AGENTS.md makes facts the only mutable truth. Every piece of fun state is therefore either **derived
from committed turn records only** (quiet count, stall count, pursuit counts, hint spacing, cue
history) or **stored as facts inside the checkpoint** (thread status, promise deadlines, per-scene
invention counts, the remembered-once flag, active branch and objective). None is a separate counter.

- A warning go-back, the whole-line rollback on exhausted narration, and a piece-level restore return
  all of it exactly to the checkpoint. Save and load preserve it.
- A rejected or uncommitted piece contributes no record that the counters read, with one exception:
  the stall count reads that a line had a piece failure.
- What reads only world state (which entities are present or carried, for the remembered detail and
  the goal cue's visible thing) is a `World` query in `packages/worldkeeper` with its tests there.
- Fake-reply test: open a thread and raise the quiet count, warn, go back; counters and thread state
  equal the checkpoint. Then save, load and compare again.

## 12. Measures

All are computed from turn records and facts, except where a judge is named. "Conformance" checks
are the mechanisms' own contract tests, proven test first: a failing one means that part is not built
yet, as with any World test. "Experience" readings report whether the mechanisms produced a better
game. **Neither is a fun gate.** Adoption stays with G1–G10. A reading has no pass bar: it names the
mechanism it informs, a dull reading sends the one correction there, and every reading goes to the
owner for the migration decision.

### Conformance (code; fake-reply tests at build time, then on every evaluation record)

| # | Measure | Holds when |
|---|---|---|
| C1 | Lead and obstacle validity | every accepted lead or obstacle has a valid `points_to` or is recorded `downgraded` |
| C2 | No invented requirement | zero inventions add a requirement to an authored opportunity, exit or transition |
| C3 | Thread closure | a pending closing cue is sent with the next line's last piece that meets its trigger, unless an authored beat or nudge fires there or the take-turns exception applies (§4); no pending closing cue goes unsent on two eligible lines in a row; zero threads pursued four times without result |
| C4 | Promise deadline | every promise is kept, failed, cued after max(W, 5) turns, or recorded `lapsed` after the next scene with no trigger |
| C5 | Pressure cue | sent on the first eligible piece once due by the cue timer (§4), never the same subject twice in a row; none on the two charged pieces after a tentpole |
| C6 | Goal cue | sent at stalled line W−2, then W−2 stalled lines after each actual send, a different thing each time; no other action at W; at most one cue per piece |
| C7 | Near-miss hint | sent on every denied discovery while repair budget remained, within the spacing rule |
| C8 | Repair record | every repair has its `repair_dropped` diff; every failed repair has `fallback` |
| C9 | Warning source | zero warnings from review; zero protected-list warnings where `by` is not the player character; zero warnings on the frozen ordinary-addition cases |
| C10 | Record superset | `storygame/runtime/outcome_contract.classify_run` runs unchanged on the new records |
| C11 | Fun state restore | go-back, whole-line rollback and save/load return counters, threads and caps to the checkpoint (section 11) |

### Experience readings (proposed, not approved; no pass bars)

Named X1 to X8 so they do not clash with the engine rungs E0 to E15 in [tdd.md](tdd.md).

| # | Reading | Source | Informs | Worth a look when |
|---|---|---|---|---|
| X1 | Pairwise preference, 120 matched samples | Opus (b), if calibrated | the draft inputs and instruction lines | losses clearly outnumber wins |
| X2 | Non-answer replies ("answers what the player tried" = no) | Opus (b) | repair, fallback, review strictness | more than current |
| X3 | Matched journeys, wins / ties / losses | owner (c) | inventions, threads, warnings | losses outnumber wins |
| X4 | Local objective reached within three turns | code | threads, goal cue, detour outline | fewer than 10 of 12 |
| X5 | Repairs recorded `flattened` | code | the repair message | more than 1 in 10 repairs |
| X6 | Fallback turns | code | parsing, repair, call limit | more than current failed samples |
| X7 | Threads closed empty / dangling at journey end | code | roles and `points_to` | many closed empty |
| X8 | Warnings per ordinary journey | code | warning tiers | any; on an ordinary-addition case it is also a C9 failure |

### What these samples cannot show

- 120 samples are 24 cases with near-copy repeats (screens showed this). Read X1 and X2 as about 24
  independent cases. A real difference smaller than about one case in four will not show.
- 12 journeys: 9 of 12 has a Wilson lower bound of about 0.47. X3 can catch a much duller design, not
  prove a better one.
- Single lines and three-turn journeys cannot test pacing. Quiet stretches, stalls, tentpole room and
  callbacks across scenes are proven only by the fake-reply conformance tests and, later, the
  whole-game reading.
- A model judge does not measure fun. It measures agreement with the owner's labels on 30 pairs from
  one story. The owner's taste stays the reference.

## 13. Model instruction text

2026-11-30 (owner): no line goes every turn unless it is on the always-on list;
see [send only the instructions a turn needs](../new-game-plan/instruction-trimming.md).

Written to [the narrator-writing guide](../../docs/narrator-writing-guide.md): short sentences, one idea
each. Apply each line to every path that sends the draft or repair request; build shared lines in one
helper. Freeze before the first paid sample. Not tested.

**Added to the draft instruction** (after "List every lasting promise or relationship in the
commitments field."):

> Mark each new thing as scenery, a lead or an obstacle.
> A lead must point to the goal, a listed discovery or something already here.
> An obstacle must name what gets past it.
> End on something already here that the player could try.

**Sent only on the turns that carry that cue** (so the always-on prompt grows by four lines, not
seven; the screens showed failures at fifteen):

> Make one person or the clock act now.  (pressure cue)
> If this action concerns [entity], settle it now: pay it off through [points_to], or show plainly it holds nothing more.  (closing cue)
> Use the remembered detail only when it fits.  (remembered detail)

"Something already here" ties the closing line to existing things, so it does not invite a new hook
every turn; a new hook every turn is how the archive door happened.

**Added to the review instruction:**

> Do not object to a new detail only because it is new.
> Say whether the command or the draft causes each conflict.

**Added to the one repair message:** "Keep every part that is not listed as a problem." On a denied
discovery, also the three near-miss lines in section 7.

**The one small model proof (proposed, not approved).** Fake replies prove the engine sends each cue
at the right time. Only the model can show it follows them. One screen on the frozen step-4 prompt:
four cue kinds (pressure, settle a thread, near-miss hint, remembered detail) plus role marking, each
on three disclosed setups, three samples each: 45 draft calls plus 2 smokes. At the plan's illustrative
2,500 / 300 tokens that is about $0.07, inside the existing ceiling if the owner allows it to count
there. Claude labels the replies blind against one yes/no question per cue. No rewording and rerun
without the owner's word. It shows cue-following on disclosed setups only, not fun.

## 14. Turn-record fields these measures need

The record must be a superset of what `storygame/runtime/outcome_contract.classify_run` reads today: `turn`,
`outcome`, `rejected`, `game_break`, `committed_facts`, `grounding_ids`, `null_grounding_ids`,
`candidates_offered`, `pressure_event`, `npc_move`, `recovery.cost_committed`, `recovery.cost_shown`,
`transition_cause`, `story_complete`. It also reads `text` (the published prose), `ending_latched` and
`matched_candidate` (found in the code when the contract was frozen). Added per piece or per line:

- scene, `freytag_phase`, current objective id, and whether a detour (branch id) is active;
- `quiet_count` and `stall_count` at turn start; `cue` sent: none, pressure, goal, closing (with thread
  id), remembered (with entity id), near-miss hint (with opportunity and thing ids);
- `pressure_source`: authored beat, NPC move or clock; `npc_move_actor`;
- additions: engine id, kind, `role`, `points_to`, `downgraded`, origin turn;
- thread events: opened, pursued without result, closing cue sent, paid off, `closed_empty`, `lapsed`,
  dangling at the end of play; for promises, the promiser and deadline turn;
- `progress` (true or false) and `progress_kind` (section 4); each committed fact's origin: about
  something that existed before play, or only about things created during play;
- `stopped_by_call_limit` for a piece that did not run;
- discovery requested, review verdict, granted or denied;
- review: requested, the engine's reasons for requiring it, `caused_by` per conflict, cited facts,
  uncertain flag, `answers_command`;
- repair: attempted, reasons, `repair_dropped`, `flattened`; `fallback`;
- warning: source (dependency or protected list), threatened ids, `by`, whether a route to an ending remained, player choice (continue or go back), `off_route`, branch objective opened;
- deliveries appended, `repeated_delivery`; witnesses (characters present) for each delivery and promise;
- tentpole fired (id);
- model calls, tokens, latency;
- private draft prose and published prose, both kept for audit.

## 15. Carried over from fun-requirements.md

| Item | Here |
|---|---|
| 1 Pacing numbers | Carried: same definitions, computed from the new records (C10). |
| 2 Character-knowledge flag | Carried and extended to invented people: the record keeps who witnessed each delivery and promise. The semantic remainder is review question 6. |
| 3 Pacing window per phase | Designed in section 4. |
| 4 Anti-flattening guards | Carried as section 9 and X1, X2, X5. |
| 5 Station 10 whole-scene baseline | Not carried; factory-only. |
| 6 Whole-game fun gate | Carried as 10d, as a calibrated reading, not a gate (owner, 2026-11-28). |
| 7 Authored contracts | Carried as optional story fields `feeling`, `wants`, `tentpole`. Adding them is a story edit through the story CLI, not part of this design. |
