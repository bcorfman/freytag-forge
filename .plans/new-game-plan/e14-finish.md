# E14 finish and the way-on decision

Part of [the new game plan](../new-game-plan.md).

## Build record

2026-12-01, branch `e14-scorer`. No engine, story or example data changed; no model was called.

| Bad example | What the scorer now does |
|---|---|
| B05 | `request(k).custody_includes` also reads the saved state `piece:k`; a request that state does not support fails `injected_state` |
| B08 | `... all fields and fun state` also compares what is derived from the saved turn log (quiet and stall counts, sent cues, closing threads); fails `fun_state_not_restored`. The field comparison drops the log, so before this it never saw these |
| B10, B13 | already reported; paired tests added |
| B15 | `counted_failure` needs the saved log before and after; the stall count must go up by one, or be zero if the line made progress; fails `stall_not_counted` |

Also fixed: `not_created(name)` failed as ambiguous when two things already shared the name (case T05).
Every new pair starts from a real engine run. 31 of the 32 example cases now score a clean pass.

**Cost:** estimated 150 to 350k Codex tokens, actual **419k** (round 80: 231k, failed; 80b: 83k and 80c: 105k, passed).
Round 80 failed because the scorer read "did this line make progress" from the log it was judging, and
it had copied the engine's stall counter. Round 80c added B08's quiet-count and thread pairs: with the
quiet-count comparison removed, all 716 draft and acceptance tests had still passed. Checks: full suite
6253 passed, 26 skipped; ruff clean; no new test takes over 10 seconds.

## T04: option 1 approved

Owner, 2026-12-01: option 1. Change only the new turn, and only when the player typed the word and the
reply creates that separate object; test for leaks. The findings that led there:

T04: "Tape a blank memory card under the workstation." The first reply tries to create Michelle's
hidden card and is refused. The repair reply says "Kristin tapes a blank card under the desk." The
engine refuses it too (`disclosure_guard_leak`): the story keeps the word "card" locked until the
memory card is found. So the line fails, although the player typed the word. The same check runs in
today's game (`engine.py` uses `NarrationSafetyValidator`). It lets typed words pass for knowledge
terms but not for these guarded words; the commit that added it calls it a global scan. The frozen case expects it
to be accepted. Its term `dependency_not_met_by(blank memory card)` is also not built in the scorer.

## Decision: offer a way on

Owner, 2026-12-01: when the planned story is lost, **offer a way on** (a closing scene or another
detour). This replaces the default in the [E13 rulings](../outcome-prototype/contract.md#e13-rulings)
that play goes on with no set goal. Not designed or built; due before step 5. Checked with fake replies:
after the memory card was destroyed in 1A and the player continued, 80 more turns never left 1A and
never ended the story.

## Request trim: measured, not built

2026-12-01, offline. Over step 3 each scene-start request grew by 3 lines and about 1,420 bytes
(23 to 29%).

- **No state rules the text out.** Things have no scene cap (only 4 a reply), and a promise can come
  from a person invented that turn. Sending the text only for some commands would stop invention on the
  others, against the owner's decision that the model may invent.
- **Shorter wording saves 123 bytes** of the reply format (2,415 to 2,292), about 10% of its growth,
  and makes the field descriptions terser. Field names, required lists and kind lists must stay.
- **Two lines could move into the reply format** (the additions and commitments lines). That moves the
  instruction without removing it, and a new describing key might be copied back as a field, which the
  game refuses. Only a model run could tell.

**Claude's recommendation:** change nothing and close the item. The growth is mostly the cost of
invention.
