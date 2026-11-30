# Tests that take ten seconds or more (round 31)

Part of [the new game plan](../new-game-plan.md).

**Owner, 2026-11-29:** any test over 10 s is a candidate; investigate whether and how it can be sped up, then open a PR and merge it.

**Measured after round 30.** In the full run, ten tests took about 10 s or more. Alone, without a profiler, only three did; the rest roughly double when 16 workers share the machine. A throwaway version of the fixes below ran the full suite in **145 s** (179 s before), with summed test time 1,058 s (1,484 s).

**Round 31**, four Codex Luna tasks on separate files, no Workers AI calls. Estimate **260 to 480k** in all: story loading 80 to 150k; fact store 60 to 110k; World name matching 60 to 110k; one process per scene capture 60 to 110k. Each check compares the new code with the current code and passed a throwaway reference; its new-property tests fail on the unchanged code.

**None of these reduces what a test checks.** Found while building the checks, left alone: round 30's validator wrongly refuses a block text that has an anchor in front (`&a |`); it fails loudly and no story file has one. A deep `model_copy` of the fact store already fails today.

**Round 31 result:** story loading (64k, attempt 1), fact store (51k, attempt 1) and one-call captures (88k, attempt 2) passed. World name matching was recorded **failed** after two attempts (139k), **my check's fault**: it counted calls to a method and assumed the caching sat outside it. With the check counting the actual walks, it passed on the worker's unchanged files. In all **343k** (estimate 260 to 480k).

**Round 32**, estimate **40 to 90k**: the deep `model_copy` of the fact store (owner: "yes, fix it and include it in the same PR"), and two fixes from my review: round 31's validator cost grew with the square of the file size (8 times the largest story file: 0.047 s before, 0.274 s after), and two unused command options.

**Round 32 result:** both passed: the deep copy (99k, attempt 2) and the review fixes (47k, attempt 1), **146k** (estimate 40 to 90k).

**Final (2026-11-29):** full suite **5923 passed, 26 skipped in 145 s** (326 s before round 29); Worldkeeper 272; ruff and both story gates clean. Before is the first full run after round 29.

| Test | Full run before (s) | Now (s) | What changed |
|---|---|---|---|
| Story CLI: beat position, every scene | 47.5 | 5.2 (slowest of 9) | fewer story reads, cheaper validator; **split into one case per scene** |
| Prompt snapshot round trip | 39.6 | 7.5 | one process per scene capture instead of one per prompt |
| Budget audit is deterministic | 24.9 | 10.7 | name index, fact store. **Still over:** it builds every scene's prompt twice on purpose |
| Free gates format, then refresh snapshots | 17.1 | 15.5 | small gain. **Still over:** 147 game turns run three times, plus a whole-story reformat |
| Free gates refresh snapshots in the ticket tree | 13.7 | 12.7 | small gain. **Still over:** 147 game turns run three times |
| Narration corpus, scene 3C | 12.3 | 5.3 | cheaper state copies |
| Budget pins control | 11.6 | 4.3 | name index, fact store |
| Budget ratchet | 10.9 | 4.7 | name index, fact store |
| Frozen prompt capture twice | 10.0 | 6.7 | name index, fact store |
| Story CLI: rename a frozen claim | 10.0 | 9.9 | nothing aimed at it: it is the slow rewriting parser. 4 s alone |

**Three tests are still over 10 s.** Getting them under would mean checking less, which needs the owner's yes: in each free-gates test, drop the final repeat of the snapshot check the station has just passed; in the audit test, prove determinism on fewer scenes.

**Owner, 2026-11-29:** "drop each test's final snapshot recheck. Audit is fine as-is; 2. fix the bug". **Round 33** does both, estimate **40 to 90k**. Building its check showed the bug cuts both ways: besides refusing valid labelled block text, today's validator lets through a damaged header after a label such as `&1`, which the original reader refuses (a gap since round 30; no story file has a labelled block).

**Round 33 result:** passed on attempt 1, **56k** (estimate 40 to 90k). Full suite **5930 passed, 26 skipped in 141 s**. In the full run the free-gates snapshot test went from 12.7 to **9.7 s** and the format-then-refresh test from 15.5 to **12.3 s** (still over: it also reformats the whole story). The audit test stays as it is by the owner's choice (11.0 s). The labelled-block bug above is fixed in both directions.

**Round 34** (owner: "eliminate tests for code that you don't own which you aren't customizing in any way"): removed two `ruamel` tests and two assertions on library error wording; 25k Codex tokens. **Sweep of the whole suite:** one traced full run recorded what each test reaches. No test ran only library code: 301 runs call none of our code, files or programs through the test body, and all but two of those refer to our data or declarations; both of the two test our own test setup or checker. The 443 runs that call three or fewer of our functions were reviewed by those functions. Schema tests over `pydantic` stay: they test rules we declare. The sweep reads what tests call, so a library assertion inside a larger test of ours could still be missed; a text search for common library messages found only the two removed.
