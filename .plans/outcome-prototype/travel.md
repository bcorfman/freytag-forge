# Travel in the draft turn

Part of [new-game-plan.md](../new-game-plan.md). Written 2026-11-29 by the Opus fun designer, read-only
research plus offline probes (no model, no network). **Status: design only, proposed, not approved.**
Companions: [contract.md](contract.md), [fun.md](fun.md), [tdd.md](tdd.md).

## Summary for the owner

- **The game already feels open, but not because of its routes.** The story declares only two routes,
  both in 1A (house to outside and back). Every recorded blind-player run predates the route code.
  Since then, 14 of 1,284 recorded turns used a route, all of them a scripted "Go outside."
  Everything else was told by the narrator and recorded by the capture step. That step moves Kristin
  to any place it can name, and it makes new places, with no route check at all.
- **The smooth scene changes come from authored text, not from routes.** When a scene's goal is met,
  the game adds the bridge paragraph (the trip, told briefly) and the next scene's opening. Then it
  quietly puts everyone where the new scene needs them. There is no heading and no "Scene 1B".
- **So the plan's travel rule as written would make the game more room-like.** It said travel goes
  only along declared routes, using today's route code. That code also leaves Brandon behind (checked).
- **My design keeps both qualities.** Walking up to something in the same place is not a move at all,
  which covers most recorded "go to" commands. Kristin can go freely anywhere inside the scene's own
  ground, through any open declared route, and into places the narrator invents (one per scene, as
  fun.md already says). Companions and carried things go with her. The scene change stays as it is.
- **What changes for the player:** trying to go to a later scene's place early ("Drive to the park" in
  1A; five tries at "Detention Level 3" in 2C) gets an answer in the story, not a jump ahead. The
  narrator shows why Kristin cannot get there yet. Then it shows one thing here that bears on getting
  there. Today the narrator takes her there anyway, and the bridge then drives her to the park a
  second time.
- **Cost:** four small test-first steps, guessed at 290k to 550k Codex tokens. These steps have usually
  run over, so plan for up to twice that. This probably does not fit in the 1.109 million left
  alongside the rest of step 2. Three questions for you are at the end.

## 1. Evidence

### Verified in code, data or recorded runs

| Finding | How checked |
|---|---|
| The story declares **2 connections**, both in 1A, with no access fact and no consequences: house to outside, outside to house. There are 8 transitions, one per scene change | loaded the package offline |
| The route path needs a command whose **first word** is one of ten verbs (`go`, `walk`, `head`…), naming one route's destination or via, and **no other entity**. "Go to my truck outside and get my laptop" names the truck, so it falls through to the model | `traversal.match_traversal_command` |
| All five blind-player runs (379 turns) ran on commits from **before** the route code (`50e7ca80`, 2026-10-24). Their zero route turns therefore say nothing about routes. In those runs, every move was told by the narrator | `identity.json` SHAs checked against git |
| In the turn-record files modified after 2026-10-24: **14 of 1,284 turns used a route**, all a scripted "Go outside." No free play is recorded after that date. Limits: these are file dates (bench results are not in git), and hosted play does not appear here | analysis script over `bench/results/**/turn-records.json` |
| **The narrated path moves people with no route check.** The capture prompt says "When Kristin goes to a new place, add Kristin to item_facts…". `_apply_move` then calls `World.move` on whatever place name resolves, and `create_new_place` makes a new area under Kristin's current one | `item_facts.py` lines 263–266, 1327–1380, 1801–1840 |
| **Scene changes relocate everyone with `World.place`**: Kristin to the scene's place, then each placed person, group and thing. Companions are cleared and set again from the scene's list | `world_model.apply_scene_placements` |
| Composition at a scene change: draft prose, then any verbatim complication, then the bridge text, then the entry text, with no engine heading. The draft path already reuses this through `_complete_accepted_turn` | `engine.py` 418–523, 1412–1461 |
| `World.place` **does not** carry companions; `World.move` and authored `on_assert` moves **do**, but only those alongside. `follow_connection` uses `place`, so from 1C on it would leave Brandon behind | offline probe: 2A, Kristin to the corridors |
| A companion follows Kristin **into the truck's only seat**. Moving the truck to the park succeeds in `World` and carries both | offline probe: 1A, Walt made a companion |
| The draft path refuses a character's move to another area as `travel_not_built`. It refuses a group's move, or the truck's, as `out_of_reach` or `name_not_available` instead | offline probe through `apply_changes` |
| **The binder cannot name sub-areas of the current area** (2C: "maintenance network" is `name_not_available`), but it can name areas above it (2A: "Regional facility") | `draft_names.known_ids` probe |
| `resolve_traversal` answers `already_there` for kitchen to house, because the house contains the kitchen | code reading |
| 1B's storm drain, the exit on its earned scene-change turn, is a fixed `opening` that cannot be entered: `World.move` of Kristin into it is refused | offline probe |
| Scenes 3B and 3C place Kristin **outside** the scene's own place (3B: security corridors, scene place broadcast relay; 3C: broadcast chamber, scene place the surface). 2A places things in Brandon's hideout and the corridors. 3A and 3B place things on the surface | package placements |

### What the records show about how travel feels

From the inputs, by a wording heuristic of mine (80 of 379 blind inputs start like movement; this is
not a count of committed place changes):

- **Approaching something in the same place** is the biggest group: "go to the truck", "go to the
  bench and examine it", "Go to the logistics computer". No place change is needed for any of them.
- **Forward travel** toward a later scene's place is next: 1A "Drive to the park…", 2A "Enter the
  detention and processing areas", 2C "Go to Detention Level 3, Block C" five times with no progress,
  and 3A "…to the command and broadcast levels".
- **Real moves inside a scene** are the fewest: 1C down to the processing line, 2C into the
  maintenance network, 3A to the medical level, 3C through the maintenance tunnel.

Seams seen at the joins:

- **1A, early arrival.** The draft walked Kristin through the park to the bench. The bridge then said
  "Kristin starts the truck and heads for the park". The narrator had told a later scene's place
  before the scene changed.
- **Tense changes at every bridge.** The draft is in the present tense, the bridge in the past ("The
  park pursuit was behind them."), the entry in the present again. It reads like a time skip. You have
  said you like the flow, so I record this and do not propose a change.
- **The route path plus a complication.** "Kristin steps outside. Her truck is parked at the curb. The
  front door opens. An officer walks in and heads straight for Michelle's workstation." The beat was
  written for a Kristin who is still inside (`richer-1a-probe`, baseline).

### What produces the two qualities (my judgment, from the above)

1. **Not room-based:** coarse areas with wide aliases ("outside the house" also answers to yard,
   driveway, street and curb). Moving within an area is just prose. No list of exits is ever shown.
   The narrator, not a verb list, interprets "go". The route path adds nothing to this, and its verb
   list is the most room-like part of the game.
2. **Flow without stages:** fact-triggered scene changes told by authored bridge and entry text with
   no announcement. Silent placement does the rest. Routes play no part.

The cost of today's openness is drift. The narrator can take Kristin to a later scene's place early.
Nothing stops a narrated walk past a guarded checkpoint, because the plot is gated by facts, not
geography.

## 2. Design

### 2.1 Principles

- Geography protects **the fiction**. Facts protect **the plot**. A move can never earn a scene change;
  transitions still fire only from facts.
- **Walking to something in the same place is not a move.** Reach (W3) already lets Kristin act on
  anything in her area. A `move` change of a character is needed only when they change area.
- The player never sees an exits list. The draft call does: a short **PLACES** section.
- **The bridge owns the trip between scenes.** The draft owns moves inside the scene.

### 2.2 Where a character can go: ground, open ways, invented places

**Ground** (storygame, from package data): the **root** is the smallest area that contains both the
scene's `location_id` and the area where the scene places the player character. The ground is that
root and every area below it, plus areas created during play whose parent is in the ground.

| Scene | Root | Ground holds |
|---|---|---|
| 1A | Michelle's house | house, kitchen |
| 1B | park | park |
| 1C | freight terminal | terminal, loading docks, observation shaft, service level, processing line |
| 2A | facility perimeter | perimeter only |
| 2B | records archive | archive |
| 2C | command levels | command levels, maintenance network |
| 3A | detention level | detention level, holding block, medical level |
| 3B, 3C | regional facility | **the whole facility** (owner question 2) |

**Reachable** = the ground, plus the destination of every declared connection whose access fact holds
(or that has none) from any reachable area, repeated until nothing new is added. Also included: a
created area whose `connects_to` names a reachable area. In 1A, outside is reached through the
connection, and from outside the kitchen is one move. A closed access fact breaks that chain.

**Gated inside the ground:** an area that is the `to` of any declared connection with an access fact
can be entered only through an open one, even inside the ground. This is how an author protects a
route without a new field.

Why not simpler rules:

- **"Any area above or below"**, or parent-to-child steps: 2A would reach the archive in two moves
  through the regional facility, past the supervisor gate that 2A is about.
- **"Where the scene places things"**: 2A would reach Brandon's hideout and the corridors, and 3A the
  surface.
- **The union of the scene's place and Kristin's place**: 3B's core move, from the corridors to the
  executive office, would be refused.

No rule derived from placements fits all nine scenes. The ground rule is the closest: it is right for
seven and too wide for two.

**Who may move where:**

- **The player character**, a companion, a group, or a vehicle with someone in it: any reachable area.
  A thing that holds a character passes the rule for each character inside.
- **Another character** who is not a companion: also any area the binder knows outside the ground. They
  leave, and the player cannot follow them there (owner question 3).
- A **move to the current area's spot** (an enterable thing, a seat) is the existing reach path and is
  unchanged.

**Invented places** (step 3, with W7 and E6): an `area` addition needs a parent in the ground, or a
`connects_to` naming only reachable or created areas. It may **never** connect to an authored area
outside the ground, because that would be a shortcut past a protected route. Caps are unchanged: one
new usable place per scene, none in the climax. An accepted invented place persists. A later scene
reaches it only if it lies in that scene's ground.

**Binding** (an E2 change): every area in the reachable set binds by name. Areas above the root still
bind, as today, but a move to one is refused. Hidden areas and areas of later scenes never bind.

### 2.3 What the draft call is told

The contract's "connected places" becomes **PLACES**, built by the engine:

- Kristin's place.
- Up to six reachable places, closest in the area tree first. Each shows its authored description,
  the people there, and up to three visible things. Unlisted reachable places still bind if named.
- A declared way that is shut now, marked "(the way is shut now)".
- **WITH Kristin:** the companions alongside her.

The section never lists a transition, a target scene's place, a hidden area, or an unreachable
authored place. Connection `arrival` text is **not appended** in the draft path. The draft has already
told the arrival, and an accepted draft is never rendered again, so appending it would repeat it. The
destination's description carries the same facts. This reverses the plan's untested proposal to
append it verbatim. I made that call because it can be undone in one line; say if you want the
arrival text kept.

Proposed instruction lines (to the narrator guide; `{protagonist}` is filled in; one helper for the
draft and repair paths; not tested):

> PLACES lists the places {protagonist} can go from here.
> Walking to something in the same place is not a change.
> Going into or through something here is not a move.
> Report a move only when someone goes to a place in PLACES.
> The people WITH {protagonist} go where {protagonist} goes.
> To leave one of them behind, report a move for that person to where they stay.

**There is no always-on pushback line.** Several earned scene changes came on commands that go into or
through a thing in the scene: 1B "Follow Brandon into the storm drain" and "…out through the distant
exit", and 3B "…enter the ventilation shaft". The storm drain is a fixed `opening` that cannot be
entered (checked). A line such as "If the command names another place, show why Kristin cannot get
there" could make the model refuse that exit. The bridge would then say "The park pursuit was behind
them", a new seam. So the engine pushes back only in the repair (§2.5), and only when a reply proposes
a move to a place it can name but not reach. The engine decides; the model does not guess what counts
as a place.

### 2.4 Who moves, and nobody teleports

| Who | Rule |
|---|---|
| Player character | `World.move`, never `place`. Validated by the reachable rule, not by reach. Declared route consequences apply on the copy before steps 8 to 13, so dependency checks see them |
| Companions | Those alongside go too, recorded as `engine_added` `move` changes with `by` set to the player character. They are never an `npc_move` and never their own progress. **A companion named as `thing` in any change of the same reply is not carried**: the reply decides where they are. No engine line is published, because the draft was told who is WITH Kristin |
| Carried things | Go with their holder (the tree). Nothing to add |
| Vehicles | Moving a thing that holds characters is travel for each of them, and the companions of a driver aboard are carried too. Companions go into the vehicle only if a free seat exists; otherwise they stay beside it (a fix to `World`; see TW) |
| Groups | Same rule as a character. Members go with the group. A group never holds a thing |
| Others | Section 2.2 |
| At a scene change | Unchanged: `apply_scene_placements` places everyone and resets companions from the scene's list. Inventions are never companions, so an invented ally told as coming along stays behind (a known limit) |

Checked in the data: at every scene change, each companion of the old scene is either a companion of
the next or placed by it, so no one is dropped silently. A package load check could keep it that way.
That is a small separate story-gap check, not World work.

### 2.5 Blocked and impossible journeys

- **Unreachable place** (forward travel, a far place, a place above the root): step 7 refusal
  `place_unreachable`, which goes to the one repair. Repair message:
  > {protagonist} cannot get to [place] from here now. Show the attempt.
  > Show one thing the player notices about [thing].

  `[place]` is the name the reply itself bound. `[thing]` is a visible thing linked to an offered
  opportunity or the objective, chosen by the goal cue's selector and sharing its used-thing list
  (fun.md §4). Without one, the second line is left out. fun.md's "End on something already here that
  the player could try." keeps the pushback from inventing a new hook, which is how the archive door
  happened. The reason never names a transition, an
  unmet fact or anything hidden. This turns "you can't go there" into the way there running through
  here. Repeated tries also raise the stall count, and the W−2 goal cue answers them as fun.md already
  says.
- **Shut declared way:** `way_shut` with the same repair, first line "The way to [place] is shut."
  The model already knows it is shut from PLACES, so most drafts tell it right first time.
- **Repair spent:** the E9 fallback as specified. Until E9 exists, the E3 stopgap (`piece_failure`).
- **A fixed or impossible move:** unchanged (E4, `move_refused`).
- **Prose that tells a trip with no move** (the 1A park case without a `move`): only review can notice,
  and only on reviewed pieces. This is a known limit, and the price of having no always-on pushback
  line. PLACES and "Report a move only when someone goes to a place in PLACES" are the prevention, and
  M2 measures them.

### 2.6 Scene changes that coincide with travel

Beyond the instruction choice in §2.3, nothing new is needed. An exit into or through a thing in the
scene (a drain, a shaft) is told in prose with no `move`, and the bridge carries the trip. Today's
order holds, and the "opens" lines stay first:

> "opens" lines, draft prose, complication, bridge text, entry text

- The draft cannot reach the next scene's place, so it cannot tell the trip the bridge tells. That
  removes the 1A double arrival at its cause.
- The draft is never told that the scene may end. On the scene's first piece, "Just shown" carries the
  bridge and entry, so it continues from them.
- A move made on the piece that changes scene stays in the record; the final places come from the
  scene's placements.
- **Not solved:** a verbatim complication staged before a move may fit the old place badly (the "Go
  outside" seam). A deterministic rule exists: wait one piece when the player character's area changed
  this piece. It would delay authored beats, so I would measure first, using the whole-game reading,
  before building it.

### 2.7 Pacing

No new rule. Travel is a charged turn, like any piece, with the usual clock.

- Progress follows fun.md §4. A first arrival this scene at an area that existed before play counts
  as progress. Walking back does not, and neither do invented places or carried companions.
- One wrinkle: an `attempt.about` naming a far authored place counts once as exploration even when the
  move is refused. I would leave it, since it is once per place per scene.
- Cues go with the line's last piece as usual. Deadlines and the backstop are unchanged. The time a
  trip between scenes takes stays in the authored transition.

## 3. Contract changes (proposed dated note)

| Where | Today | Proposed |
|---|---|---|
| Changes, `move` paragraph | "Going somewhere is a `move` of a character to a connected area, using the existing traversal commit, so nobody travels without being named." | Going somewhere is a `move` of a character, a group, or a thing holding characters, to a **reachable** area ([travel.md](travel.md) §2.2), committed with `World.move`. Companions alongside travel as `engine_added` moves unless the reply names them in a change. The existing traversal commit is not reused: it uses `place` and drops companions |
| Inputs, scene view | "connected places" | PLACES, as in §2.3; arrival text never appended |
| E3 ruling, Travel | `travel_not_built` | Removed by TR1. New step-7 codes: `place_unreachable` and `way_shut`, both repair |
| E3 ruling, Record | `engine_added` only on an "open" `state` change | Also on a carried companion's `move` |
| Additions, `connects_to` | existing areas | Reachable or created areas only; never an authored area outside the ground |
| Isolation | never calls `match_traversal_command` | Unchanged. It also never calls `follow_connection` or `resolve_traversal` (the latter answers `already_there` for nested areas). Only the `Connection` data is reused |
| Published order | "opens" lines first | No engine line for travel or for carried companions |
| Known limits | | Prose can tell a trip with no `move`. An invented ally told as coming along is left at a scene change |

## 4. Test-first rungs

Each follows [tdd.md](tdd.md) rule 1. Each test is first seen to fail on its assertion, against
allow-all, refuse-all and one-rule-off stand-ins. Each is shown on the lighthouse fixture as well, with
a connection set up in the test using `World` calls, as E3 did (that fixture declares none). Refusals
also check that facts, turn count, fun state and published text are unchanged.

| Rung | Needs | Must | Must not | Guess (Codex) |
|---|---|---|---|---|
| **TW** (`World`, `packages/worldkeeper`) | none; can run beside round 27 | `areas_within(root)`; `smallest_common_area(a, b)`; `move(..., leave=ids)` keeps named companions put; companions go into a vehicle only if a free seat exists, otherwise they stay at its area | `place` never carries anyone; `move` never carries a companion who is not alongside; never two people in one seat. **It changes today's game** for a companion moved into a seat, so the full suite runs once | 40–80k |
| **TR1** authored travel | E3 3b, TW | the reachable set as a pure function (storygame); ground areas bind; a move is accepted for a character, a group and a vehicle with people aboard; companions recorded `engine_added`; route consequences applied once; `places_view(state)` tested alone (no rung owns the request yet); a move and then a scene change on one piece publishes prose, complication, bridge and entry once each. **Order inside one reply:** move Kristin outside, then act on the truck (it binds only against the state the first change left); open, then enter; a reply with no `move` whose transition fires (the storm-drain exit) commits and publishes the bridge | 2A to the corridors or the regional facility; 1A to the park; 3A to Michelle's kitchen (it binds, but is refused); a hidden area binds; a gated area is entered with its access false; a reachable list naming a target scene's place or a transition; any published travel line; arrival text published; a turn charged on a refusal; a named companion carried | 120–220k |
| **TR2** in-story refusal | TR1, E9, E10b's thing selector | the repair message lines; the `[thing]` choice shares the goal cue's used list; the fallback when repair is spent | the reason names a transition, an unmet fact or anything hidden; the same thing twice running; a `[thing]` line with no visible linked thing | 50–100k |
| **TR3** invented places | TR1, W5, W7, E6 | an area addition inside the ground or connected to a reachable area; it persists through save and load; it is reachable in a later scene only inside that scene's ground | `connects_to` an authored area outside the ground; a second usable place in a scene, or any in the climax | 80–150k (partly inside W7 and E6) |

**Order:** TW beside round 27. TR1 after E3 3b and before E4 and E5, because "open the shed, then go
in" needs the openings. TR2 after E9 and E10b. TR3 in step 3. All of them before M1. The rung that
builds the request, which nothing owns yet, must include PLACES.

**What only a later billed proof can show** (proposed, not approved):

- *Behaviour*, within M2: that the model reports a `move` only for a real change of place, never for
  walking up to something or going into a thing here, and names companions it leaves behind. It must
  never refuse 1B's storm-drain exit or 3B's shaft. A pass rule is written before the run. Claude labels
  the replies blind against yes/no questions.
- *Fun and feel*: three matched journeys, each run against today's game: 1A, inside to outside and
  then an early "drive to the park"; 2C, forward travel; 3B, corridors to the office with both
  companions. The owner reads them blind, with engine text masked as in fun.md §10c, and gives wins,
  ties or losses. The whole-game reading (§10d) adds two questions per scene: "Does moving between
  places read as one continuous story?" and "Does anyone appear or vanish without a reason?" Neither
  reading has a pass bar.

## 5. Estimate

All of this is a guess. The rungs in this plan have run 0.5 to 4 times their estimates.

- **TW + TR1 + TR2: 210k to 400k.** TR3 adds 80k to 150k in step 3. The total is about **290k to
  550k**; plan for up to twice that.
- **Against what is left:** 1.109 million remains. Step 2 still needs round 27, round 28, E4, E5, E9
  and E10b, about 500k to 880k at face value. Step 2 plus TW, TR1 and TR2 comes to about 0.71 to 1.28
  million before overruns. It probably does not fit unless something else moves or the cap rises.
- **The story edits** for owner question 2, if chosen, are about 30k to 60k plus regenerating the
  entry snapshots.

## 6. Questions for the owner

1. **Early travel to a later scene's place** ("Drive to the park" before 1A is done). Should the story
   answer it, showing why Kristin cannot go yet and one thing here that leads there, with no jump
   ahead? **Recommended: yes.** It replaces today's silent jump ahead, which causes the double
   arrival, and today's vague replies, which cause the 2C stall.
2. **3B and 3C open the whole facility, surface included.** The 3A bridge says the primary exits are
   sealed. Choose one:
   - **(a)** Add declared ways with access facts for those exits, through the story CLI, in the
     change that moves players over. Adding them earlier would change today's game, whose route code
     drops companions.
   - **(b)** Add a new optional scene field listing the ground's areas.
   - **(c)** Accept it.

   **Recommended: (a)**, which needs no new schema. Checked: no fact today means "the surface gates
   are open". 3C's escape needs the surface reachable, so (a) also needs a fact that is false in 3B and
   true once Michelle releases the gates in 3C. That is either an existing 3C fact, such as
   `captives_reaching_surface`, or a new one asserted where the release happens. That choice is the
   author's.
3. **A character who walks off to a place the player cannot reach.** Allow it if the place has a name
   the game knows, so they leave and the player cannot follow? A walk to a place with no name stays
   prose, and they remain present. **Recommended: yes, and measure the unnamed case** before adding
   any reply field for it.
