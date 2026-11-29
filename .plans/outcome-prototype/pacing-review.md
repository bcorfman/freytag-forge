# Opus fun review of the pacing limits

Received 2026-11-28, during the pause. The owner required this review before the limits change.
**Nothing here is adopted yet:** [fun.md](fun.md) and the [contract](contract.md) are unchanged. Its
claims about play records, authored beat turns and engine code have **not been checked** by the session
that asked for it. Check each one before relying on it.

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
