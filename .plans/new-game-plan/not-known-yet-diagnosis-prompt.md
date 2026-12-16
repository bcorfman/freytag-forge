# Prompt for ChatGPT: diagnose the NOT KNOWN YET clue-check shortfall (2026-12-15)

You have access to the project files in this repository. Read the evidence and the history of the problem, then write a plan. Do NOT propose the final fix. Your plan says how to find out WHY, and how the result maps to a decision. If you find something wrong in the reading of the evidence below, say so first.

## The system

freytag-forge is a text-adventure engine (Python, FastAPI). A small LLM narrator (Llama 3.3 70B fp8, `@cf/meta/llama-3.3-70b-instruct-fp8-fast` on Cloudflare Workers AI, pinned) writes each turn's prose from a request the engine builds. The engine, not the model, is the source of truth for world state. Each turn the narrator returns JSON that includes `"discovery"`: null, or the handle of an offered "opportunity". A separate judge call (same model) checks that the draft fulfills the opportunity's condition. If the judge agrees, the engine grants the clue (the world changes). Opportunities exist so hidden story facts are revealed only when the player earns them. Start with `docs/PRD.md` and `docs/contributor-guide.md`.

## The change under study

Every narrator request now carries three lists inside the scene block, after the holding lines (merged in PR 965):

- STANDING FACTS: true now, background.
- ALREADY SHOWN: text the player already read. Do not retell it.
- NOT KNOWN YET: one authored `not_yet_known` line per hidden-value claim in the scene that is not yet committed (for example "The number under the hooded woman's hood."). Briefing lines sent with it: "NOT KNOWN YET is what nobody here knows yet. Do not say it." and "Do not let any character guess it." When the request also lists opportunities, a third line follows: "A listed opportunity can still reveal it. When the command fits one, put its handle in the discovery field."

Purpose of NOT KNOWN YET: stop the narrator from stating or guessing a hidden value early.

Code: `storygame/runtime/draft_screenplay.py` (`BRIEFING_LINES`), `draft_request.py` (list building, around the `not_known_yet` comprehension), `draft_wire.py` (wire order), `draft_judge.py` and `draft_review.py` (the judge). Authored lines: `claim:<id>.not_yet_known` in `data/stories/continuity-initiative/source/scenes/*.match.yaml`.

## The measured problem

Scene 1C, nine commands (C1 to C9), 6 samples each, one command per line, same pinned narrator and judge. "Clue cases" C1 to C5 are the commands that should earn a clue. Count = samples where the clue was granted.

| Arm | Run | C1 | C2 | C3 | C4 | C5 | C1 to C5 |
|---|---|---|---|---|---|---|---|
| Today's request (no lists), arm A | m7-sfg (fixed rules) | 6 | 6 | 6 | 6 | 6 | 30 of 30 |
| Lists without NOT KNOWN YET, arm B3 | m7-sfm, plus m7-sfn and m7-sfo on C1 and C3 | tied A on grants, refusals, retelling, first-draft validity | | | | | |
| First adopted form | m7-sfp | | | | | 3 of 6 | not scored in full (wire bug, fixed) |
| After the wire-order fix | m7-sfq | 6 | 3 | 6 | 6 | 6 | 27 of 30 |
| After rewording the third briefing line | m7-sfr | 6 | 4 | 6 | 4 | 5 | 25 of 30 (scorer's count) |

- The C2 command is "Call to the hooded woman." Its opportunity has handle `o3`, claim `k_sl_1c_i_r1`, condition "calls or shouts out loud to the hooded woman".
- No arm, including today's request, ever leaked a hidden value. So NOT KNOWN YET's benefit is unmeasured; only a possible cost is measured.
- Whole-scene check (gate S: 96 lines, 16 groups, every command in every scene) on the adopted form: all groups pass, 109 requests, first-try valid 94.8% against 99.0% before the lists, 100% after one repair. Not attributed to any one list.

## What was already checked (free, from recorded data)

1. The hypothesis "the model hears 'do not say it' and 'you may reveal it' about the same fact" was tested and does not hold as a general mechanism. The two claims that are both offered and listed (`k_sl_1c_c_reach_her`, `k_sl_1c_h_r1`) are listed in nearly every clue line, including lines that were granted (C1, C3, C4 and C5 at 6 of 6 in m7-sfq). The C2 target claim `k_sl_1c_i_r1` is not in NOT KNOWN YET at all. Please verify this yourself from `dry/m7-sfq` and `dry/m7-sfr` payloads and `live/lines-m7-sfq.jsonl` and `lines-m7-sfr.jsonl` (`records[-1].offered` maps handle to claim id).
2. The 8 misses (3 in m7-sfq, 5 in m7-sfr):
   - m7-sfq: three C2 lines where the model put null in the discovery field.
   - m7-sfr: C2 sample 5, same (null). C2 sample 3: the scorer counted a miss, but the recorded discovery was granted after a draft repair for an invalid `additions.0.kind`; this has NOT been reconciled. C4 samples 3 and 5: the model named something the game does not have (`name_not_available`), one also rejected (`review_conflict`). C5 sample 2: `discovery_denied` (the judge said no).
   - So about 4 of 8 are "model did not request the handle", all in C2. The rest look like draft or judge noise.
3. n is 6 per case. A case moving between 3 and 6 of 6 has wide uncertainty. m7-sfq and m7-sfr differ by one briefing line, and C2 moved 3 to 4 of 6.
4. Judge format faults, unrelated as far as is known: 23 of 647 recorded judge replies cannot be parsed (8 are a bullet list instead of JSON; 15 are JSON with a disallowed value). A parser fix for the bullet form is in progress (SFT26).

## History to read

- `.plans/new-game-plan.md`, section "Resume here": the 2026-12-15 entries, newest first.
- `.plans/new-game-plan/screenplay-form-trial-design.md` and `screenplay-form-trial-results.md`: the original arms A, B, B3, the pallet-command finding and the earlier "not adopted" verdict (overridden by the owner on 2026-12-15).
- `.plans/new-game-plan/step4-run/screenplay-trial/adopted/`: `replies-p-c5.md`, `replies-q.md`, `replies-r.md` (every reply word for word), `score-q.json`, `score-r.json`, `compare-q.json`.
- Frozen requests: `.plans/new-game-plan/step4-run/dry/m7-sfq/payloads.jsonl`, `dry/m7-sfr/payloads.jsonl`. Cases: `cases-m7-sfq.json`, `cases-m7-sfr.json`. Ledgers: `live/ledger-m7-sfq.jsonl`, `live/ledger-m7-sfr.jsonl`, `live/lines-m7-sfq.jsonl`, `live/lines-m7-sfr.jsonl`.
- Scorer and driver: `scripts/screenplay_trial_score.py`, `scripts/step4_1c_trial_run.py`.
- Two earlier root causes that were found by reading real requests, not by guessing: the holding-lines-after-the-list wire bug (SFT19), and the duplicate list entries plus the discovery sentence sent with no opportunity listed (SFT24).

## Constraints

- Paid model calls are billed per request. A 54-line 1C run costs about $0.06 to $0.09. About $1.5 of headroom remains under the shared ceiling (ledgers total about $3.39 of $4.95; see `storygame/runtime/step4_live.py` `TOTAL_REQUESTS`, `TOTAL_USD`). Price every proposal. Smoke test first. Log estimate against actual.
- The narrator model and the judge are pinned. Do not propose changing them.
- A new paid run needs a new proof id (the 1C driver accepts `m7-sf[a-z]` with a matching `cases-<proof>.json`). Finished proof records are never rebuilt.
- The engine stays story-agnostic. World state stays deterministic and engine-owned.
- The owner's bar for the 1C clue cases: no case more than 1 below today's request (6 of 6), and no leak.
- Pre-register any pass or fail bar before a paid run.
- Do not propose a fix. Propose how to find the cause and how each result maps to a decision.

## What I want from you

1. A critique of the evidence: what it supports, what it does not, and what is most likely noise at n = 6.
2. A ranked list of competing explanations for the C2 shortfall (and the smaller C4 and C5 dips) that fit the data, each with the specific observation that would confirm or kill it. Include explanations not listed above.
3. A step-by-step diagnostic plan. Free analyses on recorded data first, saying exactly what to compute from which fields. Then the smallest paid experiments: arms, sample size and why that size is enough, cost estimate, and a pre-registered decision rule.
4. How to judge whether NOT KNOWN YET has any measurable benefit, given that no leak ever occurred even without it. Say what kind of test could show a benefit at all and what it would cost.
5. A short list of the decisions the owner will face once the diagnosis is done, without recommending one.

Be concrete and brief. Mark every claim as "from the files" or "my inference".
