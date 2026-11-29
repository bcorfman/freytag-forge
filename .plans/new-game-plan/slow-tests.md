# Tests that take ten seconds or more (round 31)

Part of [the new game plan](../new-game-plan.md).

**Owner, 2026-11-29:** any test over 10 s is a candidate; investigate whether and how it can be sped up, then open a PR and merge it.

**Measured after round 30.** In the full run, ten tests took about 10 s or more. Alone, without a profiler, only three did; the rest roughly double when 16 workers share the machine. A throwaway version of the fixes below ran the full suite in **145 s** (179 s before), with summed test time 1,058 s (1,484 s).

**Round 31**, four Codex Luna tasks on separate files, no Workers AI calls. Estimate **260 to 480k** in all: story loading 80 to 150k; fact store 60 to 110k; World name matching 60 to 110k; one process per scene capture 60 to 110k. Each check compares the new code with the current code and passed a throwaway reference; its new-property tests fail on the unchanged code.

**None of these reduces what a test checks.** Found while building the checks, left alone: round 30's validator wrongly refuses a block text that has an anchor in front (`&a |`); it fails loudly and no story file has one. A deep `model_copy` of the fact store already fails today.

**Round 31 result:** story loading (64k, attempt 1), fact store (51k, attempt 1) and one-call captures (88k, attempt 2) passed. World name matching was recorded **failed** after two attempts (139k), **my check's fault**: it counted calls to a method and assumed the caching sat outside it. With the check counting the actual walks, it passed on the worker's unchanged files. In all **343k** (estimate 260 to 480k).

**Round 32**, estimate **40 to 90k**: the deep `model_copy` of the fact store (owner: "yes, fix it and include it in the same PR"), and two fixes from my review: round 31's validator cost grew with the square of the file size (8 times the largest story file: 0.047 s before, 0.274 s after), and two unused command options.
