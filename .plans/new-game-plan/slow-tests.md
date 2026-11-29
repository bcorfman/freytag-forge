# Tests that take ten seconds or more (round 31)

Part of [the new game plan](../new-game-plan.md).

**Owner, 2026-11-29:** any test over 10 s is a candidate; investigate whether and how it can be sped up, then open a PR and merge it.

**Measured after round 30.** In the full run, ten tests took about 10 s or more. Alone, without a profiler, only three did; the rest roughly double when 16 workers share the machine. A throwaway version of the fixes below ran the full suite in **145 s** (179 s before), with summed test time 1,058 s (1,484 s).

**Round 31**, four Codex Luna tasks on separate files, no Workers AI calls. Estimate **260 to 480k** in all: story loading 80 to 150k; fact store 60 to 110k; World name matching 60 to 110k; one process per scene capture 60 to 110k. Each check compares the new code with the current code and passed a throwaway reference; its new-property tests fail on the unchanged code.

**None of these reduces what a test checks.** Found while building the checks, left alone: round 30's validator wrongly refuses a block text that has an anchor in front (`&a |`); it fails loudly and no story file has one. A deep `model_copy` of the fact store already fails today.
