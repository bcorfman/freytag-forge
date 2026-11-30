# E3 rounds 22 to 26b

Part of [the new game plan](../new-game-plan.md).

### E3 resumed (2026-11-29)

Resumed on "Resume". **Round 22** (E3's second task: the transaction on a copy with private prose, and the fake model seam): estimate **100 to 180k**, one Codex Luna task, no Workers AI calls. Before launch, a throwaway version passed all 24 hidden cases, and each of the 33 stand-ins that break one rule makes a case fail on an assertion. A [dated note](../outcome-prototype/contract.md#e3-rulings) says what this task leaves to the third.

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 22 | The transaction and fake model seam; T01's two missing scorer terms; the backwards B01 test fixed | passed on attempt 2. **T01 now scores `pass` end to end.** My review found a defect that my cases missed: each accepted turn copied the whole loaded story | 215k (100 to 180k) |
| 23 | That defect, test first | passed on attempt 1; full suite 5877 passed, 26 skipped; Worldkeeper 248; ruff clean | 28k |

**Used: about 1.530 million of 2.5 million; 970k left.** E3 has used 243k of the 700k stop set after the cap was raised. Only E3's third task is left.

**Third task, split** ([rulings](../outcome-prototype/contract.md#e3-rulings)). **Task 3a (names, changes, reach) is done:** estimate 150 to 280k, used **237k**.

| Round | What | Result | Codex tokens |
|---|---|---|---|
| 24 | 3a: `move`, `state` and `status` changes in the draft turn | **failed**, two attempts: the code passed all 50 hidden cases, but the worker wrote none of the required turn tests | 127k |
| 25 | Those tests, on round 24's unchanged code | passed on attempt 1; full suite 5902 passed, 26 skipped; Worldkeeper 248; ruff clean | 110k |

Checked afterwards: against the code from before 3a, 21 of the 137 turn and record tests fail, all on assertions. They were written after the code, so this is not test-first.

Before 3b is launched: split it in two (the `World` rules with openings and published order, then the clarification stop) with an estimate each, since the 80 to 180k price predates the `World` move. Its check makes the failing run itself, first confirms new tests exist, and allows the tests of replaced stopgaps to change. The three name and question helpers it needs sit in modules due for removal, so they move to a module that stays. Probe first: where the opening lines survive the end of turn, and whether a container to be opened can be one the player does not know.

**Used: about 1.767 million of 2.5 million; 733k left.** E3 has used 480k of the 700k stop; **220k is left before it**.

**Left in E3: task 3b** (the game opens containers for the player, published order, the "Do you mean…?" stop), estimate **80 to 180k**. It must also fix a fault in 3a that my spec caused: two rules that read only world state (which axis a value belongs to, and whether a closed destination must open) sit in `storygame`; they become `World` methods with their tests there.

**3b, started 2026-11-29** ("resume"). Both probes are done ([rulings](../outcome-prototype/contract.md#e3-rulings)). Split in three:

| Round | Work | Estimate (Codex tokens) |
|---|---|---|
| 26 | 3b-i, `World`: the missing-container hole; the axis and move-opening rules become `World` methods | 60 to 110k |
| 27 | 3b-i, game: the game opens containers, the "opens" lines and published order, the text helpers move to a module that stays | 90 to 180k |
| 28 | 3b-ii: the "Do you mean…?" stop | 50 to 100k |

In all **200 to 390k, against 220k left before the E3 stop**: round 26 fits; the rest may not. The 3 million cap has room. Before launch, round 26's check passed a throwaway version (8 hidden cases, 21 required rules each caught by a stand-in; the check makes the old-code failing run itself).

| Round | Result (2026-11-29) | Codex tokens |
|---|---|---|
| 26 | passed on attempt 1. My review then found one required test that did not prove its rule (**my check's fault**: its stand-in was too narrow) and an unneeded ordering loop | 70k (60 to 110k) |
| 26b | Ringer recorded **failed**, two attempts, **my check's fault**: it rejected the one test the worker was told to rewrite. With that line corrected, the full check passed on the worker's unchanged files. Full suite 5902 passed, 26 skipped; Worldkeeper 269; ruff clean | 54k (none) |

Building the check also showed that the 3a rule treated an actor **under** a closed box as inside it, so a move could open the box with no record. Fixed. **Used: about 1.891 million of 3 million; 1.109 million left.** E3 has used about 604k of the 700k stop; **96k left, so round 27 (90 to 180k) would likely pass it.** Round 27 has not started.


**Left alone from round 26:** `containers_to_open_for_move` works out "the actor is inside" itself instead of reusing `_closed_containers_surrounding`, which `World.move` uses. The two agree today; fold them together with the older `containers_to_open` duplication in the next `World` task.

Round 27's check must be run both ways before launch: pass on a throwaway version, fail on the unchanged tree for the stated reasons.

**Round 27 started (2026-11-29).** Estimate **90 to 180k** Codex tokens, one Luna task, no Workers AI calls. Before launch the check passed a throwaway version in 34 s (15 hidden cases; 7 required tests, each caught by its stand-ins) and failed the unchanged tree.

| Round | Result (2026-11-29) | Codex tokens (estimate) |
|---|---|---|
| 27 | **Failed**, two attempts. A real defect: adding the "opens" line rebuilt the turn's proposal from its text alone, so every accepted piece lost the handoff's scene change, events and facts. A hidden case caught it; the worker's handoff test did not look at the scene. A second failing case was **my check's fault** (it asked for an import the spec never required). Attempt 1 also edited a file outside its list | 104k (90 to 180k) |
| 27b | The fix, test first: passed on attempt 2. Full suite 5933 passed, 26 skipped; Worldkeeper 272; ruff clean | 40k (30 to 70k) |

Neither round's own check ran all seven turn tests against the code from before round 27 (27 stopped earlier; 27b ran only the handoff test against the work in progress). Run afterwards against `33881f0f`: **all seven fail on assertions.** 27b's first attempt failed only for a missing notes file.

**3b-i is done:** the game opens containers for the player and says so. **Used: about 2.80 million**, about 1.09 million left by [my reading](owner-after-speed-travel.md) of "raise to 2M". E3 has used about 748k, past my 700k stop; the owner's leave to pass it named round 27 only. Left in E3: round 28, the "Do you mean…?" stop (50 to 100k), not started. On local branch `draft-turn-round27`, not pushed.

**Round 27 merged** as PR #849 (`4181cdb7`); `tests` passed on `main` and staging was deployed. **Round 28 started** (owner: yes, past my E3 stop). Estimate **50 to 100k**, one Luna task, no Workers AI calls. Before launch the check passed a throwaway version in 21 s (15 hidden cases; 12 required tests, each caught by its stand-ins).

| Round | Result (2026-11-29) | Codex tokens (estimate) |
|---|---|---|
| 28 | passed on attempt 1. Full suite 5944 passed, 26 skipped; Worldkeeper 272; ruff clean | 83k (50 to 100k) |

**E3 is done:** T01 and L01 score `pass` end to end. **Used: about 2.89 million**, about 1.01 million left by [my reading](owner-after-speed-travel.md) of "raise to 2M". E3 used about 831k, 131k past my 700k stop, with the owner's leave. Sent to `main` as PR #850 (owner: merge once tests pass, then stop).

**Left untidy by round 28** (behaviour is covered): in `draft_changes`, a question travels back as an unnamed three-part value in the refusal's place; `draft_turn` builds the clarification record twice and the `clarify` rejections inline. Tidy this **before E4**, which adds a third free stop beside the first and sends a fixed `move_refused` through the same slot: one free-stop builder, and a named field for the question. With that, E4 is estimated at **80 to 140k** (E4 alone was 50 to 80k).
