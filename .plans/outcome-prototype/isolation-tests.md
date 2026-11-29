# The six choices tested one at a time

> **Historical record (note added 2026-11-28).** These results are unchanged. The design they fed has
> been replaced: see [contract.md](contract.md) and [tdd.md](tdd.md). Superseded below: the interpreter
> that creates nothing; one counted turn per typed line; splitting typed sentences before the unchanged
> splitter; changing the splitter; and "contract and arms are revised". Newer offline gaps are in
> [tdd.md](tdd.md#gaps-found-offline-on-2026-11-28).

Date: 2026-11-28. Branch `phone-drawer-fix`. Free checks only: network blocked, fake replies where a
provider was needed, no model calls, no hidden test cases, no repository code or story edits. Story edits for
items 3 and 6 were made only in temporary copies, with the story CLI. Scripts and output:
[isolation/](isolation/). `c*.py` are the first probes; `r*.py` rerun items 3, 4 and 6 after review
found that the first probes had switched storylets on by hand and returned no matched names. `c6.py`
needs a copy of `data/stories/continuity-initiative` named `ci` with the sentences and trial
prerequisites; `r3.py` needs one named `ax` with the drawer state described below.

## Owner's first answers (as read then; the second answers below take precedence)

| # | Answer | Rule |
|---|---|---|
| 1 | no, leave as-is | Today's behaviour: moving a fixed thing gets the fixed engine reply and no turn. Other failed attempts are narrated and count, as today. |
| 2 | no | Run the commands in order. Keep each success. Stop at the first failure. |
| 3 | no | A clue, once known, stays known until the scene ends, then stops mattering. |
| 4, 5, 6 | yes | Held things are shown; the engine alone controls time; add the four sentences. |

## Owner's second answers (2026-11-28)

- Splitter: it worked before; do not change it.
- Drawer state: accepted. The clue lasts as long as the drawer, so nothing remembers it elsewhere.
- Held things: accepted. Time: one command never delays more than one turn.
- Officer sentences: alternative accepted. Narration: one per line, but each command uses its own
  turn, as if typed alone. Stop rule (B): accepted.
- Narrator creates nothing (for now); compare against the current engine; evaluation limits accepted.
- Not answered: the live screens below.

The design that follows from these is in [contract.md](contract.md). The proposals below are the
earlier ones; where they differ, the contract wins. In particular the splitter fix is dropped, and the
narrow reactivation step is not needed because each command runs the normal turn steps. The
per-command turn loop is not built or tested.

## Free results

| # | Check | Result |
|---|---|---|
| 1 | `World.move` refuses fixed things | **Pass** for the 8 tried, including the workstation (fixed by its kind). Reason: "fixed things cannot move". The workstation is also among today's free-reply candidates. Not run: today's reply end to end, or whether the interpreter proposes the move. |
| 2 | `split_command` on 14 commands | **Corrected: works as built.** All 45 splitter tests pass (rerun 2026-11-28). Keeping typed sentences together is a tested, intended result; I first marked it a fail against a new use. Two lines of mine stay whole: "Open the drawer, then feel under it." and "Grab the phone, read the messages and check the call log." The current engine rejoins the pieces, so neither matters there. |
| 2 | One interpreter call for all pieces | **Fail** by eligibility: `k_sl_1a_f_r3` is `prerequisite_missing` until `k_sl_1a_f_r1` commits, so an offer list built before the command would omit it. |
| 2 | Two reveals from one storylet in one command | **Fail** in one proposal (event IDs must be unique). Two commits work **only when the probe reactivates the storylet by hand**. In the engine that happens in `_activate_pacing`, which can also fire beats and stage cues and handoffs, so the new path cannot just call it between pieces. A narrow reactivation step is needed (not written or tested). |
| 3 | Gap found by Kristin, 4 turns later | **Pass:** the narrator prompt still has "Kristin closes the drawer and finds a gap." |
| 3 | Gap fact set without Kristin (as the officer beat does) | **Fail, in the current engine:** the same sentence appears, although Kristin never closed the drawer. Reproduced by setting the beat's fact. |
| 3 | Same clue, Kristin outside | **Fail** against the rule: the reach filter drops it. |
| 3 | Next scene, including a command naming the drawer | **Pass:** gone (tried in 1B only). |
| 3 | Clues shown by cues (the carved initials) | **Not run.** From the code, a cue is not a knowledge entry. |
| 3 | Alternative: a two-value drawer state set by the gap fact (copy) | **Pass** in real turns: the officer beat on turn 8 set `gapped underneath`; THINGS showed it when the command named the drawer; the false sentence was gone (the engine hides a claim whose fact has a world effect, which also hides it on Kristin's own route). Not shown when the command does not name the drawer. Not run: Kristin outside, scene change, Kristin's own route. |
| 4 | Command naming the held phone | **Already present:** THINGS says "Michelle's phone. Held by: Kristin." (The first probe's "missing" was wrong.) |
| 4 | Bag search while holding the phone | **Fail today:** THINGS lists only Kristin. The delivery appended that turn says "Michelle's phone is still here". Authored text; a held line does not change it. |
| 4 | Size | **Pass by arithmetic:** a line naming phone and card is 63 characters; 6400 minus the pinned deep-turn 5597 leaves 803. The new prompt does not exist yet. |
| 5 | Engine owns time | **Pass** by code search: `turn_index` rises by one per accepted turn or traversal; I found nothing that charges two turns. "costs two turns" is outline prose. |
| 6 | Copy with four sentences | **Pass:** the CLI edits apply and the package loads. No new duplicate sentence in 1A; every non-entry 1A reveal then has one. Full suite and gap tool not run. |
| 6 | When the officer reveals are offered, in real turns (warning set on turn 3, no player reveals) | **Fail:** SL-1A-C is open only on turns 6 to 9. Both are eligible on turn 6, before the patrol is present, and while it is there. It closes on turn 10; the patrol has left by turn 11. So "after the patrol has left" can never be earned truthfully. `c_r2` sets `patrol_return_pressure`, one of three exit requirements. |
| 6 | First fix: prerequisites on both | **Rejected.** It passed on hand-set states, but `patrol_departed` would make `c_r2` impossible to earn. For `c_r1`, `patrol_in_house` leaves it eligible on turns 8 and 9 (read from the same real-turn rows). |

## Proposed alternatives (first round; see the owner's second answers)

1. **Item 1:** in the new path, produce today's fixed reply when `World` refuses a move because the thing
   is fixed. No new rule. This follows the immovable-things precedent (the engine refuses).
2. **Item 2** (untested):
   - The engine splits, by the standing rule. Split into sentences first, then each sentence, and fix the
     two misses. The splitter is shared, so both evaluation arms get the fix.
   - Interpret one piece at a time against the state left by the last, with earlier pieces as context for
     "it". Cap at three pieces.
   - One narration and one counted turn (my default, not an owner answer).
   - One reveal per piece. This replaces today's one per turn.
   - A fixed move in the first piece is free. After a success, the turn counts, successes are narrated, the
     fixed sentence is appended and nothing later runs.
   - A later piece that is ambiguous or breaks the game: earlier pieces stay, later ones are dropped. The
     question or warning covers only that piece.
   - Costs: one request per piece. Three pieces and a retry exceed `ITEM_FACTS_REQUEST_BUDGET = 2`, and
     each piece adds latency, which puts gate G8 at risk.
3. **Item 3:** keep the existing in-scene sentences for clues Kristin finds. For a clue something else can
   reveal, use the object's own state, set by the clue's fact (tested above; existing `set_axis` effect, no
   schema change). Still open and untested: showing it when Kristin is away, cue-only clues such as the
   initials, and the drawer-crept-open beat, which sets only `drawer_opened`.
4. **Item 6:** add the sentences to `h_r1`, `d_r1` and `c_r1`, plus `patrol_in_house` on `c_r1` (a story
   change beyond the approved sentences). Give `c_r2` no sentence, so the new path never offers it. The
   turn-13 patrol-return beat also sets `patrol_return_pressure`, so the exit does not depend on it. The
   other choice is to widen the storylet window and require departure: two more story changes, untested.

## Existing gaps, outside the six items

- Today's engine sends "Kristin closes the drawer and finds a gap." when the beat, not Kristin, set the fact.
- Today's eligibility allows `c_r2` before the patrol arrives or while it is there (word matching not run).
- `World.move` lets Kristin hold her truck. It is not a fixed thing, since it drives.

## Live screens (billed)

Approved and run 2026-11-28: screen 3 passed; 1, 2, 4 and 6 failed. See
[screens-results.md](screens-results.md). The table below is the plan as approved.

Their own ceiling, outside the evaluation budget: **400 requests or $1.00, whichever comes first**.
Estimate about 280 requests, about $0.40 at the assumed 2,500 / 300 tokens. Hedging off, smoke first,
no replacement samples. The probe is one Ringer task; the live run needs the owner's go. Commands are
new development commands, never the hidden ones. Screens 1, 2 and 6 use a draft interpreter prompt.

| Screen | Samples | Pass rule | If it fails |
|---|---|---|---|
| 1 fixed moves | 4 fixed-move and 2 look-at commands, 6 each | each fixed move proposed as a move at least 5/6; no look-at command proposes one | keep today's single yes/no check when a fixed thing is named |
| 2 compound | 5 commands, per piece, 6 each | at least 5/6 with every piece's target right, including "it" | add each earlier piece's approved result to the next request |
| 3 known gap | 3 commands, current sentence vs drawer state, 8 each, from the officer-beat state | state arm: no denial of the gap and no claim Kristin did what she did not | add one fixed engine line stating the state; if it still fails, stop and report |
| 4 held things | phone-then-bag replay and one more command, with and without the line, 12 each | line arm: phone never placed elsewhere, and no worse than without | stop and revisit projection (precedent: phone-drawer-fix-plan.md section 3) |
| 6 sentences | 3 reveals, 2 earning and 2 near-miss commands each, 6 each | earning at least 5/6; near miss never chosen | reword the failing sentence once |

Screens 3 and 4 run on current-engine prompts. If the held-things line alone fixes the phone narration,
decide whether the evaluation baseline should include it before the arms are frozen.

## Before the evaluation

The contract, arms and hidden set are revised (see [evaluation.md](evaluation.md)). Screen 2 uses
lines the unchanged splitter does split. The draft interpreter prompt for screens 1, 2 and 6 takes one
command at a time.
