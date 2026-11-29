# Step 2: approvals and finished work

Part of [the new game plan](../new-game-plan.md).

### Settled on 2026-11-28

| # | Question | Owner's decision |
|---|---|---|
| 0 | Are W1, W2, W4 and W9 proven, given the failing run re-made after the build? | "You also must test things that must not happen." Read as: they count once every must-not rule has a test seen to fail. Now [rule 1 of the ladder](../outcome-prototype/tdd.md#the-rule-for-every-rung) |
| 1a | W3: same place | the exact area; areas inside one another are not the same place |
| 1b | W3: a thing another present person holds | within reach |
| 1c | W3: across a vehicle's edge | within reach unless hidden or shut in by a closed state |
| 2 | [How the scorer reads world state](../outcome-prototype/scorer-world-state.md) | approved; built with E3 |
| 3 | `unmoved(Kristin)` in T01 | approved |
| 4 | CI runs the Worldkeeper tests | approved |
| 5 | Commit the World-rung work | approved and done (`827ecebc`); not pushed |

### Step 2: where to resume

**Owner's answers, 2026-11-28** (they answer the five questions put after the World rungs):

| # | Question | Owner's words | Read as |
|---|---|---|---|
| 1 | Does the game open a closed container for the player? | "yes" | the engine opens it ([contract change](../outcome-prototype/contract.md#changes-since-the-freeze)) |
| 2 | Must each action be done by one person? | "an item can only be held by one person, but a group like \"the officers\" can move an item" | groups may act; only a person holds |
| 3 | Fix the pacing limits? | "You can redo pacing limits as needed. However, this should be run through Opus to make sure the fun factor stays intact" | limits may change; every change gets an Opus fun review first |
| 4 | Approve the rest of step 2? | "I approve whatever you need to finish out step 2 including my changes" | all of step 2, with these changes; no billed game-model calls are in it |
| 5 | Commit the new work? | "yes" | done: `78f9c589`; not pushed |

Local commits as pieces are proven are needed, because each build starts from the last commit. Pushing is not approved.

**Done since that approval:**
- The three rulings are dated notes in the contract. The engine publishing one plain line of its own for each container it opens is my choice there; tell the owner.
- **Pacing rules: adopted** (2026-11-28). I checked the review's claims against the story files, the splitter, the engine and the recorded Stage 7 run. All held but one (there are four rising-action scenes, not five). A second read-only Opus review ruled on what I would change: rising-action first pressure stays at turn 3; there is no second nudge at the stall limit; promises carry across scene changes and can lapse; and finding 10 could not be built as written ([the rulings](../outcome-prototype/pacing-review.md#follow-up-and-adoption)). The current rules are in [fun.md](../outcome-prototype/fun.md) §4, §5 and §7. Nothing is measured in play.
- **Audit of E0, E1 and the scorer's first slice:** I switched off one must-not rule at a time. **Only 72 of 161 rules had a repository test that failed; 89 had none.** The code obeyed them, but under [ladder rule 1](../outcome-prototype/tdd.md#the-rule-for-every-rung) those three were not fully proven. It also found **one bug in E1**: the parser refused the whole reply for an empty, over-long or non-text `points_to`, which the contract says is not a parsing failure. **Round 10 added the tests and fixed the bug** (`25e304e5`; manifest [retired](../../docs/retired-code.md)): all 161 rules now have a test that fails on its assertion. Ringer recorded it as **failed** after two attempts. The one rule left over was my check's fault: its stand-in for the invented thing's role only let through two particular values, and the worker had fairly tested a third. I made the stand-in switch the whole rule off and reran the full check on the worker's unchanged files: it passed. The final tree passes the full suite (5735 passed, 26 skipped), the 229 Worldkeeper tests and ruff. Stand-ins: `~/dev/ringer-work/draft-turn-bridge/grader/audit/`.
- **Groups and opening: proven** (`b9a08862`; round 9, one Codex Luna task, passed on attempt 1, 59k tokens against 60 to 100k, about 5 minutes). A group can reach but never holds. `World.containers_to_open(actor, target)` returns the closed containers to open, outermost first; `()` if already in reach; `None` if anything else blocks. Each of 18 may and must-not tests was seen to fail on its assertion; 229 Worldkeeper tests pass. The grader was run against a throwaway reference first (manifest [retired](../../docs/retired-code.md)). **Left alone:** `containers_to_open` repeats `can_reach`'s hidden, place and closed-container checks instead of sharing them. The two agree on random layouts but could drift: fold in a shared helper with the next World task.
