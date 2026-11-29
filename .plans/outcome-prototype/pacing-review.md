# Opus fun review of the pacing limits

Received 2026-11-28, during the pause. The owner required this review before the limits change.
**Checked and adopted 2026-11-28**, with the changes in [the follow-up](#follow-up-and-adoption).
[fun.md](fun.md) is the current rule; the text below the follow-up is the first review as received.

## Follow-up and adoption

**Checked, and true:** the splitter turns the 84 Stage 7 lines into 114 pieces (29 split; 3A 10 to 17,
3C 12 to 19); the stuck-turn pattern; 14 of 15 turns in 2B following the invented keycard reader; the
3B vent shaft carried into 3C; first authored beats in 1A, 2C, 3A and 3B; `turns.nudge` 8 to 14; no
scene authors `wants`, `feeling` or `tentpole`; no handoff is staged in resolution; the authored nudge
fires on turns since entry; 3B's entry text carries pressure; five scenes author an incident.

**False:** "F=3 would put the engine's cue right before the authored beat in three of the five
scenes". There are **four** rising-action scenes, with first beats at turns 4, 5, 3 and 5.

A second Opus review (read-only) ruled on the departures:

| Point | Ruling |
|---|---|
| Rising-action F | **Keep 3.** At 4, with the review's own suppression rules, the engine's first cue would never fire in any rising-action scene. A suppressed first cue waits; an authored beat cancels it |
| Finding 6, "stall ≥ W and turns ≥ `turns.nudge`" | **Drop it, and the old "nudge at W" step.** The extra trigger could never fire before the turn trigger had. W has no action of its own |
| Promise deadline against threads that cross scenes | **The deadline crosses the scene change.** "Never past the scene's end" is deleted; an untriggered promise is `lapsed` at the end of the next scene |
| Finding 10, cue "on the next piece about that entity" | **Cannot be built as written:** what a piece is about arrives in the reply. Send it, worded "if this action concerns [entity]", when the entity is present, visible or carried; it stays pending until `attempt.about` names it |

Everything else below is adopted as written. Nothing here is measured in play.

## Third review: three gaps and one block (2026-11-28)

Found while preparing the counters; ruled by a read-only Opus review before building. No Q, W, F or cap
changed. The current wording is in [fun.md](fun.md) §4, §5, §11 and §12. Nothing is measured in play.

| Gap | Ruling |
|---|---|
| An ignored pressure cue (or a clock cue, which records nothing) | A **cue timer** separate from the quiet count: the piece carrying the cue resets it like an event. The measured quiet count is never reset by a cue. A clock cue is never a pressure event |
| Turns that charge nothing | The quiet count and cue timer move only on **charged** turns. A fallback or a go-back changes neither (the stall count still adds one for a fallback, on purpose). A continued warning is an ordinary turn |
| A goal cue that loses or is suppressed | It stays due. The next one is due W−2 stalled lines after each actual send. Progress does not clear the things already used in the scene |
| A pending closing cue about a carried thing would win every line forever (blocking) | It takes turns: after a closing cue, a due goal or pressure cue goes first. It is cleared only by a piece that carried it and is about the thing. Two pending ones go least-recently-sent first. A promise cue is the same |

Also ruled: every cue is tested just before the line's last piece (quiet count and cue timer at that
piece, stall count from line start); the per-scene counters reset at scene entry and threads do not; "a
beat due next turn" means its turn number is the next piece and its `when` holds now; the tentpole rest
is two charged pieces and a due cue waits; off route the pressure cue keeps running; the authored nudge
is not a pressure event (read from the engine code, not run). **Unproven:** that the model leaves a
conditional closing cue alone when the action is about something else. It belongs in fun.md §13's
model proof.

## The first review, as received

**Reviewer's verdict:** every number can stay except two climax values and the rising-action first
pressure. The bigger risks are in the wording and order of the rules.

**Reviewer's evidence level:** the Stage 7 records lack `pressure_event`, `committed_facts` and
`npc_move`, so quiet stretches cannot be measured from them. Every Q is judgment, checked against
authored beat spacing. Hard evidence: the splitter run on the 84 Stage 7 commands (no model call),
authored beat turns in `scenes/*.yaml`, and the 2B and 3B records.

## Phase table

| Phase | Q | W | First pressure (F) | New usable places per scene |
|---|---|---|---|---|
| exposition | 4 (keep) | 6 (keep) | 4 (keep) | 1 |
| rising_action | 3 (keep) | 5 (keep) | **4** (was 3) | 1 |
| crisis | 2 (keep) | 4 (keep) | 2 (keep) | 1 |
| climax | 2 (keep) | **4** (was 3) | **2** (was 1) | **0** (was 1; weak evidence) |
| resolution | 4 (keep) | 5 (keep) | none (keep) | 1 |

- **Exposition:** 1A's beats are at turns 3, 6, 7, 8 and 10 to 13; Q and W do not crowd them.
- **Rising F=4:** first authored pressure is at 1B turn 4, 1C 5, 2A 3 and 2B 5. F=3 would put the
  engine's cue right before the authored beat in three of the five scenes.
- **Crisis:** Q=2 alternates pressure and quiet. 3A has no authored beat until turn 8. Keep only with
  cue rotation (finding 4).
- **Climax W=4:** with W=3 the goal cue comes after one stalled piece, on the same turn as the
  pressure cue. W−2 should be at least 2 in every phase.
- **Climax F=2:** 3B's entry text already carries the pressure.
- **Resolution:** the 3C stalls were never two in a row, and were legitimate turns. The engine stages
  no handoff in resolution, so the nudge is the last rung there.

## Other numbers

| Limit | Recommendation |
|---|---|
| New named people per scene | 2 (keep) |
| Fruitless pursuits before the closing cue | 2 (keep) |
| Promise deadline | **max(W, 5) turns, never past the scene's end** (was W) |
| Near-miss hint spacing | one per opportunity per **3 typed lines** (was 3 turns) |
| Tentpole rest | 2 turns (keep); **incident reveals count as tentpoles by default** |
| Authored-beat lookahead for the pressure cue | **1 turn** (was this turn only) |
| Goal cue repeats | **every further W−2 stalled lines, a different visible thing each time** (new) |

## Findings, most important first

1. **Compound lines inflate the stall count and put cues inside the player's chain** (evidence). The
   splitter turned 84 typed lines into 114 pieces; 29 lines split; 3A went from 10 to 17, 3C from 12 to
   19. In "Go to the bench. / Examine it." the second piece counts as stalled. In crisis, two such lines
   draw a goal cue. **Change:** the stall count advances at most once per typed line, and a line is
   progress if any piece is. Cues are chosen at the start of the line and sent with its last piece; if
   that piece does not run, re-choose on the next line. Quiet count and authored beats stay per piece.
2. **The progress definition lets the archive-door pattern count as progress.**
   - (a) Changes to authored things include putting authored credentials into an invented reader,
     walking back and forth, and opening and closing a drawer. Count a change only when every entity it
     names existed before play, destination included, and only the first time that entity, field and
     value is reached in the scene. A return to an earlier value never counts.
   - (b) A thread `closed_empty` counts, which allows an endless invent, pursue, close loop. Only a
     thread **paid off** should count.
   - (c) An authored character's commitment about an invented thing counts. Count it only if it names
     a pre-play entity or the objective.
   - (d) `npc_move` by any actor resets the quiet count. Only pre-play actors should.
   - (e) "About" must mean the piece's bound target, never a mention in the prose.
3. **Inventions cross scene boundaries** (evidence). The keycard door was invented in 2A turn 7 and
   repeated in 2B's opening; 14 of 15 turns in 2B followed it. A vent shaft invented in 3B turn 8 was
   chased in 3C. Per-scene caps would stop neither. **Change:** thread state, with pursuit counts,
   survives the scene change. No new usable place in the climax (weak evidence).
4. **Pressure cues will repeat.** No scene has `wants`, `feeling` or `tentpole`, so each cue falls
   back to one `pressure` line, and the tentpole rest never applies. **Change:** rotate the subject among
   present pre-play characters and the clock, never the same twice in a row; treat incident reveals as
   tentpoles.
5. **Cues and nudges have no order and pile up.** **Change:** at most one engine cue per piece, with
   priority closing, goal, pressure; the loser waits. No cue on a piece where an authored beat or nudge
   fires. No pressure cue when an authored beat is due next turn.
6. **"Nudge at stall W" overrides authored timing or never fires.** The engine fires it at
   `turns.nudge` (8 to 14 turns after entry). Crisis W=4 would fire at turn 4 in 2C, before the beats at
   5 and 6. **Change:** nudge when stall ≥ W **and** turns since entry ≥ `turns.nudge`.
7. **The goal cue fires once and goes quiet.** **Change:** repeat every further W−2 stalled lines with
   a different visible thing; skip it when no unused thing linked to an opportunity or the objective is
   visible. A stall-driven early handoff is **not** recommended. Whether the model follows cues is
   unproven.
8. **First pressure has no engine action.** The quiet count starts at the first pressure event, and in
   3A and 3B that is turn 8 or 9. **Change:** before it, the pressure cue is due on turn F (subject to
   the lookahead); after it, at quiet Q−1.
9. **Some legitimate turns count as stalled:** follow-up questions that earn nothing, escort or chase
   turns, hiding or waiting for an approaching threat, resolution's closing turns. With findings 1 and
   the W−2 floor they reach at most a gentle goal cue. Accepted; no word-matching test.
10. **Promises, near misses, caps** (judgment, except the two-pursuit rule, which 2B supports). A
    deadline of W forces near-immediate payoff in crisis. Measure near-miss spacing in typed lines and
    never hint the same thing twice running. Keep the people and place caps, but watch `flattened`: a
    cap repair uses the line's only repair. Send the closing cue on the next piece **about that
    entity**, not on whatever comes next.

## Rule changes that need more than a table of numbers per phase

Q, W, F and the place cap can be table columns. The promise floor, near-miss spacing, tentpole rest and
lookahead can be constants. These need differently shaped code:

1. Stall per typed line; quiet and beats per piece; cues chosen at line start, sent with the last piece.
2. Progress needs the scene's history of entity, field and value changes, each fact's origin, pre-play
   actors only for `npc_move`, and paid-off told apart from `closed_empty`.
3. Reading the authored beat schedule for the lookahead and the no-cue-on-a-beat rule.
4. One cue per piece with a priority list.
5. The nudge reads both stall ≥ W and `turns.nudge`.
6. Two counters for pressure: turn F before the first, quiet Q−1 after.
7. Checkpointed cue history: subject rotation, things a goal cue used, goal-cue repeats.
8. Thread state survives scene change; incident reveals are default tentpoles.
9. A closing cue waits for the next piece about the thread's entity.
