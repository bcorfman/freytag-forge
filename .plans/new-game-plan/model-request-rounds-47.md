# The model's request, rounds 47a to 47c

Part of [the new game plan](../new-game-plan.md). 2026-11-30, local branch `draft-turn-request`, not
pushed. [Rulings](../outcome-prototype/contract.md#request-rulings). No model call.

| Round | Work | Result | Codex tokens |
|---|---|---|---|
| 47a | `World`: `scene_view`, `custody`, `areas_by_closeness` | passed, attempt 1 | 64k |
| 47b | `storygame/runtime/draft_request.py`: the whole request, sent by the new turn | passed, attempt 1 | 110k |
| 47c | Real reply-format text, no condition names, trimmed text | worker's files correct; **failed on my check** (it compared against untrimmed text). The corrected check passed on the same files | 62k |
| 47d | Grounding guide: no relations, `held_by` for held things; pressure that repeats the goal left out | passed, attempt 1 | 56k |

**My faults:** the 47b brief wrote notes where model text belonged, and the worker copied them; it
pointed a seat's side at the moved thing, not the destination; and it was written before I read the
[prompt rules](../../docs/world-model-grounding/prompt-inputs.md), so it sent relations and gave a
holder as a "place" (fixed in 47d).

**Grounding rules the new request does not follow, by design or still to weigh:**
- "Give only what the command refers to": the new path sends the whole view and never reads the
  command ([contract](../outcome-prototype/contract.md#isolation)).
- "Show state guidance only for named things": `can_be` is on every thing and person, since the model
  needs the legal values and the request does not read the command. The guide records that this once
  made replies change states the story never touched. Measure it in M2.
- "The place is the authored placement text while still true": the request sends the parent's name.

**Open:**
- **Owner, 2026-11-30:** "you still need to be aggressive about applying only the instructions
  regarding that scene and, if possible, the user's commands." The trimming design is proposed to the
  owner; **not built, awaiting a yes.**
  Added by the owner: "the state of the items should apply" (a rule only about closed items is left
  out when nothing here is closed). Triggers therefore read current state: a seat with a free place, a
  thing that can change hands, a place that can be reached now (a shut way alone does not count),
  a thing that has a state to change.
- The instruction lines are untested wording, and there are **29 sent every turn**.
  [fun.md §13](../outcome-prototype/fun.md#13-model-instruction-text) says the screens showed failures
  at fifteen. Weigh this before the text is frozen for M1.
- The request now feeds the model words that do not bind (1B's shown text says "bench").
- The scene pressures are the goal again or a rewording of it, so no scene has a separate pressure.
- The request is data; turning it into the model's messages belongs to the live-model step. It lists
  additions and commitments, which are refused until E6 and E11.
- 1B's authored goal reads "Josephines" (no apostrophe).

**Size:** about 5,500 to 6,900 characters of compact JSON before 47d, roughly 1,400 to 1,700 tokens
(a guess, not counted by a model).

Final run after 47d, nightly tests included: 6155 passed, 34 skipped, 4 expected failures;
Worldkeeper 299; ruff clean. Frontend unchanged.

**Tokens:** 292k against 150 to 300k. **Used about 5.06 million of 7.5; about 2.44 million left.**
