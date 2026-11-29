# Fun in every turn: mechanisms

Part of [the new game plan](../new-game-plan.md).

## 5. Fun is built into every turn

Detail: [fun.md](../outcome-prototype/fun.md). Fun is **not a gate taken after the build** (owner, 2026-11-28). It is part of how each turn is made: inputs the engine gives the draft, rules the engine applies, and values the turn record keeps. The measures only check that those parts work.

**What fun means.** The owner's definition: Freytag pacing, quality characters, continuity in and between scenes, plus delight (a detail, twist or payoff a player would repeat to a friend). For this redesign that means every turn answers the attempt, shows a consequence and leaves a next move; pressure and release follow the scene's phase; people want things, act and know only what they learned; and what the player makes comes back and matters. The record shows what kills it: 30 of 84 stuck turns in the Stage 7 raw run, 14 of them in 2B chasing an invented keycard door, a companion promising to find what did not exist, repeated clue text, and near misses that were all granted or answered with nothing.

**How the design produces it.** The engine carries the fun and the model only writes it: no fun feature adds a model call directly (cued promises can raise the review rate, so the forecast counts it), and the reply gains only two addition fields (`role`, `points_to`) and one review field (`caused_by`). Signals come from facts and turn records, never from words. Story fields such as a scene `feeling`, what present people `want`, and `tentpole` beats are optional; when missing, their lines are left out.

| Mechanism | What the engine does |
|---|---|
| Phase pacing | Counts quiet turns and stalled turns. Bounds by `freytag_phase` (exposition quiet ≤4, climax ≤2; fun.md §4). At one turn short of the bound it adds a pressure cue naming a present person or the clock; on stalled lines it adds a repeating goal cue. The authored nudge and handoff keep their own timing. Never auto-awards a reveal. |
| Playable inventions | Roles and threads (section 3). A thread pursued twice without result gets a closing cue: pay off or plainly hold nothing more. Threads cross scene changes. Promises must name a thing and are due after the longer of one stall window and five turns. Per scene: at most two new named people and one new usable place (none in the climax). Fun state is derived from committed records or stored as checkpointed facts, so go-back, rollback and save/load restore it exactly. |
| Remembering | At scene entry, one earlier player-made fact or invention linked by entity to the scene is offered to the draft. |
| Near misses | A denied discovery gets a spaced, engine-chosen hint (section 3). |
| Repair without flattening | **One repair per typed line**, shared across format, mechanics and semantic issues; no cascaded judges. The repair keeps every part not listed as a problem. The engine records what it dropped; a repair that keeps only the answer is recorded as flattened. |
| Fallback | If repair fails, keep the committed state and show a short line, the current goal and one relevant visible thing. Counted as a failure, never as a safe turn. No turn is charged for an infrastructure failure. |
| Warnings | Only the two deterministic checks prompt the player: a route threat, or the player character harming a listed person or thing. Review never does (section 4). |

Do not turn a harmless observation into a refusal because the model supplied an unneeded state change; repair it. Authors still supply intelligible leads and alternative routes. A deliberately chosen detour is not a stall; the record keeps the current objective.
