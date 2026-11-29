# Test cleanup, speed and travel findings

Part of [the new game plan](../new-game-plan.md).

**Test cleanup (owner asked, 2026-11-29; not started).** 5,928 tests are collected, against 2,423 after the [consolidation](../test-suite-consolidation-plan.md)'s first batch (2026-10-23). By what their files import: 400 test the new turn; 1,892 are in files that import a module to be removed at cut-over (an import does not show that they test only it); about 1,300 test factory, build scripts, the bench, or no project module. 62 files naming `scripts/ringer` hold 499 tests. Nothing here is verified as safe to delete.

**Travel (designed 2026-11-29 by Opus; owner answers settled; steps not approved; update not yet reviewed; [travel.md](../outcome-prototype/travel.md)).** The open feel and smooth scene changes come from narrated moves and authored bridge and entry text, not routes. Travel is a `move` to any place in the scene's ground or through an open route, with `World.move`; companions follow, and walking up to something is not a move. A try at a later scene's place gets an in-story answer with a lead. The 3B and 3C exits get locked routes gated by `evacuation_route_open`, added at cut-over. A character may leave where the player cannot follow. Each reported defect has a cause, a fix or stated limit, and an owning step. Steps: TW beside round 27, TC, TB, TR1 after round 28, TS, TB-s and TT, TR2 after E9 and E10b, TR3 in step 3; all before M1. Guess: 0.54 to 1.01 million Codex tokens, which fits with the rest of step 2 only at face value.


**Owner, 2026-11-29: "yes to decisions 1 and 2 also".** (1) List the finished experiments for approval, earlier plans included; a Ringer worker then deletes only what is approved: [candidates](../test-cleanup-candidates.md), **not yet approved**. (2) Round 27 may go past the E3 stop. Travel: the owner asked for an Opus design that keeps today's open-world feel and the smooth flow between scenes (in progress).

**Slow tests, measured 2026-11-29 (owner asked; trials only, no file changed).** Full suite today 326 s (16 threads). 519 tests of 1 s or more hold 80% of summed test time.

| Trial | Result |
|---|---|
| Story reader (`story_source/reader.py`) on `yaml.CSafeLoader` (installed) instead of the pure-Python loader | full suite **208 s**, 5902 passed, 26 skipped. Same output on the valid story; on 9 broken files, 6 differ in message wording (the examples show the same line and column) |
| Same, plus skipping the real carry matrix, which three `free_gates` tests run by omitting `"carry_matrix": False` | full suite **200 s**; that file alone 68 s to 18 s |
| Cache `World` name matching | 20 s to 17 s on the audit tests: not worth it alone |

Largest left (untried): the prompt-snapshot round trip, 74 s under the full run (18 capture subprocesses); the CLI beat-position test over every scene, 47 s; `audit_budget` determinism, 24 s. **Neither fix is built or approved.**

**Two gaps the travel design reported, both confirmed by an offline probe (2026-11-29).** (1) Sub-areas of the player's own area do not bind (for example the holding block from the detention level), while the area above does. It follows the "known to the player" rule I chose for E2, so the rule has the gap; travel (TR1) needs it closed. (2) A recorded companion follows the player into the truck's only seat, leaving both in it: a `World` defect for travel's `World` step (TW). Neither step is approved. The cause of about 100 s of full-run wall time beyond evenly shared test time is unknown; collection takes about 6 s.
