# World-rung build

Part of [the new game plan](../new-game-plan.md).

### World-rung build

Approved on 2026-11-28 and started on the owner's word the same day. W3 followed once the owner settled its reach rule.

| Piece | What exists |
|---|---|
| W1 | `World.create(..., player_turn=True)` refuses a name that matches any entity, shared names included. **Limited to player turns**, as approved: today's narrated capture calls `create` whenever `resolve` finds nothing, which includes shared names, so refusing everywhere would change what it records. The default is unchanged |
| W2 | The same flag refuses a hidden place, or one inside something hidden. `World.stays_shut_away(parent, before, under=...)` is the two-state check: shut away before **and** after, even by a different container. E3 calls it |
| W3 | `World.can_reach(actor, target)`: only a character acts; held, or in the exact same area; nothing hidden or missing; the containers shutting in both must match, apart from a container the actor is inside. One refusal reason, "that is out of reach". It writes nothing and `move` is unchanged |
| W4 | `create(..., fixed=True)` writes the mark `World` already enforced |
| W8, part | `import_state` accepts a created entity whose kind and name are in the same snapshot |
| W9 | `World.unavailable_ids(poles)` counts status, `destroyed` and `incapacitated` facts, and declared poles; `missing` is not counted. `validation.unavailable_entity_ids` calls it, and destroying the card and the phone with `set_status` now names the memory card |

**Proof.** The first task failed both attempts: first, the player-turn name check still consulted a custom resolver; then its tests did not check that `missing` is not counted. Its saved failing run also did not count. All 7 `World` tests in it failed on a broken test setup (`SchemaError`), and my check let that through. I ran the final tests against do-nothing stand-ins instead: 8 fail on assertions about W1, W2, W4, W8 and W9. Tests for what must **not** happen pass on do-nothing stand-ins. The first record credited them to 13 planted faults, but those only showed that some test failed; the per-rule check below found rules with no test. My review found a regression my cases had missed: a snapshot with a non-text subject or kind crashed `import_state` where it was refused before. The follow-up task fixed it test first and passed on attempt 1: its 4 import tests were run before the fix and failed on that crash, a true test-first run. The full suite passed (5611 passed, 26 skipped), with Worldkeeper's 168 tests run separately; ruff, the story format check and the entry-snapshot check are clean.

**Builds** (Codex `gpt-5.6-luna`, no Workers AI calls): 135k tokens in about 9 minutes, then 57k in about 4 minutes: 192k, inside the 200 to 400k estimate. Manifests: `scripts/ringer/draft-turn/` rounds 5 and 6. Patch, notes and the verified failing run: `~/dev/ringer-work/draft-turn-bridge/out/world/`. The first worker twice tried to index the repository with a code-index tool from its own Codex setup; Codex's approval check refused both calls.

**Must-not tests and W3** (after the owner's condition). I wrote one stand-in per must-not rule for W1, W2, W4, W8 and W9, each breaking only that rule, and ran the existing tests against them: **12 of 44 rules had no test that failed**. One task added the missing tests, with no source change; all 44 now have a test that fails on its assertion. W3 was built with two-sided failing runs (a stand-in that allows everything and one that refuses everything), and the check also ran one stand-in per must-not rule. It passed, but my review found a hole that its tests and my cases both missed: someone shut in a closed container inside another closed container could reach the outer one. It also had two refusals with no test (a non-character acting, and two unplaced things). A follow-up fixed the hole test first, added the three tests, and a comparison over 24,000 random reach questions now agrees with the rules. The checks for these three tasks read why each test failed. The final tree passes the full suite (5612 passed, 26 skipped), the 211 Worldkeeper tests with the command CI now runs, ruff and both story checks. **CI itself is unverified until a push.**

**Builds for this part:** must-not tests with the CI step, runbook line and T01 term, 68k tokens, about 5 minutes; W3, 75k, about 5 minutes (run in parallel); the W3 fix, 43k, about 3 minutes; all passed on attempt 1. With the first two tasks, the whole World build used **378k** tokens, inside the 200 to 400k estimate. Manifests: rounds 7 and 8. Stand-ins, proof tables and checks: `~/dev/ringer-work/draft-turn-bridge/grader/` and `out/`.

**For E3 to handle:** `can_reach` lets only a character act, so a change made `by` a group is refused. It refuses any area but the actor's own: travel goes through the existing traversal code. It judges the state it is given, so a draft must open a drawer before taking from it.

**Known and left alone** (changing them changes today's game): `is_visible` ignores a hidden parent, so a thing inside a hidden container is visible (W2 stops a player turn from creating one). `takeable_items` and `fixed_visible_items` read only the declared fixed flag, so **E4 needs a query that also reads a created thing's mark**. The mark is stored in two shapes: `create` writes it as the fact's value, incidental props as its object. Both read as fixed today, and E4's query must accept either.
