# Travel in the draft turn

Part of [new-game-plan.md](../new-game-plan.md). Written 2026-11-29 by the Opus fun designer, read-only
research plus offline probes (no model, no network). Revised the same day after the owner's answers.
**Status: design; owner answers recorded in §0; no rung approved. Reviewed 2026-11-29 ([review](../new-game-plan/travel-review.md): read it before §5, whose budget figures are out of date); from §6 question 1, only the story text (TT) is built; the 1A beat data (TB-s) and its step TB are not.** **Update:** TW and TR1 (without PLACES) are built; D5 changed ([rounds 39 to 42b](../new-game-plan/travel-rounds-39-42.md)). Where this file says companions follow only into areas, that is replaced. Companions:
[contract.md](contract.md), [fun.md](fun.md), [tdd.md](tdd.md).

## Summary for the owner

- **The game feels open because the narrator tells every move, not because of its routes.** The story
  declares two routes, both in 1A. Every recorded blind-player run predates the route code. Since then,
  14 of 1,284 recorded turns used a route, all a scripted "Go outside." The capture step moves Kristin
  anywhere it can name, with no route check.
- **Smooth scene changes come from authored text.** When a scene's goal is met, the game adds the
  bridge paragraph and the next opening, then quietly places everyone. There is no heading and no stage.
- **The new travel keeps both.** Walking up to something, or going into a thing here (the storm drain),
  is not a move. Kristin goes freely anywhere in the scene's ground and through open routes. The
  narrator may invent one place per scene. Companions and carried things go with her. Scene changes
  stay as they are.
- **Your answers are in (§0).** A try at a later scene's place gets an answer in the story, with a lead.
  Exits in 3B and 3C get locked routes. Their gate is the existing fact "a viable evacuation path is
  open". A character may walk off where Kristin cannot follow.
- **Every defect found now has a fix (§2), owned by a test-first step.** Six change today's game:
  - the route code keeps companions;
  - a shut route answers in plain words instead of a code;
  - companions no longer squeeze into a vehicle seat;
  - 1A's beats wait or change when Kristin is not where they happen;
  - the joining text uses one tense;
  - the locked routes themselves, added at cut-over (§0, item 2).

  Two of today's defects go only when players move over: the narrator taking Kristin to a later scene
  early, and a vehicle moving anywhere. Fixing them in today's code would remove the openness you like.
- **Cost:** about 0.54 to 1.01 million Codex tokens at face value, out of the roughly 2 million left. The
  rest of step 2 needs about 0.5 to 0.9 million more. Both fit at face value, but not with the usual
  overruns, and not with step 3 as well. One new question is at the end.

## 0. Settled (owner, 2026-11-29)

| # | Question | Owner | Recorded as |
|---|---|---|---|
| 1 | Early travel to a later scene's place | "YES, it is blocked" | answered in the story with a lead (§3.5); no jump ahead |
| 2 | 3B and 3C open the whole facility | "YES, add locked routes" | declared routes with an access fact (§2, D9). Proven test first on a copy of the story now. Added to the real story in the change that moves players over, because before then the routes would run through today's route code (D9 says why) |
| 3 | A character walking off where the player cannot follow | "YES" | allowed to any area the game can name (§3.2) |
| — | Budget | raised | about 2 million Codex tokens left for all remaining work |

## 1. Evidence

### Verified in code, data or recorded runs

| Finding | How checked |
|---|---|
| The story declares **2 connections**, both in 1A, with no access fact and no consequences. There are 8 transitions | loaded the package offline |
| The route path needs a command whose first word is one of ten verbs, naming one route's destination or via and **no other entity**. "Go to my truck outside and get my laptop" falls through to the model | `traversal.match_traversal_command` |
| All five blind-player runs (379 turns) ran on commits from before the route code (`50e7ca80`). After it, 14 of 1,284 turns used a route, all a scripted "Go outside." Limits: these are file dates (bench results are not in git), and hosted play does not appear | `identity.json` SHAs against git; analysis script |
| The narrated path moves people with no route check: `_apply_move` calls `World.move` on any resolved place, and `create_new_place` makes new areas | `item_facts.py` 263–266, 1327–1380, 1801–1840 |
| Scene changes place everyone with `World.place` and reset companions from the scene's list. Composition: draft prose, complication, bridge, entry | `apply_scene_placements`; `engine.py` 418–523, 1412–1461 |
| `World.place` does not carry companions; `World.move` and authored `on_assert` moves do, but only those alongside. `follow_connection` uses `place` | offline probe, 2A |
| A companion follows Kristin into the truck's only seat. Moving the truck to the park succeeds in `World` | offline probe, 1A (confirmed again by the coordinator) |
| The draft path refuses a character's move to another area as `travel_not_built`, but a group's or the truck's move as `out_of_reach` or `name_not_available` | probe through `apply_changes` |
| Sub-areas of the current area do not bind (2C maintenance network; per the coordinator, also 3A holding block and medical level, 3C broadcast chamber, 1C loading docks and service level); the area above does | `draft_names.known_ids` probe |
| `resolve_traversal` answers `already_there` for kitchen to house | code reading |
| **A refused route publishes its bare code as the narration** ("access_closed", "no_route", "already_there"). In this story no command can reach those refusals today; a story with an access fact would show them | `EngineRefusalTurn(resolution.refusal_reason)`; `tests/test_traversal.py` asserts the text |
| 3B and 3C place Kristin outside the scene's place; 2A places things in Brandon's hideout and the corridors; 3A and 3B on the surface | package placements |
| 1B's storm drain, the exit on its earned scene-change turn, is a fixed `opening` that cannot be entered | probe |
| Seats exist only in 1A (truck, workstation chair) and 1B (park bench); no scene before 1C has a companion | catalog; scene companions |
| `evacuation_route_open` ("A viable evacuation path from the collapsing facility is open") is a 3C fact. Only the two won escape outcomes set it (SL-3C-C r1 and r2); the surge outcome does not | `scenes/3C.yaml` 273, 689, 721, 788 |
| 1A's verbatim beats assume Kristin is inside: the staged back door, the officer walking in, the officer between her and the front door, Reyes and the drawer gap, the quiet kitchen | `scenes/1A.yaml` 333–428 |
| Tense of the joining text: bridges for 1A and 1C are present, the other six past; entry texts for 1A to 3B are past, 3C present; the model writes in the present | package texts |
| The story CLI has no address for a connection (`new` makes facts, beats and claims; `show connections.…` is an unknown address) | `story_cli --help`, `show` |

### What the records show (wording heuristic, 80 of 379 blind inputs; not committed moves)

- **Approaching something in the same place** is the biggest group ("go to the bench and examine it").
- **Forward travel to a later scene's place** is next: 1A "Drive to the park…"; 2C "Go to Detention Level
  3" five times, with no progress.
- **Real moves inside a scene** are the fewest: 1C processing line; 2C maintenance network; 3A medical
  level.

Seams seen at the joins:

- **1A early arrival.** The draft walked Kristin to the park bench, then the bridge drove her to the park.
- **Tense changes at every bridge.**
- **"Go outside" plus a beat written for an inside Kristin.** "Kristin steps outside… The front door
  opens. An officer walks in and heads straight for Michelle's workstation."

### What produces the two qualities (my judgment)

1. **Not room-based:**
   - coarse areas with wide aliases ("outside the house" is also the yard, the driveway, the street and
     the curb);
   - moving within an area is prose only;
   - no exits list is ever shown;
   - the narrator, not a verb list, reads "go".
2. **Flow without stages:** fact-triggered scene changes, told by authored bridge and entry text with no
   announcement, and silent placement. Routes play no part in either.

## 2. Defects and gaps: cause, fix, owner, tests

"Today" says whether the fix changes today's game. Every rung follows [tdd.md](tdd.md) rule 1 and is also
shown on the lighthouse fixture, with any connection set up in the test.

| # | Defect | Verified cause | Fix | Rung | Must | Must not | Today |
|---|---|---|---|---|---|---|---|
| D1 | The route commit leaves companions behind | `follow_connection` calls `World.place`, which carries no one | `follow_connection` calls `World.move`. The draft path never calls it | TC | with a companion alongside, a route turn moves both; consequences once; save and load | a companion not alongside is moved; a refused route changes anything | **yes**, now; no visible change in this story (no route before 1C has a companion) |
| D2 | The contract says travel uses "the existing traversal commit"; `resolve_traversal` answers `already_there` for nested areas | contract wording; `contains()` test | Contract note (§4) replaces the wording. The draft path uses its own reachable rule (§3.2) and never calls `resolve_traversal`. That answer is right for today's route path (Kristin in the kitchen is in the house) and wrong only as a travel check | TR1 | kitchen to house is an accepted move in the draft path | `resolve_traversal` or `follow_connection` called from the new path (import trap) | no |
| D3 | A refused route publishes a bare code | `EngineRefusalTurn(refusal_reason)` | `already_there` and `no_route` fall through to the narrated turn, as unmatched movement already does. `access_closed` publishes one engine line built from names: "The way to [place] is shut." | TC | each refusal publishes words, not a code; nothing changes on a refusal | any published text equal to a refusal code | **yes**, now; only stories with routes; in this story the refusals cannot be reached today |
| D4 | Sub-areas of the current area do not bind | `known_ids` takes only perceivable things (an area is reachable only if it is the actor's own), the areas above, and connection ends | `known_ids` adds every area in the reachable set (§3.2) | TR1 (an E2 change; old E2 tests may be updated) | 3A holding block and medical level; 3C broadcast chamber; 1C loading docks and service level; 2C maintenance network bind | a hidden area binds; an area outside the reachable set binds unless it bound before (an area above the root still binds; a move to it is refused) | no |
| D5 | A companion follows into the truck's only seat | `_move_companions` writes each companion to the mover's new parent, whatever its kind | Companions follow only into an area. Into an enterable thing they stay at its area, still alongside, and board only by their own `move` | TW | Kristin into the driver's seat: the companion stays beside the truck; a move between areas still carries them | two people in one seat; a companion not alongside moved; `place` carrying anyone | **yes**, now (shared `World`); no visible change in this story (verified: seats only in 1A and 1B, companions only from 1C) |
| D6 | A vehicle moves to the park with no route check | `World.move` checks shape, fixedness and hiding, never routes. That is by design: authored effects and placements use it | The draft path checks every move whose thing holds a character: the move must pass the reachable rule for each character aboard and each companion that would follow. New `World` query `carried_characters(thing)` | TW (query); TR1 (rule) | the truck with Kristin aboard moves to a reachable area | the truck to the park; a container holding a person to an unreachable area | no. **Today's capture keeps this until cut-over:** it is the same unchecked move that gives today's openness; checking it there means building this design into retired code without the in-story answer |
| D7 | Vehicle and group moves refused under the wrong codes | only a character hits the travel check; others fall to reach, which needs the same area | The route check runs first for any move of a character, a group or a thing holding characters. Codes: `place_unreachable`, `way_shut` | TR1 | a group into 2C's maintenance network accepted; a group or a truck to an unreachable area gets `place_unreachable` | `out_of_reach` or `name_not_available` for a bound, unreachable area | no |
| D8 | Today's narrator takes Kristin to a later scene's place early (1A park) | capture moves to any resolved area | The draft path cannot list or reach it; a try is repaired into an in-story answer with a lead (§3.5) | TR1 (refusal), TR2 (repair text) | 1A to the park repaired; the repair names a visible linked thing | the repair names a transition, an unmet fact or anything hidden | no; **today's game keeps it until cut-over**, for the reason in D6 |
| D9 | 3B and 3C open the whole facility, exits included | the ground rule's root there is the regional facility | **Locked routes** from `regional_facility` to `facility_escape`, `facility_perimeter` and `freight_terminal`, each with access fact **`evacuation_route_open`**, which already exists (§1). A gated area and everything below it are entered only through an open route, unless the mover is already inside. Authored arrival text is required by the schema (one short line each, through the usual story-writing route) | TS (CLI and copy proof), TR1 (the rule) | on a temporary copy made with the CLI: 3B and 3C exits shut until the fact holds, and open after; 2A and 1C, already inside their gated area, move freely within it | the surface reached in 3B; the gate opened by anything but the fact; an invented area connected to a gated one | **yes**: the real story edit waits for cut-over. Added earlier, commands such as "Go to the facility perimeter" in 3A would match today's route code and get a flat "the way is shut" line in place of narration |
| D10 | A verbatim beat staged before a move misfits the new place | beats carry fact conditions only; their text assumes a place | New optional beat field **`where`** (an area). Before a verbatim line is appended, the engine reads the player character's area on the committed world. Outside `where`, the beat **waits** (as an unmet `when` does), unless the beat also has **`elsewhere`** text, which is shown instead | TB (schema, CLI, shared append); TB-s (1A data) | a beat with `where` and no `elsewhere` waits until Kristin is there, then fires once; with `elsewhere`, the other text fires at once; a story with neither field is unchanged; works in both paths | a waiting beat counted as a pressure event; both texts shown; a beat read by a word in its text | **yes** (TB-s): 1A's place-bound beats get `where`. Pressure beats also get `elsewhere` lines, through the usual story-writing route |
| D11 | Arrival text would repeat the draft's arrival | an accepted draft is never rendered again | The draft path never appends `arrival`; the destination's description is in PLACES | TR1 | a route move publishes the draft prose only | `arrival` text published by the draft path | no |
| D12 | Tense changes at every scene join | the joining text mixes tenses (§1); the model writes in the present | **A defect**: the story's own bridges disagree, so it is not a chosen style. Fix: all bridge and entry text in the present tense, except backstory (events before the scene stays in the past). Edited with the CLI's `bridge` and `scene` addresses; entry snapshots regenerated. One draft line, "Write in the present tense." | TT | the compiled story differs only in those texts; both story gates and the entry-snapshot check pass; the draft line in every draft and repair path | any other text changed; a story word in a rule | **yes** (owner question 1) |
| D13 | Prose that tells a trip with no `move` | no reply field reports prose alone | Cannot be fixed deterministically, since no code may read the prose for places. PLACES, D8 and "Report a move only when someone goes to a place in PLACES" prevent it; review catches it on reviewed pieces; M2 measures it | — | | | — |
| D14 | An invented ally told as coming along is left at a scene change | inventions are never companions (contract) | Kept as a known limit; changing it reopens a settled contract rule. PLACES shows who is WITH Kristin, so the draft knows the invented ally is not | — | | | — |

## 3. Design

### 3.1 Principles

- Geography protects the fiction; facts protect the plot. A move never earns a scene change.
- **Walking to something in the same place is not a move**, and neither is going into or through a thing
  here. Reach (W3) already covers acting in the same area.
- The player never sees an exits list. The draft call sees PLACES.
- The bridge owns the trip between scenes. The draft owns moves inside the scene.

### 3.2 Where a character can go

**Ground** (storygame): the root is the smallest area containing both the scene's `location_id` and the
area where the scene places the player character. The ground is that root and every area below it,
plus areas created during play with a parent in the ground.

| Scene | Ground |
|---|---|
| 1A | house, kitchen (outside by its route) |
| 1B | park |
| 1C | freight terminal and everything below it |
| 2A | facility perimeter |
| 2B | records archive |
| 2C | command levels, maintenance network |
| 3A | detention level, holding block, medical level |
| 3B, 3C | the whole facility, with its exits locked (D9) |

**Reachable** = the ground, plus each declared route's destination whose access holds (or that has none)
from any reachable area, repeated until nothing new is added, plus created areas whose `connects_to`
names a reachable area. A gated area and everything below it are excluded unless reached through an
open route or the mover is already inside.

Why not simpler rules:

- **Any area above or below**: 2A reaches the archive in two moves.
- **Where the scene places things**: 2A reaches the hideout, 3A the surface.
- **The two places joined**: 3B's corridors-to-office move is refused.

**Who may go where:**

- The player character, a companion, a group, or a thing holding characters: any reachable area.
- Another character (settled 3): also any area the binder knows. They leave; the player cannot follow
  past an unreachable place.
- A move into an enterable thing in the same area is the existing reach path.

**Invented places** (TR3): a parent in the ground, or `connects_to` only reachable or created areas,
never a gated or outside authored area. One per scene, none in the climax. They persist, and a later
scene reaches them only inside its own ground.

### 3.3 What the draft call is told

PLACES replaces the contract's "connected places":

- Kristin's place.
- Up to six reachable places, closest in the area tree first, each with its authored description, the
  people there and up to three visible things.
- Shut routes, marked "(the way is shut now)".
- WITH Kristin: the companions alongside her.

It never lists a transition, a target scene's place, a hidden area or an unreachable authored area.

Instruction lines (narrator guide, one helper, every draft and repair path; untested):

> PLACES lists the places {protagonist} can go from here.
> Walking to something in the same place is not a change.
> Going into or through something here is not a move.
> Report a move only when someone goes to a place in PLACES.
> The people WITH {protagonist} go where {protagonist} goes.
> To leave one of them behind, report a move for that person to where they stay.
> Write in the present tense.

2026-11-30: two of these lines are reworded, and two added, in the
[request rulings](contract.md#request-rulings).

There is no always-on pushback line. 1B's exit is "into the storm drain", which cannot be entered, so a
line such as "show why Kristin cannot get there" could make the model refuse it. The bridge would then
say "The park pursuit was behind them", a new seam. The engine pushes back only in the repair (§3.5).

### 3.4 Who moves

| Who | Rule |
|---|---|
| Player character | `World.move`, checked by the reachable rule first. Route consequences apply on the copy before steps 8 to 13 |
| Companions | Alongside ones follow into areas as `engine_added` `move` changes, `by` the player character. They are never an `npc_move` or their own progress, and get no engine line. A companion named as `thing` in any change of the reply is not carried. Into an enterable thing they stay beside it (D5) |
| Carried things | Go with their holder |
| Vehicles and groups | The reachable rule for every character a move carries (D6, D7) |
| At a scene change | Unchanged: `apply_scene_placements` and the companion reset. Checked: each companion is either kept or placed by the next scene, so no one is dropped. A package load check can keep it so (a story-gap item, outside these rungs) |

### 3.5 Blocked and impossible journeys

- **Unreachable** (`place_unreachable`) or **shut** (`way_shut`): a step 7 refusal that goes to the one
  repair. The repair message:
  > {protagonist} cannot get to [place] from here now. Show the attempt.
  > Show one thing the player notices about [thing].

  For a shut way, the first line is "The way to [place] is shut." `[place]` is the reply's own bound
  name. `[thing]` is a visible thing linked to an opportunity or the objective, from the goal cue's
  selector and its used list. The line is left out when there is none. fun.md's "End on something
  already here that the player could try." keeps the pushback from inventing a hook.
- **Repair spent:** E9 fallback; until then, the E3 stopgap.
- **Fixed things:** E4, unchanged.

### 3.6 Scene changes

The published order is unchanged: "opens" lines, draft prose, complication (now place-aware, D10),
bridge, entry (one tense, D12). An exit into a thing (a drain, a shaft) is prose with no `move`; the
bridge carries the trip. The draft is never told the scene may end. "Just shown" carries the bridge and
entry into the next scene's first piece.

### 3.7 Pacing

No new rule; travel is a charged turn with the usual clock.

- Progress (fun.md §4): a first arrival this scene at an area that existed before play counts. Walking
  back does not, and neither do invented places or carried companions.
- One wrinkle: a refused far place named in `attempt.about` counts once as exploration. It is left as
  it is, since it happens once per place per scene.
- A beat waiting on `where` is not a pressure event until it fires, so the pressure cue covers the gap.

## 4. Contract changes (proposed dated note, for the coordinator to apply)

| Where | Today | Proposed |
|---|---|---|
| Changes, `move` | "…a `move` of a character to a connected area, using the existing traversal commit, so nobody travels without being named." | A `move` of a character, a group or a thing holding characters, to a **reachable** area ([travel.md](travel.md) §3.2), committed with `World.move`. Companions alongside follow into areas as `engine_added` moves unless the reply names them in a change. `follow_connection` and `resolve_traversal` are not used |
| Inputs | "connected places" | PLACES (§3.3); `arrival` never appended |
| E3 ruling, Travel | `travel_not_built` | Removed by TR1; `place_unreachable` and `way_shut`, both repair |
| E3 ruling, Record | `engine_added` on an "open" only | Also on a carried companion's `move` |
| Additions, `connects_to` | existing areas | Reachable or created areas only; never a gated or outside authored area |
| Isolation | bans `match_traversal_command` | Also `follow_connection` and `resolve_traversal`; only `Connection` data is reused |
| Story data | | Beat `where` and `elsewhere` (optional); locked routes (D9) at cut-over |
| Known limits | | D13, D14 |

## 5. Rungs, order and estimate

| Rung | What | Needs | Changes today's game | Guess (Codex) |
|---|---|---|---|---|
| TW | `World`: companions into areas only (D5); `areas_within`, `smallest_common_area`, `carried_characters`; `move(..., leave=ids)` | none | yes, invisible in this story | 50–90k |
| TC | Today's route code: `move` not `place` (D1); words not codes (D3) | TW | yes, invisible in this story; old route tests updated | 30–60k |
| TR1 | Draft-path travel: reachable rule, gates, binding (D4), vehicles and groups (D6, D7), companions, consequences, PLACES as a pure function, no `arrival` (D11), codes, and the order cases (move outside, then act on the truck; open, then enter; a storm-drain exit with no `move` and a scene change) | E3 3b, TW | no | 140–250k |
| TS | CLI `new connection` (with access fact and arrival); D9 proven on a temporary copy | TR1 | the CLI only; the story edit is at cut-over | 50–90k |
| TB | Beat `where` and `elsewhere`: schema, CLI, the shared append in both paths (D10) | E3 | no, until data is added | 80–150k |
| TB-s, TT | 1A beat data (D10); present-tense joining text (D12); entry snapshots | TB; owner question 1; wording through the usual story-writing route | **yes** | 60–120k |
| TR2 | Repair text for blocked journeys (D8) | TR1, E9, E10b | no | 50–100k |
| TR3 | Invented places | TR1, W5, W7, E6 | no | 80–150k |

**Order:**

1. TW, beside round 27.
2. TC after TW.
3. TB at any point after E3.
4. TR1 after rounds 27 and 28, before E4 and E5.
5. TS after TR1.
6. TB-s and TT once the owner answers question 1.
7. TR2 after E9 and E10b.
8. TR3 in step 3.

All of them come before M1. The rung that builds the request, which nothing owns yet, must include
PLACES and the tense line. At cut-over: the locked routes, then retire `follow_connection`,
`match_traversal_command` and today's capture (which ends D6 and D8 in today's game).

**Estimate (guesses; past rungs ran 0.5 to 4 times over):**

- **Travel:** about **540k to 1.01 million**. TR3 is 80k to 150k of that and belongs to step 3.
- **The rest of step 2:** rounds 27 and 28, E4, E5, E9 and E10b come to about 500k to 880k.
- **Together:** about 1.04 to 1.89 million against roughly 2 million left. That fits at face value but
  not with typical overruns. It does not cover step 3, the request builder or the Scene 1A story work.
- **If the budget gets tight,** do TW, TC, TR1 and TR2 first: they carry the two qualities and the
  owner's three answers.

**Later billed proofs** (not approved):

- **M2:** the model reports `move` only for real place changes and never refuses 1B's drain or 3B's
  shaft.
- **The owner reads blind, against today's game:** three matched journeys (1A in and out, then an early
  "drive to the park"; 2C forward travel; 3B corridors to the office with both companions).
- **The whole-game reading** adds three questions: "Does moving between places read as one continuous
  story?", "Does anyone appear or vanish without a reason?" and "Does the tense stay the same across
  the scene change?"

None of these has a pass bar.

## 6. Questions for the owner

1. **Story text that changes today's game now:** present-tense bridges and scene openings (backstory
   stays past), and place-aware 1A beats (the drawer gap waits until Kristin is in the kitchen; the
   officer's arrival gets a line for when she is outside). The wording goes through your usual
   story-writing route. The same route writes the one arrival line the schema requires for each locked
   route. **Recommended: yes, both, now**, since they improve today's game as well.
