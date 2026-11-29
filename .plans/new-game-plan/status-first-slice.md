# Status through the first slice

Part of [the new game plan](../new-game-plan.md).

Status (2026-11-28): the contract is frozen. Step 1b is **done**, and the World rungs of step 2 are proven (see [Resume here](../new-game-plan.md#resume-here)). Of the new code, today's game uses only the shared unavailability query and the wider snapshot import. This document authorizes no story edits, deployment or billed run, and no build beyond what the owner has approved. The latest user direction supersedes the earlier prototype restriction that the narrator creates nothing. This file supersedes its own earlier recommendation to build the six-operation interpreter unchanged. The companion [contract](../outcome-prototype/contract.md), [evaluation](../outcome-prototype/evaluation.md) and [test-first ladder](../outcome-prototype/tdd.md) were reconciled with this design on 2026-11-28.

## Status table

**Resumed on 2026-11-29: E3 is done except task 3b, whose `World` part is done (rounds 26 and 26b; round 27 is next, [progress](e3-rounds-22-26.md#e3-resumed-2026-11-29)).** Before that, **stopped at my own E3 spending stop (2026-11-29).** Since resuming: P1 and P2 are in today's game (local commits), the missing turn-record tests exist, `World.move` keeps shut what surrounds the mover, and the scorer reads world state ([built since resuming](rounds-15-18.md#built-since-resuming)). **Of E3 only the first of three tasks is done: no new engine code runs yet.** About 313k of the 1.6 million is left. Nothing was pushed then; the branch was pushed on 2026-11-29, unmerged. The owner then set the cap to 2.5 million and step 2 continued ([decision](e3-stop.md#after-the-e3-stop-owner-2026-11-29)); it is **now 3 million, with about 1.109 million left**. **To resume, start at "Paused after round 29" in [E3 resumed](e3-rounds-22-26.md#e3-resumed-2026-11-29).** The table below predates this session.

| Item | State |
|---|---|
| Fun design, contract, evaluation, test-first ladder, 32 examples, 16 spoiled results, 6 old-format replies | written; contract **frozen** |
| Protected list (warns before harm by the player character; Josephine first) | designed; **not built**, and not yet in the story |
| E1 reply parsing | **proven**, every must-not rule tested since round 10: `storygame/runtime/draft_reply.py` |
| E0 turn record | **proven**: the seven kinds of nested entry are named fields that refuse unknown keys and position-only forms |
| E14 scorer, first slice | **proven**: `factory/draft_scorer.py`, seven spoiled results. E14 as a whole is complete only after E12 |
| W1, W2, W3, W4, W9 World rungs, and the part of W8 that W4 needs | **proven**, with every must-not rule tested ([build record](world-rung-build.md#world-rung-build)) |
| E2 name binding | **proven** at the binder level: `storygame/runtime/draft_names.py`, with `World.matching_ids` and `World.perceivable_ids`. T04 and T05 pass end to end only with E3, E6 and E9 |
| E10a pacing counters | **proven**: `storygame/runtime/draft_pacing.py`; the turn record gained bound targets, accepted commitments, objective change and each change's earlier value |
| E10b cue choice, and everything else in the ladder | not started |
