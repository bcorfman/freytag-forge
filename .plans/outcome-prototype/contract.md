# Outcome prototype: proposal and transaction contract

Status: **draft** (2026-11-27; revised 2026-11-28 with the owner's second answers). Nothing is built.
Open points are under [Open](#open). Source: [new-game-plan.md](../new-game-plan.md). Budget and
acceptance cases: [evaluation.md](evaluation.md). Test results: [isolation-tests.md](isolation-tests.md).

## A line of commands

The engine splits the typed line with the existing splitter, **unchanged**. Each piece it returns is one
command and uses one turn, as if typed alone. Commands run in order. The whole line gets **one
narration** and publishes once, or not at all.

For each command:

1. **Start the turn** as today: count it, run the pacing pass that holds back trailing and guarded
   events, and stage any due cue or handoff.
2. **Interpret** it (one model request) against the state as it now stands. Earlier commands and the
   things they targeted go along, so "it" can be resolved.
3. **Validate** a candidate transaction on a copy of state.
4. **Commit** the approved result.
5. **End the turn** as today: clock, pacing passes, route events, scene transition, deadline.

So a timed event due between two commands happens between them, and the next command meets the new
state. A follow-up reveal becomes eligible the same way it does on separate turns. Each command has its
own delivery record, so one command's event text cannot overwrite another's.

Then **narrate** all the results (one request) and **publish** prose and state together.

## Where a line stops

Earlier successes stay. Later commands do not run and use no turn.

| At command k | What happens to command k |
|---|---|
| Moving a fixed thing | Free: today's fixed reply, no turn, state as before k. The reply says nothing else was done when other commands or changes are dropped. |
| Any other failure (`impossible` or a refused change) | Narrated; counts a turn. |
| Ambiguous | Free: "Do you mean X or Y?" covers only k. The answer reruns only k. |
| Game break | Today's warning covers only k. Its stored snapshot includes the earlier commands and their prose, so returning cannot undo them. |

If nothing succeeded before a free stop, there is no narration. If command k's reply is unusable
twice, the line stops at k: k is restored and earlier commands are kept and narrated. With no earlier
command, the turn fails as today. Only a narration rejected twice restores the **whole line**.

## What the interpreter sees

| Section | Content | Source |
|---|---|---|
| Command | The player's words for this command. | input |
| Earlier in this line | Earlier commands and their targets. | turn record |
| Scene view | The protagonist's place, connected places, visible things with their place and condition, held things, present characters. | `World` queries |
| Known | Established player-visible knowledge in this scene. | facts |
| Just shown | Text shown on the previous accepted turn, with the handles of its things. Current facts and things named in the command override it. | turn record |
| Opportunities | An opaque handle, the authored `earn_when` sentence and the things it needs. Only entries `explain_reveal` calls eligible. | package |

Things and places have per-line handles (`t1`, `p1`). The interpreter never sees hidden things,
secret text, delivery text that has not been shown, or effects.

## Proposal (strict JSON; unknown fields refused)

| Field | Meaning |
|---|---|
| `status` | `resolved`, `ambiguous` or `impossible` |
| `targets` | handles of the things the command is about |
| `choices` | two or more handles; `ambiguous` only |
| `changes` | zero to four items from the table below |
| `opportunity` | one opportunity handle, or null |
| `reason` | one plain sentence; `impossible` only |

| Change | Fields | Worldkeeper or engine check |
|---|---|---|
| `move` | thing, destination (place, thing or holder), `in` / `on` / `under` / `held` | `World.move`: visible, reachable, movable, no cycle |
| `travel` | place | a declared connection; existing traversal commit |
| `set_state` | thing, value | `World.set_axis`: a declared axis |
| `set_status` | thing, `destroyed` / `missing` / `incapacitated` | `World.set_status` |
| `introduce` | name, parent | incidental policy, then `World.create`; the engine mints the ID |
| `address` | character | present; changes nothing |

There is no player-action list. The six rows name changes to the world, not player verbs. Time is not
a change: the engine advances the turn and clock, as above.

## Validation and outcomes

Each command's transaction is all or nothing, and it ends as the existing `ResolvedTurnProposal`.

- **Success.** Every change passes. A claimed opportunity must have been offered and must still pass
  `explain_reveal` after the changes. The package, not the model, supplies its reveal, delivery text and
  effects. Effects can move or reveal a hidden thing. The model cannot. One reveal per command.
- **Fixed thing.** `World` refuses the move because the thing is fixed: today's fixed reply.
- **Impossible, or any other refused change.** Nothing proposed by this command is applied and no
  opportunity is granted. The narrator is told the attempt fails, with a reason built only from visible
  things.
- **Unusable reply** (bad JSON, unknown handle, unoffered opportunity): one retry, then the stop rule
  above. There is no word-matching fallback.

Pacing events, beats, transitions and ending logic stay engine-owned. A staged handoff keeps today's
rule, per command: if the command earned no reveal, the engine's existing handoff step applies.

## What the narrator receives and may do

It gets, in order for each command: the command, the approved changes or the failure, and any event or
pacing text due. It also gets the scene view **after** the whole line, including held things. It does
**not** get "just shown" or any earlier delivery text. A delivery due on this line is given as exact
text marked "added after your reply; do not repeat it".

It returns one prose segment per command, and nothing else: no `item_facts`, knowledge selection or
world changes. **The narrator cannot create things** (owner, for now). After each segment the engine
adds that command's delivery and end-of-turn authored text, once. Existing narration safety checks
still run. A thing that only the prose invents gets no entity; only an approved `introduce` creates
one. The evaluation counts a prose invention as a failure when it breaks the story.

Engine state can hold these rules strictly. Prose cannot: the narrator can still paraphrase a delivery or
claim a change that did not happen. The evaluation scores state and prose separately.

## Clues that stay true

A clue that something other than Kristin can reveal is recorded as the **state of the thing**, set by
the clue's fact. Here the drawer gets a two-value state (flush / gapped underneath). It lasts as long
as the drawer does, and the scene view shows it whenever the drawer is visible. Nothing extra remembers
it elsewhere. Other clues Kristin finds keep their existing sentences. The gap does not: once its fact
sets state, the engine hides its sentence, even when Kristin found it herself. In the **current** engine
the narrator then hears of the gap only when the command names the drawer. Live screen 3 must support
the drawer state before the arms are frozen.

## Story data (both evaluation arms)

Added with the story CLI:

| Reveal | `earn_when` | Extra condition |
|---|---|---|
| `k_sl_1a_h_r1` | compares one pass of the truck radio broadcast with the next | none |
| `k_sl_1a_d_r1` | reads the rest of the files on Michelle's recovered memory card | none |
| `k_sl_1a_c_r1` | pays attention to what the officers ask about or look at | `patrol_in_house` |

`k_sl_1a_c_r2` gets no sentence, so the new path never offers it: it cannot be earned after the patrol
leaves, and a later patrol event meets the same exit requirement. Also the drawer state above. Without
a sentence, the current matcher would fall back to the reveal's statement and show the interpreter the
secret. A copy of the lighthouse fixture gets `earn_when` and placements for the key and logbook.
Nothing changes the story schema.

## Isolation

The path is new code beside the current engine and is off for players. It **reuses** facts, Worldkeeper,
package loading, the command splitter, `explain_reveal`, effect and dependency validation,
`apply_proposal`, the per-turn pacing and handoff steps, narration safety and save/restore. It **never calls**
`resolve_references`, `reference_binding`, `recent_cue`, `match_traversal_command`, the standing,
boarding, taking, seating and fixed-refusal steps, `item_facts` capture, or lexical or model reveal
matching. No code or prompt line may name a player verb or a story word to decide an outcome.

## Known limits

The splitter keeps some typed lines whole, for example "…, then feel under it" and a comma list ending
in "and". Such a line is one command: one turn, one all-or-nothing result, at most one reveal. The
narrator sees the end state while describing earlier commands. Clues with no thing state, such as a
carving shown by a cue, behave as they do now. Only Scene 1A and the lighthouse fixture are in scope. A
model's judgment that an action meets `earn_when` cannot be proven. No Worker change is needed.

## Open

Proposed defaults, not yet answered by the owner:

1. **Typed sentences.** The splitter keeps "Go out to the truck. Bring my laptop inside." together (a
   tested result). To count two turns, the new path would separate typed sentences itself, then call the
   unchanged splitter on each.
2. **Limits per line.** At most three commands; later ones do not run and the engine says so. Each
   model call gets one retry, so at most eight requests (four for a single command).
3. **Scene change.** If a command changes the scene or ends the story, the rest of the line does not run.
