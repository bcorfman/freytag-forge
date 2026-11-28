# ChatGPT prompt: the phone and drawer problems in scene 1A

Paste everything below the line into ChatGPT Desktop. It has the project files
open, so it reads them itself. Bring the answer back to Claude Code, which
turns the chosen plan into Ringer tasks. Nothing is run or billed until the
owner approves the plan.

---

You are helping fix two narration problems in `freytag-forge`. You can read the
repository.

## What was observed

A staging smoke test of commit `94e2db4c` sent two commands in scene 1A:
"Look carefully at Josephine's phone." and then "Search for Josephine's work bag
and any clue to where she went."

1. **Phone.** In the first turn Claire picked up Josephine's phone and read the
   text on it. The second reply said "there's no sign of Josephine's phone or any
   other clue to her whereabouts."
2. **Drawer.** The second reply told the player about Claire's initials carved
   in the drawer, and its last line told the player the same thing again.

## Read first

- `AGENTS.md`, then `docs/scene-fixing-guide.md`,
  `docs/world-model-grounding.md` and the detail files it points to,
  `docs/narrator-writing-guide.md`, `docs/player-input-guide.md` and
  `docs/contributor-guide.md`.
- The smoke test's saved result: `artifacts/e2e-smoke.md` and
  `artifacts/e2e-smoke-loaded.png`. The test is the `@smoke` case in
  `frontend/e2e/scene-runtime.spec.js`.
- Evidence gathered afterwards, in `.plans/phone-drawer-diagnosis/`:
  - `replay_smoke.py`: an offline replay of both turns through the live provider
    path, with every model request faked.
  - `turn2-narrator-prompt.txt`: a second-turn narrator prompt from that replay.
    The smoke test itself saved no prompts.
  - `probe.py`, `probe-payloads.json` and `probe-replies.jsonl`: a billed replay
    of recorded requests. `probe.py` defines exactly what each arm changes. Arm M
    is the name-matching request; the others are narrator requests.
- Earlier decisions and fixes in `.plans/`. Search it for the mechanisms you
  find; `.plans/richer-narration.md`, `.plans/astra-fixes.md`,
  `.plans/1a-password-and-officer-plan.md` and
  `.plans/1a-transcript-continuity-plan.md` are part of that record. Search the
  saved run results (`artifacts/`, `bench/results/`) too.

Do not read `.plans/phone-drawer-diagnosis.md`. It holds another reader's
conclusions, and your job is to reach your own.

**Code version.** The checked-out branch is not the tested version, and some
runtime files differ. Read code and tests as of `94e2db4c`, for example
`git show 94e2db4c:storygame/runtime/item_facts.py`. If you cannot do that, say
so and say which of your conclusions depend on it.

## What to do

Establish the evidence yourself from the artifacts. Read each saved reply you
rely on, and quote it.

1. **Causes.** For each problem, trace what the narrator was given and what the
   engine added, to the code or story data responsible. Separate what is proven,
   what is likely and what is unknown. Say whether each is an engine problem, a
   story-writing problem or both. Say how far each cause reaches beyond this one
   turn, with examples.
2. **Plan.** Propose how to solve both. Prefer techniques this project has
   already shown to work, and name the precedent for each. If you propose
   something new, say what you checked and why no precedent covers it. For each
   change give:
   - exactly what changes and where;
   - what existing behavior and recorded decisions it must keep, and any
     decision it would change, flagged for the owner to approve;
   - what else it could affect, including the other problem;
   - for story text, the exact text to use. Story source is edited only with the
     story CLI, as `AGENTS.md` says.
3. **Verification.** Say which deterministic test or story check should have
   caught each problem, why the existing ones did not, and what to add. For any
   further billed replay, give the arms, the number of samples, pass rules
   written in advance, and the cost. Say what result would make us stop.

The fixes must work for any story: no story-specific branches in shared runtime
code, and no keyword or pattern scanning of narration as a runtime gate.

Recommend one route and order its steps. Write the plan's contents in your
answer. Do not edit any file, make no model or network calls, and do not run
`probe.py` without `--dry`. Where the artifacts do not settle something, say
what is missing instead of guessing.
