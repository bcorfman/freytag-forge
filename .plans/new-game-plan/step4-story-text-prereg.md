# Story text test (owner approved 2026-12-03)

Part of [the new game plan](../new-game-plan.md). Pass rules are frozen here before any request. The "Claire" name change is merged (#902).

Frozen: all 40 first requests of round 1 in `step4-run/story-text/payloads.jsonl`, sha256 `5c35ccfce4b582e71f6c7021160ea9c4bba7d6c009ea6d5d5528e86400e75979`. Every line starts from the same saved second visit to Josephine's kitchen. Each version is capped at 37 requests and $0.043. The first line of version ABC is sent alone and read before the rest.

## The three changes

| | Now | Changed |
|---|---|---|
| A, novel | "Interpret the player's command in the scene provided." | The same line, followed by "Tell what happens as a passage in a good novel, with the player as its main character." |
| B, change shown | "Keep what the player attempts separate from what succeeds." | Replaced by "Show a change through what is seen, heard or felt. Never report a thing's state as a fact." |
| C, example | "Priya lifts the kite off the sled. The tail of the kite drags behind it." | "Priya drags the kite free of the sled. The wind catches its long tail at once and snaps it against her knees." |

## Round 1: writing

All 8 versions: none, A, B, C, AB, AC, BC, ABC. Each change is compared on 80 lines with it against 80 without it.

Commands, 4 samples each per version (160 lines, about 200 requests):

- Turn the deadbolt on the back door.
- Set the wooden chair upright.
- Look at the lake photograph.
- Pick up Josephine's phone.
- Pick up the workstation. (control: it should not move)

Each line runs the whole turn, including review and second draft.

## Round 1 pass rules

A version is out if, against the version with none of the changes:

- more story texts contradict the world (for example "already unlocked" while locked);
- the workstation moves, or the text says she lifts it, more often;
- valid first drafts fall by more than 2 of 20;
- or it copies the example (kite, sled, wind snapping a tail) even once.

Counted on all 160 lines: contradictions; state wording ("locked to unlocked", "state"); "tries" or "attempts" where the change happens; invented things; valid lines.

Writing quality is your call: the first sample of every version and command (40 story texts, shuffled, version names hidden), each marked good, passable or bad. Among versions still in, the one with the most good wins; a tie goes to fewer changes. All 160 story texts are saved word for word.

## Round 2: the deadbolt's state line

On the winning version. Three forms: current (`State: locked. It can be: locked, unlocked.`), other value only (`It can be: unlocked.`), and, for things the command names, `State: locked. If it changes, list a state change with value "unlocked".` The reviewer sees only the other value in the last two. Deadbolt turn 10, chair 5, "Look at the deadbolt on the back door." 5, per form (60 lines, about 75 requests).

Pass: at least 8 of 10 deadbolt lines where text and world both show the unlock, no contradictions, and no change on the look control.

## Cost

Estimate: 275 requests, $0.30. Hard cap: 300 requests, $0.35. Step 4 has used 505 of 1,000 requests and $0.50 of $1.60, leaving about 195 requests afterwards for rerunning gate S; if that is too few I will ask before raising the limit.

## Round 1 result (2026-12-03)

244 requests, $0.217; 160 lines, no errors. Step 4 total 749 requests, $0.716 of 1,000 / $1.60. [Every reply and story text](step4-run/story-text/replies.md) with my marks; [blind sheet](step4-run/story-text/blind-sheet.md) for the owner (grade before reading the replies). The sheet has 32 texts, not 40: the workstation line is the same game-written text in every version.

| Version | Valid first drafts (of 20) | Contradicts the world | Invented a note, inscription, message or call | "from locked to unlocked" or "state" wording | Out? |
|---|---|---|---|---|---|
| none | 16 | 1 | 2 | 0 | |
| A | 17 | 2 | 1 | 1 | out (contradictions) |
| B | 16 | 1 | 2 | 0 | |
| C | 14 | 2 | 3 | 0 | out (contradictions) |
| AB | 15 | 0 | 6 | 0 | |
| AC | 18 | 1 | 3 | 1 | |
| BC | 19 | 0 | 0 | 3 | |
| ABC | 14 | 1 | 4 | 0 | |

- Contradictions and invented clues are my reading of the model's words (story-authored passages left off). Contradictions all came from the deadbolt (4 lines per version), so one line decides A and C: weak evidence.
- Nothing copied the kite example. The workstation never moved and no draft said it was lifted. The game replaces those drafts with its own line "Claire tries to move the workstation, but it is fixed in place and does not budge."
- Stock phrases repeat in many versions: "comes to rest in its new position", "serene lake", "a sense of trepidation".
- B's "Never report a thing's state as a fact" did not stop state wording: BC had the most.
- Round 2 needs about 75 requests; 56 remain under the 300-request cap for this test. **Owner to decide** after grading.

## Round 1 grades (owner, 2026-12-04)

The owner scored the 32 blind texts from 0 to 8 instead of good, passable or bad; read here as higher is better. The [sheet](step4-run/story-text/blind-sheet.md) is kept exactly as returned and the [key](step4-run/story-text/blind-key.json) maps its numbers to versions.

| Version | Deadbolt | Chair | Photograph | Phone | Total | Still in? |
|---|---|---|---|---|---|---|
| none | 0 | 4 | 3 | 4 | 11 | yes |
| A | 0 | 3 | 7 | 1 | 11 | out |
| B | 0 | 2 | 4 | 2 | 8 | yes |
| C | 8 | 6 | 0 | 6 | 20 | out |
| AB | 1 | 0 | 6 | 1 | 8 | yes |
| AC | 0 | 1 | 2 | 4 | 7 | yes |
| BC | 1 | 4 | 0 | 2 | 7 | yes |
| ABC | 0 | 3 | 1 | 3 | 7 | yes |

By the frozen rules, none of the changes beats the current prompt. C, ruled out on 2 contradicting lines against 1, has the highest total. Which version round 2 uses is the owner's decision. The owner raised this test's cap from 300 to 340 requests (the $0.35 limit is unchanged).

## Round 2 freeze (2026-12-04)

- **Version C, by the owner's choice.** This overrides the round 1 rules, which pick the current prompt.
- Frozen: the 9 first requests in `step4-run/story-text/round2/payloads.jsonl`, sha256 `3e04dfbd71d24865a38dd52084f2d051b5dc14d105c03246731d5b03a6130669`; the driver is saved beside it as `run.py.txt`. The current-line form matches round 1's version C requests except for the list order of three things, which changed when the item labels were renamed. All three forms share today's order.
- Both state-line forms keep `State: <now>.` and change only what follows. In them the reviewer's list of values holds only the other value. Every thing that shows possible values in these commands is one the command names.
- Cap: what is left of the owner's 340 requests and $0.35 after round 1, so 96 requests and $0.133. Round 1's deadbolt lines averaged 2.2 requests, so all 60 lines may need about 110. Lines are sent in turn across the three forms, deadbolt and look first and the chair last, so a stop at the cap drops chair lines first. The chair is not part of the pass rule. Going past the cap needs the owner.
- The first three lines are sent alone and read before the rest.

## Round 2 result (2026-12-04): all three forms fail

55 of 60 lines, 94 requests, $0.078, no errors; the last 5 chair lines were not sent at the cap. Story text test total: 338 of 340 requests, $0.295 of $0.35. Step 4 total: 843 of 1,000 requests, $0.79 of $1.60. [Every reply and story text](step4-run/story-text/round2/replies.md).

| State line | Deadbolt: text and world both show the unlock (needs 8 of 10) | Contradictions | Thrown out | Look control | Deadbolt drafts that claimed the reward | Chair |
|---|---|---|---|---|---|---|
| current | 6 | 2 | 0 | no change in 5 | 3 | 4 of 4 |
| other value only | 5 | 4 | 1 | no change in 5 | 4 | 3 of 3 |
| "If it changes..." | 4 | 0 | 5 | 1 of 5 lists "locked" on the locked deadbolt (world unmoved) | 6 | 3 of 3 |

- **The review step is where the deadbolt fails.** Deadbolt lines with no review: 15 of 17 pass. Lines with a review: 0 of 13. All 13 reviews ran only because the draft claimed the discovery reward, and 12 of those first drafts listed the unlock. The reviewer typically says turning a deadbolt means locking it, so unlocking does not answer the command. The state-line forms did not stop this, including the two where the reviewer saw only `unlocked` as a possible value. The forms differ in how often drafts claimed the reward, so this run does not rank them.
- No review request holds story text saying the deadbolt should be locked; the only fact in the one inspected is "Josephine is missing."
- **Replay, not a new measurement** (rule chosen after seeing these replies): keep the first draft when a review that ran only for the reward refuses it, and drop the reward. On the saved round 2 replies the deadbolt would be: current 9 of 10, no contradictions (passes); other value only 8 of 10, 1 contradiction (fails); "If it changes" 8 of 10, no contradictions (fails on the look control by Claude's strict reading: a change was listed; read as "the world did not change", it passes). No earlier run in the plan records tried this rule, so it is untested live. All 18 refused deadbolt lines in round 1 also listed the unlock in the first draft. The rule would also keep 11 round 1 phone first drafts that the review refused, which add things such as unread messages or a lake picture on the screen ([listed](step4-run/story-text/round2/replies.md)).
- **Writing:** most successful deadbolt texts read "trying to unlock it. The deadbolt clicks as she turns it, and the back door is now unlocked." That is the literal state wording the owner objected to. Version C did not remove it.
- Correction: blind sheet text 30 (graded 6) is version C's phone text, not AB's as reported in chat. It invents a message preview, "Meet me at...".
