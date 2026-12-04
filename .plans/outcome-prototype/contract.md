# The draft turn: proposal and transaction contract

Status: **frozen** (2026-11-28). A change now needs a dated note saying why. Nothing is built. It implements
[new-game-plan.md](../new-game-plan.md) and replaces the six-operation interpreter contract (git
`a2c03249`), including its rule that the narrator creates nothing. Companions:
[fun.md](fun.md) (fun design), [tdd.md](tdd.md) (what is proven first),
[evaluation.md](evaluation.md), [transactions/](transactions/README.md) (worked examples).

Fun is part of this contract, not a later check: it appears in the inputs, the reply, the engine
steps, repair, rollback and the record. On 2026-11-28 the owner accepted the contract's defaults and
added a protected list ([Settled](#settled)). Later changes are dated in
[Changes since the freeze](#changes-since-the-freeze).

## One typed line

1. Save the **line checkpoint**.
2. Split with the existing splitter, **unchanged**. Each piece it returns is one command and uses one
   turn. There is no earlier sentence split.
3. Run the pieces in order. Each sees the **actual** candidate facts left by the pieces before it.
   Drafts stay private.
4. Check the composed line, then **publish prose and state together, once**.

## One piece, in order

| # | Step | Failure goes to |
|---|---|---|
| 1 | **Piece checkpoint.** Start the turn as today: count it, run the pacing pass that holds back trailing and guarded events, stage any due cue or handoff. Compute the quiet count. The stall count and the line's cue are worked out at the start of the typed line and the cue goes with its **last** piece ([fun.md §4](fun.md)) | |
| 2 | Build the request | |
| 3 | **Draft call** | infrastructure failure |
| 4 | Parse strict JSON; unknown fields and values refused | repair |
| 5 | Non-empty `clarify` | free stop: clarification |
| 6 | **Fixed check** on `attempt.relocates` and on any `move` change ([ruling](#fixed-things-ruling-2026-12-04)) | repair |
| 7 | On a copy of state: bind names, apply `additions` as one batch, then `changes` in order, then `commitments` | repair |
| 8 | If `discovery` is set: it was offered and is still eligible on the copy | repair |
| 9 | Fun rules: role downgrade, no invented requirement, invention caps, promises name a thing, no harm to a listed entity unless `by` is the player character | repair (caps, requirement, harm by someone else); downgrade is not a failure |
| 10 | Existing narration safety checks on the draft prose | repair |
| 11 | Apply the granted reveal: the **package** supplies delivery text and effects, inserted once | |
| 12 | **Review**, when required, of the composed piece (prose plus appended delivery) | repair, or warning |
| 13 | **Dependency and protected-list checks** on the copy, after effects | warning |
| 14 | Commit the copy internally. End the turn as today: clock, pacing passes, route events, scene transition, deadline | |

Pacing events, beats, transitions, deliveries and endings stay engine-owned. A staged handoff keeps
today's rule per piece: if the piece earned no reveal, the engine's handoff step applies. Each piece
has its own delivery record.

## What the draft call receives

| Section | Content | Source |
|---|---|---|
| Command | The player's words for this piece | input |
| Earlier in this line | Earlier pieces, what they were about, and their accepted prose | turn records |
| Scene view | The protagonist's place, connected places, visible things with place and condition, **full custody**, present characters | `World` queries |
| Known | Established player-visible knowledge in this scene | facts |
| Just shown | Text published on the previous accepted turn. Current facts override it | turn record |
| Scene outline | Goal (always); `feeling`, `pressure` and present people's bios and `wants` when authored | package, branch facts |
| Opportunities | An opaque handle, the authored `earn_when` sentence and the things it needs; only entries `explain_reveal` calls eligible | package |
| Open threads | Up to three, each with a handle | facts |
| Remembered | At most once per scene, one earlier player-made fact or invention | `World` query by entity link |
| Cue | At most the cues due this turn: pressure, goal, closing | turn records |

Each optional story field is left out when absent. Things, places and people are given **by name**, as
the [grounding guide](../../docs/world-model-grounding.md) requires. Only opportunities and threads have
handles. The call never sees hidden things, secret text, delivery text that has not been shown, or
effects. An opportunity without `earn_when` is not offered: its statement is never used as a substitute.
No authored narration sentence is offered as something a character may say.

Because one call now reads the command and writes the prose, it must receive custody. See [Settled 1](#settled).

## Reply (one JSON object)

Parsing is strict: the whole reply is one JSON object with no repeated key and no unknown field at any
level. All seven fields below are required. In an addition, `ref`, `name`, `kind`, `parent` and
`description` are required, `role` defaults to scenery, `under` and `fixed` to false, and `person` is
required for a character and refused otherwise. `connects_to` is for areas only. An unoffered
opportunity handle is refused. `clarify` is empty or has two or more names.

| Field | Content |
|---|---|
| `prose` | The draft narration for this piece. Private until accepted |
| `attempt` | `about`: names of the things and people the command is about. `relocates`: names the player tries to move, **whether or not it succeeds** |
| `clarify` | Empty, or two or more names the command could mean |
| `additions` | New people, groups, things and usable places |
| `changes` | Proposed physical changes, in order. May be empty |
| `commitments` | Lasting promises and relationships |
| `discovery` | One opportunity handle, or null. One per piece |

There is no success or `impossible` verdict. The engine decides what is accepted. An observation or a
conversation can succeed with no change at all.

### Additions

| Field | Rule |
|---|---|
| `ref` | Temporary (`new1`), unique in the reply, never stored |
| `name` | 1 to 80 characters. Refused if it matches **any** entity, including hidden and out-of-scene ones, or a name that several share |
| `kind` | `thing`, `container`, `supporter`, `character`, `group` or `area` (no vehicle, seat, opening or story kinds in the first trial) |
| `parent` | An existing name or a `ref`. Required |
| `under` | Optional flag. `World` derives in, on and carried from the parent's kind |
| `fixed` | Optional flag, default movable. The only initial property. The narrator sets it, when it invents the thing, **only if the thing is too heavy or impractical to move or carry** (owner, 2026-11-28). It describes the thing itself: the engine stores it as a lasting property and enforces it, and a later attempt to move the thing does not change it. Fake replies cannot show that the model judges this well |
| `description` | Public, at most 300 characters. Stored as a fact; no code reads it as a mechanic |
| `role` | `scenery` (default), `lead` or `obstacle` ([fun.md §5](fun.md)) |
| `points_to` | Needed by a lead or obstacle: `goal`, an opportunity handle, or a name or `ref`. A missing or invalid one is **not** a parsing failure: the role is downgraded to scenery |
| `person` | Characters only: `part` (who they are here) and `motivation`, each at most 200 characters |
| `connects_to` | Areas only: existing areas this one connects to. Nearness in prose connects nothing |

The batch resolves temporary references on a copy and is all or nothing. Cycles, collisions and unknown
references are refused. A new thing has no state axes. A new character has only the engine's usual
ones, knows no protected secret and is never a companion. An invention never satisfies an authored
dependency and never adds a requirement to an authored opportunity, exit or transition. Authored
source files are never written.

### Changes

| `op` | Fields | Check |
|---|---|---|
| `move` | `thing`, `to`, optional `under`, `by` | New actor-reach query for `by` over `thing` and `to`, then `World.move` (fixed, hidden, kind, cycle) |
| `state` | `thing`, `value`, `by` | `World.set_axis`: a declared value only; same reach check |
| `status` | `thing`, `value` (`destroyed` or `incapacitated`), `by` | `World.set_status`; same reach check. The dependency check **must see it**: today it reads other facts, so this is a required fix ([tdd.md](tdd.md) W9). `missing` is excluded |

`by` names who does it. Holding is a `move` to a person. Going somewhere is a `move` of a character to
a connected area, using the existing traversal commit, so nobody travels without being named. These
operations name changes to the world, not player verbs. A protagonist change the reply does not
attribute to the command is a review question, not a word rule.

`World.move` today does not check reach, and `create` accepts shared names and hidden parents
([tdd.md](tdd.md)). Reach is a new query, because authored effects also use `move`.

### Commitments

`kind` (`promise` or `relationship`), `by`, optional `to`, `about` (at least one name or `ref` for a
promise), `text` (at most 300 characters). Stored as facts for recall by entity and scene link. Text
creates no mechanic: no companion, access, knowledge or exit comes from it. A promise opens a thread
with a deadline ([fun.md §5](fun.md)).

## Engine rules that need no model

| Rule | Behaviour |
|---|---|
| Ambiguity | A name the engine cannot resolve to one entity is never created and never guessed. The engine's own "Do you mean X or Y?" stays |
| Fixed | A visible fixed thing never moves. A draft that tries to move one is sent back once and the model writes the failed attempt ([ruling](#fixed-things-ruling-2026-12-04)) |
| Pacing | Cue order and per-phase bounds: [fun.md §4](fun.md). Never auto-award a reveal |
| Threads | Opened by a lead, obstacle or promise. A counted piece that is about the thread's entity and neither pays it off nor reaches what it points to is a fruitless pursuit, even if it adds description facts; after two, the closing cue is pending, and goes before a line's last piece when the thing is present, visible or carried ([fun.md §5](fun.md)) |
| Stall | Counted from **progress**, not from "any fact committed", at most once per typed line: inventions and their descriptions do not reset it; a line with a piece failure and no progress adds one ([fun.md §4](fun.md)) |
| Caps | Per scene: two new named people and one new usable place, none in the climax. A cap repair uses the line's only repair, so watch `flattened` |
| Near miss | On a denied discovery with repair left, the engine picks a visible needed thing for the hint, at most once per opportunity every three typed lines, never the same thing twice running ([fun.md §7](fun.md)) |

## Review

**Required** when the piece has any of: a discovery; a new character, group or area; a new commitment;
a change touching a remaining transition dependency, its fallback or a protected entity. The engine decides this from the
reply's contents, never from the model flagging itself. A review is not a second reading of the command
against the story, and it writes no facts.

Reply: `answers_command` (yes or no); `changes_match` (yes or no); `discovery_met` (yes, no,
uncertain, or null); `conflicts`, each with `caused_by` (`command` or `draft`), the draft words, the
cited fact handle and `uncertain`.

| Result | Engine action |
|---|---|
| `discovery_met` is not yes | Discovery denied; repair |
| `answers_command` or `changes_match` is no | Repair |
| Conflict, `draft`, certain | Repair. Never shown to the player. If it persists, fallback |
| Conflict, `command`, certain, with an established fact | Repair, so the world pushes back: the attempt is answered and fails or partly succeeds in the fiction. No warning (fun design: recording it only would let the draft play along with a contradiction) |
| Any uncertain conflict | Recorded only, so doubt never strips a turn |
| Unusable review reply | The one repair is a second review call. Still unusable: the piece fails |

Review never raises a warning. Only the two deterministic checks do: the dependency check and the
[protected list](#protected-list). Protecting written facts, such as that a person is alive, is not in
this trial.

## Repair, failure and the call limit

- **One repair per typed line**, shared by format, mechanics, safety and review. The repair redrafts
  the failing piece (or, for an unusable review, repeats that review). No second repair anywhere on
  the line.
- The repair message lists the exact rejected fields and reasons, the unchanged scene, "Keep every
  part that is not listed as a problem.", and on a denied discovery the near-miss lines.
- A reason never names a hidden or unmet thing. A refused name always reads "that name is not
  available", whether the clash is hidden, out of scene or shared.
- The engine diffs draft and repair. Dropped parts that were not rejected go to `repair_dropped`; a
  repair keeping only the answer is `flattened` ([fun.md §9](fun.md)).
- An accepted draft is not rendered again.
- **At most four model calls per typed line** in the trial. See [Settled 2](#settled).
- **Piece failure** (repair spent or unavailable): restore the piece checkpoint; publish earlier
  pieces, then a fallback line with the current goal and one visible thing that bears on it. With no
  earlier piece, only the fallback. It counts as a failure and adds to the stall count. A piece stopped
  by the call limit gets a fallback that says plainly this part was not done, so the player can type it
  again.

## Where a line stops, and what is kept

This is the one definition. Later pieces never run after a stop and use no turn.

| At piece k | Piece k | Earlier pieces |
|---|---|---|
| Clarification | Free. Restore piece checkpoint, store the question. The answer reruns only k | Kept and published |
| Accepted attempt that changes nothing | Accepted; counts a turn | Kept; later pieces **do** run |
| Warning | Pending (below) | Kept and published with the warning |
| Piece failure | Restored; fallback; counted as failure. Whether it costs a turn: no | Kept and published |
| Infrastructure failure (transport, quota, timeout) | No turn is charged | **Whole line restored** to the line checkpoint |
| Composed line rejected by the final safety check | No turn is charged | **Whole line restored** |
| Scene change or story end after k | Accepted | Kept; the rest does not run |

## Warnings and detours

| Case | Decided by | Player sees |
|---|---|---|
| Invalid world operation | `World` | A repaired, valid failed attempt, or the fallback line. Approval never overrides the world |
| The candidate leaves a required dependency unavailable | existing dependency check | Warning |
| Draft conflicts with an established fact | review | Nothing; repair |
| The candidate harms or destroys a [protected](#protected-list) person or thing | protected-list check | Warning |
| A new detail that fits | | Nothing; it becomes real |

**Pending state** holds: the warning, the piece checkpoint, and the **exact candidate** (its facts,
fired events, delivery record and published prose for this piece). It survives save and load. The
warning is in the story's voice and built from package text: the concrete loss and what continuing
opens. No new turn is accepted while it is pending. It says, in plain words with no game terms: what
happens; for a dependency, what it ends; whether any authored route to an ending would remain,
computed on the candidate; and the choice ([fun.md §8](fun.md)).

- **Continue:** the candidate becomes current with **no model call**, then step 14 runs once.
- **Go back:** restore the piece checkpoint. Earlier pieces stay, since the checkpoint holds them. The
  published text is the earlier pieces plus one engine line that the act was not done. No turn is
  charged and the stall count is unchanged.
- **Continue with no route left:** the engine says in one line that the planned story can no longer
  finish, and play goes on in the world with no goal cue or stall escalation, recorded `off_route`,
  until the detour rung exists.

Continue must restore the stored candidate itself. Re-applying fact operations and replaying world
capture, as today, is not enough.

After a continued departure the engine records which authored transitions are unavailable. A detour
gets a proposed local objective, what can be lost, the clock and an end within two stall windows; the
engine accepts and stores it as facts before it matters. It cannot rewrite history, restore a destroyed
dependency, harm a protected person or thing, or use up a payoff the main arc needs. The first trial has one
detour. Its reply fields and rules are in [E13 rulings](#e13-rulings).

## Protected list

Owner, 2026-11-28. A story may list people and things the player should be warned before harming:
`protected_entities`, a story-level list of entity IDs. Continuity Initiative starts with `michelle`.

| Rule | Behaviour |
|---|---|
| Trigger | A change in the candidate whose `by` is the player character leaves a listed entity destroyed, incapacitated or on its declared unavailable pole, where it was not so before. This is the same unavailability query as the dependency check ([tdd.md](tdd.md) W9) |
| Someone else's change | If `by` is anyone else, the change is a repair reason, not a warning: the draft may not harm a listed one on its own initiative ([fun.md §8](fun.md)) |
| Needs a later scene? | No. Unlike a dependency, it warns even when nothing needs the entity, and a fallback does not cancel it |
| Result | The same pending state, **continue** and **go back** as a dependency warning. It warns; it does not refuse. One candidate that triggers both gets one warning naming both |
| Not covered | The story's own authored effects. Harm the prose describes but no change reports: only review's `changes_match` can catch that, and only on a reviewed piece. Written facts |
| Missing list | The rule is inactive. A listed ID that does not exist is a package load error |

The decision uses declared IDs and world state only, never a word in the command or the prose. The
field is new story schema: it is added test-first, and the story data only with the story CLI.

## Rollback points

| Checkpoint | Taken | Restored by |
|---|---|---|
| Line | before splitting | infrastructure failure; composed-line rejection; a failed save at publish |
| Piece | before step 1 counts the turn | clarification; piece failure; go back |
| Candidate copy | at step 7 | discarded on any refusal; a repair starts a new copy from the state after step 1 |
| Pending candidate | when a warning is raised | continue (adopted); go back (discarded) |

Every restore returns scene, facts, fired events, turn index, cues, handoffs, delivery record,
pending question and **all fun state**. Fun state is derived from committed records or stored as
checkpointed facts; there is no separate counter ([fun.md §11](fun.md)). A repair keeps the turn count
and cue of step 1. Publishing writes state and prose together or neither.

## The record

One record per piece, plus line totals. It holds every field in [fun.md §14](fun.md), and also:
the command and piece index; the parsed reply (or the raw text if unusable); each refusal with its
step; accepted additions with engine IDs and temporary refs; accepted changes with `by`; the stop kind
from the table above; turn count before and after; facts before and after (or their diff); review
requirement reasons; calls and tokens including retries. Unusable replies and repairs stay in the
record and in every denominator.

The record is a superset of what `storygame/runtime/outcome_contract.classify_run` reads, including `text`,
`ending_latched` and `matched_candidate`. The classifier treats a repeated turn number as bad data, so it
is given its own view of the records: counted pieces, warnings and piece failures (marked `rejected`),
numbered 1, 2, 3 in order. Pieces stopped by clarification, the fixed reply, an infrastructure failure (fixed reply: superseded by the [2026-12-04 ruling](#fixed-things-ruling-2026-12-04))
or a rejected composed line are left out of that view, as is every piece of a line that was restored
whole (`line_restored`). They stay in the record and in every
denominator of the evaluation.

## Isolation

New code beside the current engine, off for players. It **reuses** facts, Worldkeeper, package loading,
the command splitter, `explain_reveal`, dependency and effect validation, the per-turn pacing and
handoff steps, authored delivery, narration safety and save/restore. It **never calls**
`resolve_references`, `reference_binding`, `recent_cue`, `match_traversal_command`, the standing,
boarding, taking, seating and fixed-refusal command-matching steps, `item_facts` capture, or lexical or
model reveal matching. The fixed reply **text** is reused; the check that triggers it is new. No code or (fixed reply: superseded by the [2026-12-04 ruling](#fixed-things-ruling-2026-12-04))
prompt line may name a player verb or a story word to decide an outcome. Narration safety is reused as
it is; no new word or pattern gate is added.

## Story data (both evaluation arms)

As before, added with the story CLI: `earn_when` on `k_sl_1a_h_r1`, `k_sl_1a_d_r1` and
`k_sl_1a_c_r1` (plus `patrol_in_house` on the last), and the drawer's two-value state set by the gap
fact. `k_sl_1a_c_r2` gets no sentence. A copy of the lighthouse fixture gets `earn_when` and
placements. The screens showed that near misses can select these sentences; this contract relies on
review, not rewording, and that is unproven. Optional `feeling`, `wants` and `tentpole` fields are not
added without the owner.

## Changes since the freeze

Owner, 2026-11-28, on approving the rest of step 2.

| Change | Rule |
|---|---|
| The engine opens a closed container | For a `move` or `state` whose `by` is the **player character**: if closed openable containers are the only reason the thing or the destination is out of reach, and each of them is itself within reach and not hidden, the engine opens them, outermost first, as changes of its own before that change. The record marks each `engine_added`. The engine publishes one plain line of its own for each, before the draft prose, since an accepted draft is never rendered again (the line is this design's choice, following the owner's earlier ruling that added steps are told to the player). Anything else that blocks reach (hidden, distant, missing, the actor shut in) is still refused, and anyone else's change is still repaired |
| Groups can act | `by` may name a person or a group, such as the officers. A group reaches from where it is |
| One holder | Only one person holds a thing. No change moves a thing to a group, and no addition places one in a group |
| Pacing (two Opus fun reviews, [pacing-review.md](pacing-review.md)) | The rules are [fun.md §4, §5 and §7](fun.md). They change step 1: stalls count once per typed line, and the one cue goes with the line's last piece. Climax: W 4, F 2, no new usable place. Stall count W triggers nothing; the authored nudge and handoff keep their timing. Thread state crosses scene changes. A promise is due after max(W, 5) turns and can be recorded `lapsed` |
| Pacing gaps (third Opus fun review, [pacing-review.md](pacing-review.md)) | The quiet count moves only on charged turns. A cue timer, separate from it, spaces pressure cues. Cues are tested just before the line's last piece, not at line start as step 1 says. A pending closing cue takes turns with a due goal or pressure cue. This replaces the Threads and Stall wording above where they differ |

## E3 rulings

2026-11-28, mine, made before building E3 within the owner's approval of step 2. Why: the freeze left
these four open, and each was a hole found while building World, E1 and E2 (probes and code reading).

**Containers.** Today `World.move` opens a closed container at either end of a move, for any mover,
and says nothing. So `containers_to_open(by, box)` is empty when the closed box is itself the
destination, and the box would open unrecorded.

| Case | Rule |
|---|---|
| Invariant | No accepted change opens or closes anything that the record does not list as a change |
| What must be open | The closed containers `containers_to_open` returns for the thing and for the destination, plus the destination itself when it is a closed openable container and the thing goes **in** it (not under it) |
| `by` the player character | The engine opens each, outermost first, as `engine_added` `state` changes with one published line each: the protagonist's name, "opens", and the thing's name with the fixed reply's article rule, then a full stop. Reach rules are unchanged: one that is hidden or out of reach is a repair (fixed reply: superseded by the [2026-12-04 ruling](#fixed-things-ruling-2026-12-04)) |
| `by` anyone else | Repair, unless an earlier change in the same reply already opened it |
| The actor is inside the closed container | It stays closed: no open change, no line, no repair. `World` needs a way to move without opening it; that is built with E3 |
| `state` or `status` on the destination or source itself | No extra rule |

**Record.** A change gains `engine_added` (default false). It is true only for a `state` change to
"open" that the engine added for the player character.

**Parts built later.** Until their rungs exist, E3 treats a non-empty `additions`, `commitments` or
`discovery` as a refusal with the reasons `additions_not_built`, `commitments_not_built` and
`discovery_not_built`: nothing changes and the piece goes to repair. E5, E6 and E11 remove them.

**A name the engine cannot bind.** The free clarification stop raised from `changes` amends the step table above, where a step 7 failure goes to repair. Binding is E2's: only what the player can know, never a hidden
thing. No string from a refused or unbound name is ever published.

| Reply field | Unbound (unknown, hidden or out of what the player knows) | Shared by two or more known things |
|---|---|---|
| `clarify` (step 5) | repair; never published | repair. Every entry must bind to one thing, all different. The published question is the engine's own `clarification_text`, built from the engine's names, never the reply's strings |
| `attempt.about` | ignored; the record keeps only bound IDs | ignored |
| `attempt.relocates` (step 6) | ignored | ignored |
| `changes`: `thing` | repair, "that name is not available" | a free clarification stop with the engine's question, when the candidates' shown names all differ; otherwise repair, "that name is not available". No repair is spent on the free stop |
| `changes`: `to` | repair | the same free stop, but only when that same string is also in `attempt.about` or `attempt.relocates` (reply fields compared with each other, never with the command); otherwise repair |
| `changes`: `by` | repair | repair: who acts is the model's own choice, so the player is not asked about it |
| `additions.parent`, `commitments` `by`, `to`, `about` | repair (once built) | repair |
| `points_to` | the role is downgraded (unchanged) | downgraded |

**A rejected piece, until E9** (2026-11-28; repair and the fallback depend on E3). Wherever the rules
say "repair", E3 records the step, a code and the rejected fields, restores the piece checkpoint,
publishes nothing for that piece and records `piece_failure`. It makes no second call. E9 replaces
this.

**Published order** (2026-11-28). The engine's "opens" lines, then the draft prose, then what the turn
adds as today: a verbatim complication and anything the end of the turn appends. When today's handoff
step replaces the narration with its fallback text, it replaces the draft prose and complication; the
"opens" lines stay first, since the openings happened. The narration safety check reads the draft
prose (and complication), not the engine's own lines.

**No command words in the scene view** (2026-11-28). Today's knowledge projection ranks reveals by
matching the command text, which [Isolation](#isolation) forbids. The new path builds the projection
with an empty command, as the opening does. Every E3 test runs with the forbidden functions replaced
by ones that raise. One shared helper is still called on that path: `candidate_matcher._matches_all`,
from the projection's ranking. With an empty command it matches nothing, whatever the reveal, so the
test trap raises only when it is given a non-empty command.

**The lighthouse case** (2026-11-28). For E3 the L0 layout is set up in the test with `World` calls,
as other setups are proven; no story file is edited. Its `earn_when` sentence is still needed by E5.

**The transaction task alone** (2026-11-29, mine, so E3's second and third tasks do not overlap). Until
task 3b, a non-empty `clarify` is also a stopgap refusal (`clarification_not_built`). Steps 6, 11, 12 and 13 do not run: with no change, none can apply. A line
of two or more pieces is refused before any model call until E8. A refusal in the record gains the
rejected `fields`. Until a story has objective IDs, `objective_id` is the scene ID.

**E3's third task, split in two** (2026-11-29, mine, before building; each row came from an offline
probe or from the frozen examples).

| Question | Ruling |
|---|---|
| Split | 3a: binding, `move`, `state` and `status`, reach, record fields, stopgaps. 3b: engine openings, published order, the clarification stop. Until 3b, a needed opening by the player character is refused as `opening_not_built`, anyone else's as `container_closed`, and an unbound or shared name is `name_not_available` |
| Travel | A character moved to an area it is not directly in is refused as `travel_not_built`. The traversal commit also carries consequences, access and arrival text, which no E3 example needs. **No rung owns travel yet**; it is needed before play |
| "Touching" a dependency | Review is needed when a change's thing is a remaining transition dependency itself, or when it sets the status of a dependency's fallback or leaves that fallback unavailable. Picking up the fallback needs none: T17 takes Michelle's phone and leaves room for only the discovery review |
| Review and warnings | Until built: `review_not_built` (step 12) and, when the candidate newly leaves a dependency unavailable, `warning_not_built` (step 13). The protected list stays inactive until S1 |
| A `World` refusal | `move_refused` or `change_refused`. E4 later turns a fixed one into the free stop |
| Storing the clarification (3b) | 3b publishes the engine's question and stores nothing. Storing it and rerunning on the answer are E8 (T18) |
| The lighthouse L0 | Ada is moved into the parlour with `World.move`: the sea chest is there, and areas inside one another are not the same place |

**Before task 3b** (2026-11-29, mine; both came from offline probes).

| Question | Ruling |
|---|---|
| A missing container | A thing is out of reach when it, or anything around or holding it, is `missing` (W3 already says "nothing hidden or missing"; only the target itself was checked). `set_status` takes a missing thing out of its place, so the hole needed a later move to put it back |
| Can an opening name a thing the player does not know? | No extra rule. With the missing fix, a random probe (21,315 cases, one actor, no hidden things, vehicles or views) found each container perceivable when its turn comes, opening outermost first |
| "Inside" the destination | Only an "in" step counts. An actor **under** a closed box is not inside it, so the box is listed to open; the 3a rule skipped it and `World.move` then opened it with no record |
| Where the rules live | Which axis a value belongs to, and which containers a move needs open, are `World` methods |
| 3b, split again | 3b-i in two tasks (`World`, then openings, the "opens" lines and the text helpers), then 3b-ii, the clarification |
| Where the "opens" lines go in | At the front of the proposal given to the end of the turn: after the handoff step and the narration safety check. Probed offline: the line stays first and appears once, through the handoff fallback and a scene change |

**While building 3b-i's game task** (2026-11-29, mine, before launch; why: the openings row names only `move` and `state`, and said nothing of the checks after changes).

| Question | Ruling |
|---|---|
| A `status` change by the player character that needs a container opened | Nothing is opened; refused as `container_closed`, as for anyone else |
| Do engine-added openings count after the changes? | Yes. They are changes: the dependency review check and the pacing progress rules read them like any other |

**While building 3b-ii, the clarification** (2026-11-29, mine, before launch; why: the E3 rulings give no codes or order, and one case could print the same name twice).

| Question | Ruling |
|---|---|
| Two `clarify` entries that are different things with one shown name | Repair: the question could not tell them apart |
| Codes | Every unbound or shared `clarify` entry is listed in one refusal, `name_not_available`, fields `clarify.N`. One thing named twice, or two with one shown name, is `clarify_invalid`, field `clarify` |
| Order of the names | A `clarify` question keeps the reply's order. A question raised by `changes` orders by shown name |
| Within one change | Names bind in the order `thing`, `to`, `by`, and the first problem decides. Across changes, the first change with a problem decides |
| "Shown names all differ" | Compared without regard to case. If any two candidates share one, repair |
| The record of a clarification stop | `text` is the published question; `line_restored` is false; no changes or fact differences |

## Fixed things ruling (2026-12-04)

Owner approved. It replaces the free fixed stop, its game-written sentence and, in the E4 rulings below, the rows on who the reply names, how the actor is written, "Nothing else in that command was done", several fixed things, the record and the fixed scorer terms (those terms still read saved records).

| Case | Rule |
|---|---|
| A fixed thing listed in `attempt.relocates` whose only change is a `state` change | Not a move. The draft goes on as usual ("closing the door isn't treated as moving it") |
| Any other try at moving a visible fixed thing, including a refused move after the game opens a container | The draft is refused (`fixed_in_place`) and sent back once with: "That thing is fixed in place and cannot be moved. Show the try failing. Do not list a move change for it." |
| The second draft | Listing a thing the model was told about, with no `move` change, is accepted and counts a turn. A `move` change on it, or another fixed thing, ends in the fallback line |
| No repair left | The fallback line ("That did not work.") |

The second draft's words are not checked against its changes unless a review runs for another reason. The staging game still uses the old narrator and its own fixed refusal.

## E4 rulings

2026-11-29, mine, before launch (why: the contract does not settle these cases).

| Question | Ruling |
|---|---|
| Which names are checked at step 6 | `attempt.relocates` in order, then the `thing` of each `move` change. Only a name that binds to one thing counts; shared and unknown names go on as before |
| Which things count | Declared fixed or marked fixed, visible, and in the player character's area. Never an area. One query: `World.fixed_in_view` |
| Who the reply names (owner, 2026-11-29, replacing "always the player character") | For each thing: the `by` of its first `move` change, when that is the player character, or another character or group that can reach the thing. Otherwise the player character, if `attempt.relocates` names the thing or no move does. A thing moved only by someone unclear or out of reach causes no stop here; step 7 refuses the change as usual. After an opening, the refused change's `by` |
| How the actor is written | One sentence per actor, in the order each actor's first thing appears; "Nothing else..." once, at the end. A group takes "try". A withheld name shows its label, never the name; otherwise a character's short name. A name starting in lower case gets "the" (unless it has an article) and a capital |
| A fixed thing seen only after the game opens its container | `World` refuses the move; that refusal is the same free stop, and the openings and earlier changes are discarded. Every other refused move stays `move_refused`. Fixedness is asked of `World`, never read from a refusal's text |
| "Nothing else in that command was done" | Added when the draft held anything besides moving the refused things: another change, an addition, a commitment, a discovery, or another `relocates` name (an unknown one counts). `attempt.about` never counts |
| Several fixed things | All named once, grouped by actor, in the order they first appear in the reply |
| Record | `stop: "fixed"`, `text` is the reply; no refusals and no changes |
| New scorer terms | `fixed_reply(NAME)`, `fixed_reply(NAME, says_nothing_else_done)`, `no_repair` |

## Travel rulings

2026-11-29, mine, while building travel TR1. They apply [travel.md](travel.md) §3 and replace the
E3 ruling's `travel_not_built`.

| Question | Ruling |
|---|---|
| Codes | `place_unreachable` and `way_shut`, both step 7 repairs |
| Does a companion's automatic follow need review? (**owner approved**) | No: it cannot make them unavailable to the player (why: Brandon is essential in 1A to 2C, so every move with him would need a review call). A companion's own move, and every other change, still does; the warning check is unchanged |
| Companions and seats (**rejected by the owner, 2026-11-29: a companion takes another seat position, never the leader's.** Rebuilt in [rounds 43 and 44](../new-game-plan/seats-rounds-43-44.md); the row's text is the old rule) | They follow as before, into vehicles too, but never onto a seat (an enterable supporter): they go as far as what holds it. Why: D5 as written stopped Brandon getting into the truck in today's 1B, which tests require |

## Seat rulings

2026-11-30, mine, from the owner's "Being in the truck means being seated in one of the seats."

| Question | Ruling |
|---|---|
| Who is bound by it | Every character put into a vehicle that has seats, by `move`, `place`, a story effect or `create`. A vehicle with no seats (a crate, a cart) still holds characters directly. Groups are crowds, not sitters, and are not bound |
| Which seat, for someone moving in without choosing | The operator seat (the one declared `seat_for` the vehicle) first when the mover owns the vehicle or nobody does; otherwise the other seats first (why: Brandon should not take the driver's seat of Kristin's truck) |
| Companions | Other seats first, the operator seat last. With no free seat they stay outside, at the vehicle's area |
| No free seat for a mover | The move is refused. In the new turn that is `seat_taken`; in today's game a narrated move lands outside the vehicle, with a logged issue |
| Already seated, "moves into the vehicle" | Stays in the same seat |
| New turn record | A move into a vehicle records the seat actually taken |
| What counts as sitting, in today's game | Any seat inside a vehicle, as well as the seats that counted before |

## Request rulings

2026-11-30, mine, before building the draft request (why: the input table does not settle these, and
two travel lines clashed with the change list).

| Question | Ruling |
|---|---|
| Two travel instruction lines ([travel.md](travel.md) §3.3) | Taking a thing and getting into a vehicle are `move` changes, so "Going into or through something here is not a move" and "Report a move only when someone goes to a place in PLACES" would tell the model to leave them out. Their meaning was travel only. Now: "Going through an opening here is not a move." and "Report that someone goes to another place only when PLACES lists it.", plus "When a person ends up holding a thing, report a move of the thing to that person." and "When a person ends up on a seat or in a vehicle, report a move to it." Untested wording |
| Seat sides | The scene view lists each seat's positions and who holds each; the reply format says a side is a free one listed there. No new instruction line |
| Scene view | What the player character can perceive. People carry their bios; a person still shown by a label gets no bio |
| Full custody | Every held thing among those the player knows, with its holder |
| Places away from here | A person or thing today's narrator still protects is left out. Things and people here are not filtered this way |
| Just shown | The last accepted piece's published text; before any, the scene's entry text |
| `feeling`, `wants`, opportunities, cues, threads, remembered | Absent until their story fields or rungs exist. `discovery` is null in the reply format until E5 |
| Additions and commitments | Listed in the request now, still refused until E6 and E11 |
| Relations and held things (grounding guide) | No relation is sent. A held thing says `held_by` instead of a place; `under: true` marks a thing under its place |
| Pressure | Left out when its words are the goal's words (6 of 9 scenes today) |

## Trimming the request

2026-11-30. Owner: apply only the instructions for the scene, the state of its things and, where
possible, the command ([design](../new-game-plan/instruction-trimming.md); building approved with
"Resume building"). Why this changes the contract: what the request holds now depends on the command.

| Question | Ruling |
|---|---|
| What the command may change | Which conditional instruction lines, which `can_be` lists and which conditional reply-format parts are sent. Nothing else, and no outcome |
| How it is read | Only for **names** of things, people and places the request already shows, including scene-scoped short names. No verb list and no story word in code. A named thing brings what is in or on it, and a named person what they hold |
| Ends | The rule of the first request build that nothing but the command text varies with the command. The empty-command knowledge projection is unchanged |
| Safeguards (mine, from an offline trial) | A command that names only people is not narrowed: "truck" alone is not a recognised name, so "Get in the truck with Brandon." would otherwise lose the seat line. "my X" counts as the player character's "X" |
| Reply format | All seven reply fields are still required; additions and commitments must be empty lists. Their sections and the limits are not sent |
| People's states | The model may set them, so the state-change part is sent whenever the request shows any `can_be` list |
| Companions | Their lines are sent when someone is with the player character and a place can be reached now **or** a seat or vehicle in view has a free place |


## Beat place rulings (TB)

2026-11-30, mine, before building TB (why: [travel.md](travel.md) D10 leaves these open; most come
from the code).

| Question | Ruling |
|---|---|
| Where the fields go | `where` on the beat (a declared area); `elsewhere` on each of its lines, so beats with guarded lines work |
| What waits | The whole beat: its effects and its being spent, not only its text |
| When it may fire | Only in the pass after the turn is committed that shows beat text. The pass before narration and the later pass with no text leave it waiting |
| "In `where`" | The player character is in that area or anywhere inside it, judged on the committed world |
| One text per turn | If another beat's text is already set that turn, it waits |
| Order among beats (found by TB-s) | Beats without `where` first; then placed beats that are not `trailing`; then placed trailing ones. Without this the officer's demand, which used to fire before narration, could fall behind an older placed beat |
| Load rules, only when `where` is set | Every line verbatim; `elsewhere` on every line or none; a beat that ends a scene needs `elsewhere`, so it cannot wait for ever |
| `elsewhere` without `where` | Allowed and unused: `story set` checks the whole package after each edit, so the lines must be writable first. Write `elsewhere` first and `where` last |

## E5 rulings

2026-11-30, mine, before building E5 (why: the contract leaves these open; some come from the code).
Built in two tasks: E5a (offering and handles), E5b (review, grant, denial, scorer). Only T11 can
pass end to end: T12, T13 and T26 need the second call that E9 adds.

| Question | Ruling |
|---|---|
| What is offered (corrected 2026-11-30; in code since E5b) | Every eligible reveal with `earn_when` and delivery text, from the empty-command projection's `reveal_universe`, as the contract's input table says. The first ruling used the list capped at four: at K2 it drops the phone text and the workstation. E5b fixed it. Never narrowed by the command |
| Handles | `o1`, `o2` in offer order. Never IDs. The handle-to-reveal map travels beside the request, not in what the model reads, and is kept in the piece record |
| Needed things | The reveal's `reach_entity_ids` that the player knows and that are not hidden, by name |
| Trimming | The opportunities section, the two discovery lines and the discovery reply part are sent only when something is offered |
| A handle not offered | Refused at step 8 as `unknown_handle` |
| Still eligible (step 8) | It was offered, and `explain_reveal` passes on the copy. Not membership in the copy's capped list |
| Safety check (step 10) | Runs on a candidate with the requested reveal applied, as today's game does |
| Grant (step 11) | The route realization's own effects, and the package delivery text as the engine's own grounded segment. Published order: "opens" lines, draft prose, delivery, complication |
| Review scope in E5 | Only for a discovery. A change touching a dependency stays `review_not_built` until E7 |
| Any result that means repair, or an unusable review | Until E9: `piece_failure` with a code. A transport error on the review restores the whole line |
| Near miss | A pure choice from state and earlier records. A denial with no repair sent does not count towards spacing; E9 records and sends the hint |
| Second story | Shown on a copy of the lighthouse package with `earn_when` added in the test; no story file is edited |

## E9 rulings

2026-11-30, mine, before and during E9 (why: the contract leaves these open).

| Question | Ruling |
|---|---|
| Which failures get the repair | Steps 4, 5, 7, 8, 10 and 12. `review_not_built` and `warning_not_built` fail at once: a reason would tell the model which thing is a dependency |
| What the repair sends | The first request unchanged, plus the two repair lines, the model's previous reply and `{field, problem}` rows. One fixed sentence per code, with no names |
| Review conflicts | One row per certain conflict, with the cited fact. The reviewer's words are quoted only if they are in the model's own prose: the reviewer sees secret delivery text |
| A denied discovery asked again | Refused at step 8 (`discovery_denied_before`), no review |
| Near miss | After a denial the first two lines always go; the third, and the cue record, only when a visible needed thing is picked |
| Dropped parts | Parts: additions by name, changes by op and thing, commitments, the discovery. "Rejected" means a refusal names the group or that index. `flattened`: some part was not rejected and the repair has no parts |
| Call limit | A call that would be the fifth is not made. One command can use at most four, so earlier pieces' calls come in as `calls_used`, and a spent repair as `repair_used` (both for E8) |
| State value not listed in `can_be` | New code `undeclared_state` |
| Fallback: the visible thing | First visible, known thing from: the offered discoveries' needed things, this scene's exit dependencies, then the needs of this scene's untold clues. Things before people. With none, the goal alone |
| Fallback wording | "That did not work." (call limit: "That part was not done. Type it again."), "Goal: ...", "[Protagonist] can see [thing]." |
| Cases | T06, T12, T13, T25 and T26 pass end to end. T24 waits for E6 (its addition is refused first); T23 and T28 wait for E8 |

## E10b rulings

2026-11-30, mine, before building E10b (why: fun.md §4 leaves these open; some come from the code).

| Question | Ruling |
|---|---|
| An authored beat | A pacing event with text. It fires on this piece if the first pass showed it, or it is due and can play where the player is; next piece if due then |
| The authored nudge | A staged handoff, or the second-stage reminder. The first-stage reminder is not it: it is staged from turn 1 |
| Resolution (no first-pressure turn) | No pressure cue until an authored beat has fired |
| When a cue was sent | On an accepted or failed piece. Not on a clarification, a fixed reply or a restored line (fixed reply: superseded by the [2026-12-04 ruling](#fixed-things-ruling-2026-12-04)) |
| Subject | Least recently used, never the last one; with only the clock, it may repeat. Present, known people with no status |
| Names | As the player knows them: an unidentified person keeps their label |
| Cue wording | "Make one person or the clock act now." plus "This time use [name]." or "This time use the clock." (and "What presses now: ..."). "Show the player one concrete thing here that bears on the goal." plus "That thing is [name]." |
| Closing cue | Chosen and worded, but nothing supplies one until E11 |
| Tentpole | A newly told clue that is an authored incident outcome. It holds back pressure cues only |


## TR2 rulings

2026-11-30, mine, applying [travel.md](travel.md) §3.5.

| Question | Ruling |
|---|---|
| A later scene's place (1A and the park) | The name is not known yet, so the refusal is `name_not_available`, not `place_unreachable`. For a move's destination, the retry gets only "Show one thing the player notices about [thing]." and never repeats the name |
| Who cannot get there | The protagonist if they move or are carried; otherwise the mover, as the player knows them |
| Shut way | "The way to [place] is shut." and the lead line |
| The lead's thing | The goal cue's picker, skipping things goal cues already used in this scene, this line's included. It records no cue. With none, the line is left out |

## Known limits

A wrong but eligible discovery can pass both the draft and the review. A model can leave an invention
out of its lists; only review can notice. Prose can claim what state does not hold. The splitter keeps
some lines whole; such a line is one command, one turn and at most one discovery. A false or missing
`attempt.relocates` changes whether the fixed reply is free. Only Scene 1A and the lighthouse fixture (fixed reply: superseded by the [2026-12-04 ruling](#fixed-things-ruling-2026-12-04))
are in scope.

## Settled

The owner accepted these defaults on 2026-11-28. The pacing bounds and invention caps in
[fun.md](fun.md) are separate: they were adopted on 2026-11-28 after Opus fun reviews
([changes since the freeze](#changes-since-the-freeze)).

| # | Question | Decision |
|---|---|---|
| 1 | One call both reads the command and writes the prose | It receives full custody; distraction is measured. Screen 4 saw it |
| 2 | Four calls per line: two reviewed pieces use all four, and three cannot all be reviewed | Four stays. Pieces that would exceed it do not run, use no turn, and the line counts as failed |
| 3 | Scene change or ending in mid-line | The rest does not run |
| 4 | Commands per line | No limit beyond the call cap |
| 5 | Protection | The [protected list](#protected-list): warns, does not refuse; Michelle first. Written facts are not covered |
| 6 | `status: missing` | Excluded until the dependency check counts it |
| 7 | New kinds and per-piece list sizes | The listed kinds; 4 additions, 6 changes, 2 commitments |
| 8 | Uncertain conflicts, and certain command conflicts with established facts | Uncertain: recorded only. Certain: repaired to a failed or partial attempt, never warned ([fun.md §8](fun.md)) |
| 9 | Which model reviews | The same 70B through the Worker, uncalibrated until measured |

The detour's reply fields are in [E13 rulings](#e13-rulings).

## E11 rulings

2026-12-01, mine, before building E11 (why: [fun.md §5](fun.md) leaves these open).

| Question | Ruling |
|---|---|
| Split | E11a promises stored and reviewed; E11b threads; E11c the open-threads and remembered request parts |
| Where threads live | Story facts, so go back, line restore and save/load return them. Pursuit counts and sent cues come from turn records |
| What opens a thread | A kept (not downgraded) lead or obstacle: the new thing. A promise: its first `about`, with the promiser and a deadline. A relationship: none |
| Plain new things | Only things the model added (kept or downgraded), never authored ones. No thread until pursued: the first fruitless pursuit starts one, with no `opened` event. A piece with a granted discovery is not fruitless. Never when the thing already has a thread, open or ended |
| About the thing | A charged piece whose bound target or accepted change is the thread's thing. For a cued or expired promise, the promiser too. The opening piece does not count |
| Paid off, lead or obstacle | That piece also names or changes the pointed thing; or the pointed discovery is granted; for the goal, any discovery granted or the objective changed |
| Paid off, promise | That piece has an accepted change to the promised thing, or by a promiser other than the player, or a discovery granted. Looking again is a pursuit |
| `closed_empty` | A piece that carried the cue, is accepted, is about the thing, and did not pay it off |
| Deadline | The committing piece's turn after it counts, plus max(W, 5). Pending once the turn index reaches it |
| `lapsed` | Never cued, and the story leaves the scene after the one where it expired (or that one is the last, and the story ends) |
| Ending | A thread still open when the story completes is `dangling` |
| Cue words | The one closing line. The pointed part reads "the goal" for the goal or a discovery, the thing's known name, or "what [promiser] promised". A thing the player may not hear named sends no cue |
| Pending | Open, and either two fruitless pursuits or an expired promise. In view means perceivable by the player character, or the area they stand in; for an expired promise, the promiser in view counts too |
| Which one | Least recently sent first, never sent first of all; a tie goes to the older thread |
| Plain thing, pointed part | "the goal" |
| Off route | A cue whose pointed part would read "the goal" is not sent |
| Open threads | `open_threads`: up to three open leads, obstacles and promises (not plain things), oldest first, with the closing cue's in-view and naming rules. No instruction line. Left out when empty |
| A promise's row | Carries the promise's own words |
| Remembered | `World.remembered`'s pick, on a scene's first turn: while the scene has no charged earlier record. Sent with its one line; left out when a name in it is unknown |
| Remembered, not built | [fun.md §6](fun.md)'s second choice, a past player choice in a ledger the scene reads: no such ledger exists, so a continued harmful act cannot come back this way |
| Resolve order | Pay off, close, then lapse, in the same piece's record; a warned piece applies them only on continue |

## E12 rulings

2026-12-01, mine, before building E12 (why: [fun.md §11](fun.md) needs the engine's own save to return
counters, and nothing outside the tests keeps the turn records).

| Question | Ruling |
|---|---|
| Split | E12a the saved log; E12b the sent-cue fix and the restore cases |
| Where the turn records live | `draft_log` in the game state and its snapshot, left out when empty, so today's saves and the scene-start saves do not change |
| What is kept | Each record without its raw replies, parsed reply and private draft prose (about half its size). The caller still gets the full record |
| When it is written | When a line is published or stops: every record of the line, failed and free stops too. A restored line adds nothing |
| A held warning | The held record is the last entry; continue or go back replaces it. The held snapshots carry no copy of the log |
| The caller's records | `earlier` and `line_index`, when passed, win; when left out they come from the log (the next line number) |
| A cue on a warned piece | Counts as sent only once the player continues (fun.md §4 rule 7): one rule for cue choice and thread history |

## E13 rulings

**Confirmed 2026-12-01:** the owner considered offering a way on after the planned story is lost, then [chose play with no set goal](../new-game-plan/e14-finish.md#decision-play-on-with-no-goal), because the player was warned.

2026-12-01, written before any E13 code. Designed by one Opus fun designer (the owner's choice);
checked by me against the code. The aim is a move the engine can check, so it never judges prose.

### Reply field

```json
"detour": {"thing": "Kristin", "to": "new1", "at_risk": "new2"}
```

- Offered only on a typed line's **last** piece, while off route, with no detour yet, no held warning,
  and fewer than three earlier offers in the saved turn records. Not offered: the key is
  `unknown_field`, and the request and reply format are byte-for-byte as before.
- Offered: the key may be left out or be `null`; both mean no detour, never a repair. Neither is
  mentioned to the model. Whether it was offered is read from the request that was sent, so a reply
  and its repair are judged alike.
- All three are required strings, 1 to 80 characters, no other keys. Each binds by name (known,
  unique) or by an accepted `ref` of this reply. `thing` is who or what must arrive; `to` is where;
  `at_risk` is the one thing lost if time runs out.
- A bad detour never fails or repairs the reply: it is dropped and recorded, the piece commits, and a
  later line offers again.

| Drop code | When |
|---|---|
| `detour_bad_format` | not that shape |
| `detour_name_not_available` | a name does not bind |
| `detour_cannot_move` | `thing` is an area, or is fixed |
| `detour_bad_place` | `to` is not a reachable place, a person here or a thing in view; or the world would refuse to move `thing` there (tried on a copy), so the aim could never be met |
| `detour_already_met` | `to` already contains `thing` |
| `detour_needed` | `thing` (other than the player character) or `at_risk` is needed by an authored transition still reachable from here, or by an untold clue |
| `detour_bad_risk` | `at_risk` is a person, group or area, is protected, is already destroyed, or holds a person or a protected or needed thing |
| `detour_warned` | the offering piece was held with a warning |

### Life cycle

| Question | Ruling |
|---|---|
| Start | On the offering piece's commit, still off route. Deadline: its turn after it counts, plus the phase's stall window W |
| End checks | After every charged piece after the opening one, in order: **won** (`to` contains `thing`), **left** (the scene changed), **out of time** (turn index at the deadline: `at_risk` is set destroyed; if it is by then needed or fails the `detour_bad_risk` test, or the world refuses, nothing changes) |
| Return | While off route, after every charged piece except the one that left the route: if an authored route to an ending exists again, `off_route` is retracted, an active detour ends `returned`, and the scene goal comes back |
| After it | One detour only. Then play goes on with no set goal |
| Goal off | Off route with no active detour. This, not `off_route` alone, stops the stall count, the goal cue and goal-pointed cues. The outline goal then reads "None now. The planned story can no longer finish." and the fallback line has no "Goal:" sentence |
| During it | The outline goal and pressure are the detour's. The goal cue names `thing`, then `to`, then `at_risk`, whichever is first known and in view. Other pacing is unchanged |
| Progress | The start, won and returned turns set `objective_changed` |
| Storage | Story facts on subject `d1`: `detour_status` (active, won, out_of_time, returned, left), `detour_thing`, `detour_to`, `detour_at_risk`, `detour_deadline`, `detour_scene` |
| Record | New field `detour: {id, event: offered, refused, started, won, left, out_of_time or returned; code}`. While active, `branch_id` is `d1` |
| Warning record | The warning record has no objective field because a detour opens on a later line |
| "Can no longer finish" | Said once, when the story first leaves its route, and the `off_route` fact is in that record's added facts |

No review, no extra model call, no model-written goal text: the engine writes every sentence from
names.

### Exact text

Instruction lines, sent only with the offer (the offering piece and its repair):

> Give [protagonist] one new aim that can be done here in a few turns.
> Put it in the detour field.
> Show in the prose why it matters now.

Reply-format part, sent only with the offer:

```json
"detour": {"required": ["thing", "to", "at_risk"],
 "thing": "The name or ref of who or what must get somewhere. Use [protagonist] for a place to reach.",
 "to": "The name or ref of the place, person or thing it must reach.",
 "at_risk": "The name or ref of one thing that is lost if time runs out. Not a person."}
```

Outline while active (no instruction line):

| Field | Text |
|---|---|
| goal | "[P] must reach [to]." when `thing` is the player character; "[P] must get hold of [thing]." when `to` is the player character; otherwise "[P] must get [thing] to [to]." |
| pressure | "If time runs out, [at_risk] will be gone for good. Turns left: [n]." |

Player sentences, added to the turn's published text:

| When | Text |
|---|---|
| Start | "[goal without its full stop] before time runs out. If not, [at_risk] will be gone for good." |
| Won | "[P] made it in time." |
| Out of time | "Time runs out. [P] has lost [at_risk] for good." (any number of things). If nothing was destroyed: "Time runs out." |
| Returned | "The story as planned can go on again." |
| After won, out of time or left, still off route | "The story as planned still cannot finish. [P] can keep going, with no set goal." |

Cut: goals about state or condition, early loss by play, a model-chosen clock, model-written goal
text. All new lines are untested on a model.

Tasks: E13a offer, field, checks, start, and the goal-off outline and fallback; E13b the end checks,
return, and pacing during a detour. The ladder's other half, entering and leaving a created place,
is already proven by `test_a_new_place_is_connected_and_reachable`.

