# The model's request, rounds 47a to 47c

Part of [the new game plan](../new-game-plan.md). 2026-11-30, local branch `draft-turn-request`, not
pushed. [Rulings](../outcome-prototype/contract.md#request-rulings). No model call.

| Round | Work | Result | Codex tokens |
|---|---|---|---|
| 47a | `World`: `scene_view`, `custody`, `areas_by_closeness` | passed, attempt 1 | 64k |
| 47b | `storygame/runtime/draft_request.py`: the whole request, sent by the new turn | passed, attempt 1 | 110k |
| 47c | Real reply-format text, no condition names, trimmed text | worker's files correct; **failed on my check** (it compared against untrimmed text). The corrected check passed on the same files | 62k |

**My faults behind 47c:** the 47b brief wrote notes where model text belonged, and the worker copied
them. It also pointed a seat's side at the moved thing, not the destination.

**Size:** about 5,500 to 6,900 characters of compact JSON at the scene entries checked, roughly
1,400 to 1,700 tokens (a guess, not counted by a model).

**Open:** the instruction lines are untested wording. The request is data; turning it into the model's
messages belongs to the live-model step. It lists additions and commitments, which are refused until
E6 and E11. 1B's authored goal reads "Josephines" (no apostrophe).

Final run, nightly tests included: 6152 passed, 34 skipped, 4 expected failures, and one failure (the
new test file's missing timing entry; added, and its test then passed). Worldkeeper 299; ruff clean.
Frontend unchanged.

**Tokens:** 236k against 150 to 300k. **Used about 5.01 million of 7.5; about 2.49 million left.**
