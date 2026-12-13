# Story-data pins audit (2026-12-13)

Question: which tests break when the story changes, and which of those breaks are plain counts or sets that one reviewed file could hold?

Evidence (git history, 129 commits since 2026-11-01 that edited `data/stories/continuity-initiative`):
- 95 of the 129 also changed tests. Pin-like assert lines (`len(...) == N`, `== {...}`, `== (...)`) were rewritten 161 times in 59 files.
- Most often rewritten: `tests/test_markdown_story_package.py` (22 pin lines, 33 commits), `tests/test_bench_item_facts.py` (19), `tests/test_design_review_fixtures.py` (11), `tests/test_knowledge_projection.py` (11), `tests/test_protected_entities.py` (10), `tests/test_richer_1c.py` (10), `tests/test_drawer_state.py` (5).

Sorted (after reading each pin's setup):
- **Story-universe pins computable from the package alone (move to one golden file):** storylet count (`test_markdown_story_package`, rewritten 22 times alone), unique source-link count (same file), knowledge-entry count (`test_richer_1c`), the set of scenes with knowledge candidates (`test_markdown_story_package`).
- **Pins that need hand-built test state (stay in their tests):** eligible / candidate / reveal-universe sizes in `test_design_review_fixtures`; `test_spine_expected_reveals` (already compares to a committed, generated expectation).
- **Intent tests with a story-specific expected value (stay as tests):** `test_bench_item_facts`, `test_drawer_state`, `test_pipeline_eval`, `test_1a_gap_pointer`, `test_richer_2b`, term-to-knowledge sets in `test_knowledge_projection`. They state behaviour; a story edit that changes the value should make a human re-read the test.
- **Not story pins at all:** `test_protected_entities` and `test_required_storylet_closure` use temporary or synthetic stories.

Honest size: only four values move, because most rewrites are intent tests or need hand-built state. The storylet count alone accounts for 22 of the 161 rewritten lines, so one reviewed file removes the most frequent break and shows every story-universe count change in one diff.

Built as Ringer task t22: `tests/golden/continuity_universe.json`, computed by `scripts/story_golden.py` (`--check`, `--write`), compared by one test that prints a per-key diff and the refresh command.
