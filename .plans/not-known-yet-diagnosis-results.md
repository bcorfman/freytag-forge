# NOT KNOWN YET diagnosis: results of the free steps (2026-12-15)

Plan: `.plans/not-known-yet-diagnosis.md`. Audit script: scratchpad `audit.py` (reads `dry/m7-sfq|sfr/payloads.jsonl`, `live/lines-m7-sfq|sfr.jsonl`; no model calls).

## Confirmed from the records

- **Final grants recomputed from committed facts** (same rule for every sample): q = C1 6, C2 3, C3 6, C4 6, C5 6 = 27 of 30. r = 6, 5, 6, 5, 5 = 27 of 30. The scorer's 25 for r counts two repaired turns as misses (C2 sample 3, C4 sample 3). The plan's correction holds.
- **Genuine misses, 6 of 60:** four C2 first drafts that narrate the call and put null in the discovery field (q samples 1, 2, 5; r sample 5; none made a judge call), C4 r sample 5 (right handle, judge yes, turn rejected: unavailable name plus a conflict), C5 r sample 2 (right handle, judge said no).
- **Every non-C2 first draft named the right handle.** All 48 first drafts outside C2 (C1, C3, C4, C5 in both proofs) named the right handle; the only first-draft handle misses in the whole table are the four C2 nulls.
- **q and r send the identical C2 request except one briefing line.** The C2 payload hash is the same in both (all 12 samples), and the system text differs only in the third NOT KNOWN YET line. C2 went 3 of 6 then 5 of 6 on essentially one request, which is the direct measure of sampling noise at n = 6.
- **Pooled C2 on the adopted request: 8 of 12, against 6 of 6 on today's request.** One-sided Fisher p = 0.16. Not distinguishable from chance at this size.
- **Overlap hypothesis stays dead:** the C2 target claim is not in NOT KNOWN YET. The two listed hidden values belong to o1 and o6.

## New: the B3 comparison arm is confounded

The m7-sfm (B3) request puts ALREADY SHOWN before the holding lines; the adopted request puts it after (the SFT19 wire fix). So B3's 30 of 30 is not "adopted minus NOT KNOWN YET". The request diff today (A, no lists) against adopted for C2 adds, besides the lists, six briefing lines, and the discovery sentence exists only in the adopted form (today's and B3 never had it). So the clean ablation arm does not exist in the records; the `omit` switch that built B3 was retired in SFT14.

## Consequence for the paid step

The plan's choice rule picks the discovery sentence first. The free evidence argues against it: the sentence was reworded between q and r with no stable effect. The only arm that answers the owner's question is the adopted request with NOT KNOWN YET and its briefing lines (including that sentence, which the code only sends alongside the list) removed, on C2 only, 12 samples per arm, adopted as sent against ablated. That needs a bench-only switch to build the ablated request, so it is a new Ringer task before any billing.
