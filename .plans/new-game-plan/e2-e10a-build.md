# E2 and E10a build

Part of [the new game plan](../new-game-plan.md).

### E2 and E10a build

| Rounds | What happened | Codex tokens |
|---|---|---|
| 11, E2 | Failed. **A real bug the hidden cases caught:** authored things outside four of the story's lists counted as made during play, so the stapler in the closed drawer was "known". Six rules also had no test | 202k |
| 12, E10a | Failed. The code was right. An old hidden check I reused still expected the old record fields (my fault), and 11 of 60 rules had no test | 146k |
| 13 | E10a tests **passed** first time. E2: bug fixed, test first; three rules still uncaught, **all from my faults** (a stand-in too narrow; the spec offered `set_status`, which unplaces a thing, so such a test cannot see the rule) | 24k + 130k |
| 14, two E2 tests | Ringer recorded **failed**: 41 of 42, the one miss a second bug in my stand-in. Corrected, the full check passed on the worker's unchanged files, and my cases still catch all 42 | 66k |

Proof: 42 name rules and 60 counting rules, each with a worker test that fails on its assertion when the rule is switched off; hidden cases pass. Full suite 5812 passed, 26 skipped; Worldkeeper 240; ruff and both story gates clean. Manifests: rounds 11 to 14 (all Luna). Patches, notes and checks: `~/dev/ringer-work/draft-turn-bridge/out/`, `grader/e2/`, `grader/e10a/`.

**Choices made in E2** (mine, within step 2; for the owner's awareness). "Known to the player" is: what the protagonist can see or holds; their area, the areas above it and connected places; whatever told, player-visible knowledge names; and things created during play. Nothing hidden, or below anything hidden, ever binds. An unnamed person ("the man watching Kristin") binds only by that label until named.

**Gap (E0):** the fields E10a added to the turn record do not all have must-not repository tests ([ladder](../outcome-prototype/tdd.md)). A small test task, about 25k tokens, would close it; approved with the budget, not started.

**For E3 to handle:**
- Set `progress` and `progress_kind` from `progress_kind()`, and `npc_move` and `npc_move_actor` from `npc_move_actor()`: the stall and quiet counts read the stored values, so any other source would drift.
- Scoped aliases (such as "photograph" for the lake photograph) are not World name forms, so they do not bind. The request must show exact names; measure how often a shortened name costs the repair.
- **A leak in the step order.** Clarification (step 5) and the fixed check (step 6) run before names are bound (step 7), so a `clarify` naming the hidden card would be published in the engine's question. E3 needs a rule for each reply field's unbindable name, as a dated contract note: at least `clarify` (repair, never published), `attempt.about` and `relocates` (ignored), changes, parents and commitments (repair), `points_to` (downgrade).
- `World.create` does not know unnamed labels: call `new_name_available` before creating.
- E3 must write bound ids into the record's `about_ids`, changes (with `previous` and `axis`) and commitments, and give the counters the ids and start values that existed before play.
- Known limit: name checks are exact (W1 as approved), so a new "truck" or "Michelle's drawer" is accepted beside "Kristin's truck" and "drawer".

**For E10b:** [fun.md §4 and §5](../outcome-prototype/fun.md) as changed by the third pacing review. The caller supplies "an authored beat or nudge fires now" and "a beat is due next piece"; an authored beat is a pacing event that shows text. A phase with no bounds is an error. E11 still needs the `lapsed` thread event.
