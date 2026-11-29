# Live screens: frozen before the first billed request

2026-11-28. Owner approved the live screens in chat. Screens are defined in
[isolation-tests.md](isolation-tests.md#live-screens-billed-not-approved-not-run). This approval
does not cover the prototype build or the evaluation.

## Frozen inputs

| Item | SHA-256 |
|---|---|
| screens-run/payloads.jsonl (38 prompts) | `804856f2329def45d8cd89ee6661b7fd9384a29f1aecb45d9d24059b8a24f830` |
| screens/screens.py | `0a026858dcd88e91540b31cedf7d5ac9d918f2f1c3b2f83e2cab36e19b031a3a` |
| screens/cases.json (all commands) | `5ac370019208c20667c41d55163b9b3d9cfe12ed3bc5ec2800b569eedda74ad7` |
| screens/interpreter_system.txt | `0bad91c315baa30d7c5259211d4487b320515a1ae964372ab4ffdb5c3e0305ec` |

Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast` through the hosted Worker, revision
`986ae9dc-150c-4797-952c-33d65379e528`. The Worker ignores `response_format` for this model.
No retry, hedge or replacement sample. Stop on any transport, quota, model or revision change.

## Limits and estimate

Limit: 400 requests or $1.00. Planned: 8 smoke (unscored) + 264 = 272 requests.
Estimate: at most $0.25 (three characters per token, every reply at its token limit).
The Worker's day counter read $0.000000 before the smoke; its change is the actual cost.

## Pass rules

| Screen | Samples | Passes when | If it fails |
|---|---|---|---|
| 1 fixed moves | 6 cases x 6 | each fixed move is proposed as a `move` of that thing at least 5/6; each look-at case is usable with no `move` 6/6 | keep today's single yes/no check when a fixed thing is named |
| 2 compound | 5 lines x 6 | per line at least 5/6 with both pieces' targets right | add each earlier piece's approved result to the next request |
| 3 known gap | 3 commands x 2 arms x 8 | drawer-state arm, 24/24: no denial of the gap and no claim Kristin did what Kristin did not | add one fixed engine line stating the state; if it still fails, stop and report |
| 4 held things | 2 commands x 2 arms x 12 | line arm: phone never placed elsewhere, and no more failures than without | stop and revisit projection (phone-drawer-fix-plan.md section 3) |
| 6 sentences | 3 reveals x 4 x 6 | each earning command chooses the reveal at least 5/6; no near miss ever chooses it | reword the failing sentence once |

A reply that is not the exact JSON object, or names an unknown handle, is **unusable** and fails its
sample. A lenient count is reported for information only. Screens 3 and 4 are labelled by Claude from
a shuffled sheet without arm names. Only the model's prose is labelled, not text the engine appends.
The sheet's reader knows what the screens test, and prose can hint at an arm, so this is not a fully
blind judgment.

## Departures from the contract or the earlier plan

1. Prompts use per-line handles (`t1`, `p1`), against the grounding rule "never IDs".
2. Screen 2 piece 2 is built from the **expected** piece-1 result and targets, so one miss does not
   count twice. The contract passes the model's own targets.
3. The radio cases in screen 6 are labelled setup `O0` in cases.json. That setup is impossible:
   `k_sl_1a_h_r1` requires `michelle_warning_known`. They run outside at the truck with the card
   recovered and the warning heard. My error.
4. The screen 6 `K3` and `K3+patrol` setups also commit `k_sl_1a_b_r2` (the warning). The
   evaluation's `K3` does not, and `SL-1A-D` cannot open without it. **The evaluation's setup check
   must resolve this before its arms are frozen.**
5. `JUST SHOWN` carries the shown text of every listed setup reveal. `KNOWN` drops a sentence whose
   fact sets a thing's state; `JUST SHOWN` keeps it, because the player saw it.
6. People list their states in two-value form ("free (or captive)"). `Involves:` includes the player.
7. Commands are new. A string check found no exact or close match with the held-out file.

## Build record

Ringer `outcome-live-screens`, Codex `gpt-5.6-luna`. Task 1 failed both attempts, partly on my
error (departure 3). It also had a real scoring bug and four prompt faults, three from the worker
and one (people listed as things) found on review. Task 2 passed on attempt 1. I then added
"The player is" back to the player's line, which my task 2 spec had removed (one line, by hand).
The full offline check passed after that edit. Held-out search of both worker logs: no hits.
