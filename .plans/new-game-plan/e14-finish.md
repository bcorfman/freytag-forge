# E14 finish and the play-on decision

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

## T04: first built as an exception, then reversed

T04: "Tape a blank memory card under the workstation." The first reply tries to create Josephine's
hidden card and is refused. The second reply creates a "blank memory card" the player only named.
Round 81 (97k tokens) built the owner's option 1: let the locked word "card" through for that new
object. The owner then ruled the other way (below), so round 81 was taken out again. Its leak
findings are why the "no card" echo was not built: with the exception, "Josephine hid a blank card
under the bench" passed on the creating turn, and the full name "blank memory card" was refused by
a second check.

## Ruling: the player naming a thing does not create it

Owner, 2026-12-01, after the exception above: "the LLM should not create something the player just
names out of thin air. The LLM can create items in locations, containers, NPCs, and so forth as it
enriches (but not interferes with) the story, but that's different than the player doing it." This
reverses option 1 and the expected result of frozen case T04 (which expects the named card to be created).
Probe with the exception in place: an honest reply "no blank card to tape" is refused by the word lock;
a reply that ignores the card commits and counts a turn; a reply that creates the card commits. Nothing
stops the third today.

Owner answers, 2026-12-01: design accepted; a refused attempt counts no turn; and, after the first
rule broke frozen good cases T02, T24, T09 and T05 (they create things their command names),
**allow crafting only**.

**Built, round 82** (97k Codex tokens against 150 to 350k, first try). In the new turn only
(`draft_additions.py`): an addition whose name is all in the command (ignoring "a", "an", "the" and a
final "s") is refused with `player_named_creation`, unless it has the new optional field `made_from`.
Each name in `made_from` must be one thing that is here, must be in the command, and must not be the
place the new thing goes in. The model hears of it in the reply format (about 190 more bytes in every
request that offers additions) and in the repair message; no instruction line. A refusal after one
repair is a `piece_failure`: no turn counted, nothing changed. The word lock, today's game and
`narration_safety.py` are unchanged.

Frozen cases changed with the owner's approval (both copies stay identical): T04 now expects the
refused attempt (stop `piece_failure`, no turn, nothing created); T02 and T24 add
`"made_from": ["manuscript pages"]`; T09's command is now "Look closely at the floor by the back
door." so the loose tile is enrichment. `dependency_not_met_by` was not needed and is not built. Full
suite 6269 passed, 26 skipped; ruff clean; the new tests take 2.4 seconds.

**What the rule cannot see:** a model that renames the thing ("unused card" for "blank memory card"),
or sets `made_from` to something real and unrelated. The check is on words, not meaning. Only a model
run can show how often that happens. Not built: letting an honest reply say "no blank card" (the word
lock refuses it); the player sees the engine's plain failure message instead.

## Decision: play on with no goal

Owner, 2026-12-01, in two steps. First: when the planned story is lost, offer a way on (a closing
scene or another detour). Then, after being told what that meant: **no.** The player was already
warned that the move breaks the story, so play simply goes on with no set goal. This is the default
in the [E13 rulings](../outcome-prototype/contract.md#e13-rulings), unchanged; nothing to build.
Checked with fake replies: after the memory card was destroyed in 1A and the player continued, 80
more turns never left 1A and never ended the story. That is accepted.

## Request trim: closed with no change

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

Owner, 2026-12-01: close it with no change **as long as there is room in the prompt and performance
is the same**. Checked the same day:

- **Room, at scene starts:** 9 starts of the first story are 5,055 to 5,988 bytes (3,654 to 4,587
  before step 3), as compact JSON; no code sends the new request to a model yet. No size limit is set
  for it. The Worker accepts 256 KB. The 6,500-character limit is for today's narrator prompt.
- **Room, as inventions pile up:** each invented thing in view adds about 130 bytes (60-character
  description) to 370 bytes (300). Four in the 1A kitchen make 6,684 to 7,884 bytes; twelve make
  7,740 to 10,860. This is invented world data, not the step 3 instruction text.
- **Performance:** building the request takes about 21 ms, up from 15. Model speed and reply quality
  are **not measured**: no paid run is approved. Today's game does not use this request.

Round 82 later added the `made_from` description, about 190 bytes in every request that offers additions
(the 5,055 to 5,988 bytes above do not include it).

Reopen if the first paid run shows the new turn too slow (the G8 latency bar in
[evaluation](../outcome-prototype/evaluation.md)) or its replies worse.
