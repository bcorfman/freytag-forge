# One fast YAML parser, validated first (rounds 29b and 30)

Part of [the new game plan](../new-game-plan.md).

**Owner, 2026-11-29:** "I only want the fast YAML parser"; "Remove the slow fallback, but I am not accepting damaged files - this needs to be solved"; then yes to (1) only the fast parser and (2) validating the YAML in advance. Also: every test over 10 s is a candidate to speed up, and when that is done, one PR is opened and merged.

**Round 29b** (the comparison test that always skipped) passed on attempt 1: 20.5k Codex tokens against 15 to 30k. The full suite then passed (5905 passed, 26 skipped, 196 s) and the branch was pushed.

**A fault in round 29, found 2026-11-29:** its fallback let `a: [x?]` through, which the original reader rejects. Its sampling did not include such text.

**What the measurements showed (offline):**
- Without a fallback, the C parser accepted 5,419 of 400,000 damaged samples that the old parser rejects. The format check (`story_cli fmt --check`, run by CI) fails on 5,383 of them. The other 36 are `?` inside brackets, which the CLI itself writes. The format check does not run when a story is loaded.
- So the reader validates first: no tab, byte-order mark, tag, `---` or `...` marker, or block-text header run into other text. On 800,000 fresh samples, nothing accepted read differently, and the only extra acceptance was `?` inside brackets. No story file is rejected. This is sampling, not a proof.
- All three CLI write commands restore the file if the reader refuses their write.

**Round 30**, one Codex Luna task, no Workers AI calls: estimate **100 to 200k**. Before launch a throwaway version passed the check; the hidden checks failed on the unchanged tree and on a version that accepts tabs; each rule switched off made a repository test fail.

**Slow tests, from the throwaway version:** only the CLI beat-position test is limited by YAML (47.5 to 27.2 s in the full run; the full run 196 to 179 s). The other nine over 10 s spend their time elsewhere (profiled): 18 prompt-capture subprocesses; `World` name matching in the three budget audits; engine turns, with a fact index rebuilt on every change, in the snapshot, corpus and frozen-prompt tests; and ruamel rewrites in the rename test. None of those was changed in round 30. **Correction:** that was my misreading, not the owner's decision; the work on every test over 10 s continues.

**Result (2026-11-29):** passed on attempt 2, **123k tokens** (estimate 100 to 200k). Attempt 1 had no repository test that failed with the tag rule off. Applied: full suite **5912 passed, 26 skipped in 179 s** (326 s before round 29); Worldkeeper 269; ruff and both story gates clean. Every runtime that reads a story installs PyYAML from the lock file (CI and Railway; the Cloudflare worker is JavaScript); the locked Linux wheel has libyaml, and importing without it now fails loudly. Staging was then deployed from the merge (`c18955a0`); the deploy step passes only once staging reports healthy on that commit, so the app starts with the new reader there.

**Where PyYAML's Python parser is still used:** `scripts/review_risk.py` and some tests and test helpers, none of which read story files for the game. **Another pure-Python parser stays:** ruamel loads every file that `fmt`, `set`, `rename` and `new` rewrite, because the fast parser cannot keep comments and formatting. That is part of why the rename test takes about 10 s.

**Left alone:** for a file `fmt --check` cannot read, it prints the real error and then also the older "value changed, not written" line.
