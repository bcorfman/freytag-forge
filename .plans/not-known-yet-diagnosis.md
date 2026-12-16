# NOT KNOWN YET clue-check shortfall: diagnosis plan

**Date:** 2026-12-15  
**Evidence basis:** the frozen `m7-sfq`/`m7-sfr` requests and ledgers, screenplay trial score/reply records, source claims in `1C.match.yaml`, and the current plan/history.  
**Labels:** **[From the files]** means directly recorded or authored in the cited files. **[My inference]** means an interpretation or proposed diagnostic choice.

## Correction to the grant counts

**[From the files]** Two repaired turns in r earned their intended clues. C2 sample 3 committed `crossing_heard` after an invalid addition. C4 sample 3 committed `service_level_access_known` after a name refusal. Both final discovery records say `granted: true`. The scorer requires an empty refusal history even when the final turn committed. It measures a stricter outcome than the prompt’s “clue was granted.” [Scorer](../scripts/screenplay_trial_score.py#L82) · [r turn records](new-game-plan/step4-run/live/lines-m7-sfr.jsonl)

| From the files | C1 | C2 | C3 | C4 | C5 | Total |
|---|---:|---:|---:|---:|---:|---:|
| A and B3, each | 6 | 6 | 6 | 6 | 6 | 30/30 |
| q, scorer and final grants | 6 | 3 | 6 | 6 | 6 | 27/30 |
| r, scorer | 6 | 4 | 6 | 4 | 5 | 25/30 |
| r, final grants | 6 | 5 | 6 | 5 | 5 | 27/30 |

**[From the files]** On final grants, r meets the owner’s five-of-six floor in every case. Of the six genuine misses across q and r, four are C2 first-draft nulls (q samples 1, 2, 5 and r sample 5). All four narrate the call. C4 r sample 5 requested the correct handle and received a yes, but the engine rejected the turn. C5 r sample 2 requested the correct handle, the judge returned valid JSON with `discovery_met: no`, and the repair returned null. An aggregate judge-format fault rate cannot explain those four C2 turns, which made no judge call.

**[From the files]** Both hidden descriptions appear in the clue requests. Their claims are offered as o1 and o6 on C1, C2, C4 and C5. On C3 only o1 is among the offers. In both proofs C2 offers o3 for the call and its claim has no hidden description. C1 and C5 in q grant even with their own claim listed. [Frozen requests](new-game-plan/step4-run/dry/m7-sfq/payloads.jsonl) · [Claim definitions](../data/stories/continuity-initiative/source/scenes/1C.match.yaml)

**[My inference]** This rules out direct same-claim conflict as a necessary cause. Six draws leave wide uncertainty (Wilson 95% intervals about 19–81% for 3/6 and 44–97% for 5/6). The wording change’s effect remains unresolved. Gate S’s 16 passing groups and 94.8% first-try validity cover a different mixture of commands and cannot isolate the list. Earlier pallet and C5 wire-order failures justify checking the actual sent text before attributing a miss to instruction wording. The owner’s later adoption superseded the original stop decision.

## Competing explanations, ranked for diagnosis

1. **[My inference] Chance / ordinary narrator variability.** This best fits the small and shifting C2 counts. **Confirm/kill:** repeat identical frozen A and adopted requests, interleaved in one worker revision; compare final grants and null-discovery frequency with uncertainty intervals. A large, repeatable arm gap weakens this explanation.
2. **[My inference] Opportunity selection is under-specified or crowded.** C2 offers six opportunities, but only `o3` matches the command; the narrator may omit a handle while focusing on prose or other handles. **Confirm/kill:** compare per-sample raw `discovery`, `offered`, first-draft validity, and repair; then test a request retaining the lists but varying only the “listed opportunity can still reveal it” sentence. Improvement isolated to that sentence supports this mechanism; no change weakens it.
3. **[My inference] Request-content interaction specific to C2.** The command, `already_shown`, cast/scene details, or the two hidden-value lines may shift whether the model sets a handle even though the target claim itself is absent from NOT KNOWN YET. **Confirm/kill:** ablate one request component at a time on C2, holding all else fixed. A repeatable rescue from one ablation identifies a candidate interaction; no separation across replications leaves this unconfirmed.
4. **[My inference] Judge or repair-path noise accounts for the apparent remaining deficit.** This fits C4/C5 and the `m7-sfr` C2 sample 3 score/live mismatch, but not the null-discovery C2 samples. **Confirm/kill:** reconcile each sample from raw narrator reply → parse/validation → review → repair → final committed facts; rescore from final committed state. If corrected totals remove dips, they were classification/repair artifacts; null handles remain a narrator selection issue.
5. **[My inference] A specific NOT KNOWN YET instruction suppresses unrelated opportunities.** The list can alter attention even if its listed values are not the C2 target. This is plausible but not established by the overlap analysis. **Confirm/kill:** compare identical C2 requests with and without only NOT KNOWN YET, including its paired briefing, across repeated samples. A stable grant difference supports an effect; a small/no difference does not.
6. **[My inference] Opportunity data/rendering mismatch or stale scorer assumptions.** The live payload shows `o3` offered and correctly bound, making a wire omission less likely; score-r's mismatch makes scoring worth auditing. **Confirm/kill:** assert handle-to-claim mapping and final grant in each live record against the frozen payload and source definition. Any mismatch elevates this cause; consistent records kill it for these samples.

## Diagnostic sequence

### 1. Free replay and audit first

1. **[My inference] Rebuild a sample-level table** from `dry/m7-sfq/payloads.jsonl`, `dry/m7-sfr/payloads.jsonl`, `live/lines-m7-sfq.jsonl`, `live/lines-m7-sfr.jsonl`, both ledgers, and `score-q.json`/`score-r.json`. Join by proof, case, sample; retain the exact command, `payload.opportunities`, `payload.not_known_yet`, `records[].offered`, every raw narrator/review reply, repair count, final `outcome`, `committed_facts`, and scorer fields. Confirm the `o3` mapping for all C2 samples and recompute grants from committed final state, with first-draft validity in a separate column.
2. **[My inference] Reconcile all reported misses** by class: null discovery; named handle with judge denial; invalid draft / repair; invalid name; review conflict; final commit. Reproduce the two r discrepancies above as cross-checks. Do not compare scorer totals until both arms use the same rule.
3. **[My inference] Compare request diffs** for `m7-sfq` vs `m7-sfr` C2 and successful vs missed C2 samples. Verify exact request bytes, briefing lines, opportunities, hidden-value lines, token counts/trimming, model revision, and reply schemas. Check whether the changing briefing line is present in the sent user/system text, not just the builder source.
4. **[My inference] Inspect raw C4/C5 failure paths** with the same joined records. Establish whether each miss is a narrator draft, game validation, judge decision, or scorer classification. Keep these as separate secondary outcomes; do not pool them with C2 null discoveries.

### 2. Smallest useful paid isolation

- **[My inference] Smoke first:** one sample per arm for the C2 baseline and the single-component diagnostic selected from the free diff review. Confirm same pinned model revision and inspect payloads/replies before proceeding.
- **[My inference] Main diagnostic:** 12 samples per arm, randomized/interleaved, two arms only: (A) adopted request as sent; (B) same request with exactly one suspected component removed/changed (choose after free audit: first test the discovery sentence if present; otherwise test NOT KNOWN YET plus its briefing as a paired unit). Reserve an unused `m7-sf[a-z]` per arm, create matching `cases-<proof>.json` files and freeze the payloads before smoke. Keep completed proofs immutable. Twelve per arm is still a diagnostic, not a precise rate estimate; it can expose a large and repeatable change at low cost, while avoiding another 6-sample conclusion. If the difference is small or mixed, classify as unresolved rather than adding speculative arms.
- **[My inference] Pre-register outcomes:** primary = final committed `k_sl_1c_i_r1` grant from `o3`, using the audited final-state rule; secondary = null discovery rate, first-draft validity, repair/refusal/denial, and any leak. Decision: a component is implicated only if its removal improves final grants by at least 3/12 and a one-sided Fisher exact test gives p ≤ 0.05 (25 percentage points), reduces null discovery correspondingly, and does not create a leak or more than one extra invalid first draft. A difference below that is inconclusive/no isolated cause. This is a diagnostic threshold, not a production acceptance bar.
- **[From the files] Cost basis:** the full nine-case runs use 87 requests for 54 samples in `m7-sfq` and 93 for 54 in `m7-sfr` (including retries/reviews), about 1.6–1.7 requests per sample. **[My inference]** Price the two-arm, 24-sample run at about 40–50 requests and $0.05–$0.08, plus smoke at about $0.01; cap it at 75 requests / $0.12. At the prompt's stated remaining headroom of about $1.50, this fits. Log estimate against actual and stop if the smoke exceeds the estimate by 3× or the shared ceiling check says it no longer fits.
- **[My inference] If the first comparison is inconclusive:** do not spend on a full factorial. Choose one next ablation only if free evidence points to it; otherwise record cause as unresolved and decide whether the practical grant bar is met after correcting the scorer.

## Can the list's benefit be measured?

- **[From the files]** There were zero observed leaks with and without NOT KNOWN YET in these trials. Those observations cannot estimate preventive benefit when the baseline leak rate is zero in this set.
- **[My inference]** A useful benefit test needs a preselected set of turns where a hidden value is tempting and inferable from context, with the value still uncommitted; first establish that a no-list control produces measurable leakage. Pair no-list and list requests on the same cases and score exact hidden-value leaks separately from harmless mentions of already-known surrounding facts. If the control still yields zero leaks, the test has no power to show prevention and should stop without scaling up.
- **[My inference]** Pilot 6 deliberately high-risk cases × 6 samples per arm (72 drafts; judge calls only when needed) after free author review of the cases. Approximate cost: 110–150 requests / $0.15–$0.25 using the observed 1C rates; stop after the pilot if the no-list arm leaks 0/36. Blind readers to arm and score raw drafts and published prose independently, excluding authorized engine delivery. Call a pilot benefit only if the list arm has zero published leaks and a one-sided randomization test stratified by case gives p ≤ 0.05 for fewer raw leaks. Otherwise report benefit unresolved. If baseline leakage is present, price any replication at the same $0.15–$0.25 per 72 lines; the current $1.50 headroom could cover one such pilot plus the C2 diagnostic, but not an open-ended campaign. Pre-register the leak definition and stop bar before billing.

## Owner decisions after diagnosis

- **[My inference]** Whether to retain the adopted request lists as currently shipped, narrow their use, or revisit their wording based on a confirmed component effect and the corrected clue-grant bar.
- **[My inference]** Whether a remaining C2 miss rate is acceptable under the owner's per-case bar, or needs more evidence before the lists can be considered stable.
- **[My inference]** Whether to fund a purpose-built leak-risk evaluation; no benefit claim is supported by the present zero-leak observations.
- **[My inference]** Whether to leave C4/C5 dips classified as stochastic/validation noise or run a separately scoped diagnostic, based on their audited failure paths.

