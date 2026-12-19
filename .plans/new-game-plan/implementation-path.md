# Bounded implementation path

Part of [the new game plan](../new-game-plan.md).

## 6. Bounded implementation path

No more reword-and-screen loops on the abandoned draft. Use one isolated experiment, with the existing current path retained as control.

### Test first: prove each small piece before building on it

Owner requirement (2026-11-28). Every new or revised feature, fun mechanisms included, is proven alone by a test that was **first seen to fail for the stated reason**, run with no network or model, with fake replies or records. Refusal tests also show that nothing changed. **Nothing is built on a piece until it passes**; a failing piece stops the work above it rather than being patched from higher up. Rules, rungs and gaps: [tdd.md](../outcome-prototype/tdd.md).

| Layer | Proves | Examples |
| --- | --- | --- |
| World (W1–W10, in `packages/worldkeeper`) | the world operations the new path relies on | shared names, hidden parents, reach, fixed inventions, connections, round trip, unavailability, the remembered-detail query |
| Engine (E0–E15, fake replies) | each turn behaviour, then their combinations | turn record, parsing, one-command transaction, discovery and near miss, inventions, warnings, compound lines, repair and fallback, pacing, threads, state restore, scorer, judge packet (the detour step E13 was retired 2026-12-12) |
| Live model (M1–M6, billed, **not approved**) | what fake replies cannot: that the model writes such replies | reply shape, attempted effect, declared additions, discovery choice, review, fun cues |

Offline probes on 2026-11-28 show why this comes first. `World` accepts a name two things share, a creation inside a hidden container, and a move from another area into the player's hands. A thing destroyed through `World.set_status` raises **no** dependency warning, because the check reads other records. New areas cannot be connected. Today's engine does not rely on these; the new path would.

The scorer is proven on spoiled results first: it must fail each one for the stated reason before it is trusted to pass anything.

| Order | Concrete work | May start when | Boundary and stop condition |
| --- | --- | --- | --- |
| 1. Freeze the contract offline | [Contract](../outcome-prototype/contract.md), [evaluation](../outcome-prototype/evaluation.md) and [transaction examples](../outcome-prototype/transactions/README.md): written. Then answer the contract's open questions. Freeze the fun bounds and caps (proposed). | now (documents only) | No code in this step. No story-specific command rules. |
| 1b. First code | E0, E1 and the scorer's first bad examples, test first, through Ringer. | the contract is frozen, and the build is approved (**approved 2026-11-28**) | Do not build past these until the examples and full-path scorer agree. Agreement is needed on the terms the scorer covers; **shown for its first six cases** ([first slice](first-slice-proof.md)). |
| 2. Implement the mechanical bridge | A new draft-turn provider/validator in `storygame/runtime/`; adapt to World through `runtime/world_model.py`. W1–W4 and W9; E2–E5, E9, E10. | step 1b is proven | Replay captured replies through it. It must reject the wrong shapes without silently salvaging their clues. Names and graph validation do not depend on LLM judges. |
| 3. Add persistent creativity | First RF (rebuild the retry code) and E2b (names bind), then one new thing, and one new NPC end to end (the bounded detour was retired 2026-12-12), with revisits, save/load and a changed objective. W5–W8, W10, S1 (the protected list), SD (missing discovery data); E6–E8, TR3, E11–E12 ([order](step3-order-and-specs.md)). Store commitments as facts; project them by explicit entity and scene links. | E3 is proven | No new searchable prose memory authority, arbitrary executable rules, or broad story rewrite. If minimal persistence requires a large new subsystem, stop and rescope. |
| 4. Wire one model proposal and bounded review | Replace the draft interpreter; retire lexical matching, command rewriting and post-prose capture from this isolated path. Then M1–M6, each alone with its own pass rule. | E0–E14 are proven; the owner approves the billed proofs | Any added player-verb or story-word exception fails the experiment. Review must not override World or independently mutate facts. A failed proof stops what depends on it. |
| 5. Evaluate once | The corrected full-path protocol below, including complete responses and subsequent turns, with the frozen judge packet (E15), the owner's 30 labels and the judge agreement check, and creativity journeys with a near miss, an invented lead and a promise (the detour journey was dropped when the detour was retired, 2026-12-12). | every rung and model proof is green | One correction total; then stop on any failed adoption gate. No migration from isolated screen scores. |
| Migration | First TS: lock the 3B and 3C exits ([plan](step3-order-and-specs.md#later-ts-before-players-move-over)). Then whole-game blind playthroughs with the fun-requirements item 6 reading. | a separate approval | Outside the $4 ceiling. |

**Fun is built in the same steps, not after them.** The turn record, pacing counters, repair diff and fallback come with step 2. Invention roles, threads, promises, caps, the remembered detail and warning tiers come with step 3. The fun instruction lines are in every draft and repair path from step 4.

On 2026-11-28 the owner raised the two-build limit, which this ladder does not fit, and approved step 1b. It waits for the contract to be frozen. Billed ceilings are unchanged.

Existing precedents checked: `World.create`/`set_axis`, single-reply capture and placement-by-kind in the grounding guides, dependency warnings in runtime validation, atomic candidate facts, authored reveal delivery and the recorded archive-door failure. They support the mechanical foundation. None establishes reliable semantic clue qualification, safe unrestricted invention or enjoyable generated branches. Those remain explicit hypotheses.
