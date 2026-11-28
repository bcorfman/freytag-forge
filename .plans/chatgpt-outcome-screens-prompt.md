# ChatGPT prompt: outcome-first prototype, after the live screens

Paste everything below the line into ChatGPT Desktop. It has the project files
open, so it reads them itself. Bring the answer back to Claude Code. Nothing is
built, run or billed until the owner approves.

---

You are helping decide what to do next with a redesign of the turn pipeline in
`freytag-forge`, a story game where players type free-form commands. You can read
the repository. The latest work is uncommitted in the working tree on branch
`outcome-prototype`.

## The design and its goal

Today several parts of the engine interpret the same command separately, and
they can disagree. The proposed design is: one model call proposes an outcome,
the engine validates it, and a second model call narrates only the approved
result. The prototype path is **not built**. On 2026-11-28 we ran small live
tests ("screens") of its riskiest assumptions, using a draft first-call prompt
for screens 1, 2 and 6 and current-engine narrator prompts for screens 3 and 4.
One screen passed and four failed. We need a solution, or a well-supported
reason to stop.

## Read first

- `AGENTS.md`, then `docs/world-model-grounding.md` and the detail files it
  points to, `docs/narrator-writing-guide.md`, `docs/player-input-guide.md`,
  `docs/scene-fixing-guide.md` and `docs/contributor-guide.md`.
- `.plans/new-game-plan.md` (the source design and its stop conditions).
- In `.plans/outcome-prototype/`: `contract.md`, `evaluation.md`,
  `isolation-tests.md`, `screens-prereg.md` and `screens-results.md`. The
  analysis and recommendations in `screens-results.md` are Claude Code's.
  Reach your own.
- The test inputs: `screens/interpreter_system.txt` (the draft prompt),
  `screens/cases.json` (every command), `screens/screens.py` (prompt builder and
  scorer) and `screens/NOTES.txt` (how each setup was built).
- The evidence in `screens-run/`: `payloads.jsonl` (the exact prompts),
  `replies.jsonl` (all 272 requests and replies), `scored/results.md`,
  `scored/refusals.txt`, `scored/blind-sheet.md`, `scored/blind-key.json`,
  `scored/labels.json` and `scored/screens34.txt`.
- `packages/worldkeeper` (the world model) and `storygame/runtime/`.
- The record of earlier work in `.plans/`, starting with
  `implementation_plan.md`.

## What was observed

All runs used one model, `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, and one
version of the draft prompt. Replies within a case were usually near copies, so
the sample counts are not independent trials. Check any figure you rely on
against `replies.jsonl`.

**Screen 1, fixed things (failed).**
- "Pocket the drawer." was answered `impossible` with no change, 6 of 6.
- "Lift the back door off its hinges." produced a state change with a value the
  door does not have, not a move, 6 of 6. It is debatable whether this command
  is a move.
- The other two fixed-move commands passed. No look-at command proposed a move.

**Screen 2, two commands on one line (failed).**
- All 60 replies named the right targets. The prompt for each second command
  already stated the first command's target, so this does not show that the
  model can resolve "it".
- Two lines failed because replies used positions outside the allowed list
  ("beside", "around").

**Screen 6, earning clues (failed).**
- Every correct attempt chose its clue, 36 of 36.
- Four of six near misses also chose it, 6 of 6 each: "Turn up the truck
  radio.", "Tune the truck radio to another station.", "Examine the memory card
  for damage." and "Ask the officer for a badge number."
- On screen 1 and 2 commands, replies also chose clue conditions that were
  already in the story. "Search inside it." (the drawer) chose the one about
  searching the kitchen or back door, 6 of 6. "Pick up Josephine's phone." chose
  the one about reading a text, 3 of 6.

**Changes the world model refuses (found after the run; not in any pass rule).**
- Of 168 replies from screens 1, 2 and 6, 10 were unusable and 60 more held a
  state value the thing does not have, or travel to a thing. Examples are "on"
  for the truck radio and "examined" for the memory card. `World.set_axis`
  rejects those values.
- The draft contract drops a whole command, including its clue, if any change is
  refused. By that rule, all 24 correct radio and memory-card replies would lose
  their clue. So would three of the bad near misses. The officer clue's replies,
  including its bad near miss, held no such change.
- "Order the officers out of the house." proposed moving the player outside in
  3 of 6 replies.
- 16 replies had the player "address" the player. The draft contract allows
  that.
- `scored/post-hoc.txt` has an earlier count of 79 refused replies. It is too
  high, because it counts things the contract would not refuse that way. Use
  `scored/refusals.txt`.

**Screen 3, a drawer clue held as thing state (passed).**
- With the state, 0 of 24 replies clearly denied the gap under the drawer.
  Current-engine prompts did in 5 of 24. One reply with the state is borderline,
  and counting it would fail the screen.
- For "Examine the drawer.", 7 of 8 replies with the state described the gap or
  unevenness, although the engine's appended text states the gap right after.

**Screen 4, showing held things to the narrator (failed).**
- Without the added line, no reply mentioned the phone, so the phone problem did
  not reproduce.
- With the line, 18 of 24 mentioned the phone although neither command asked
  about it. One put it down, and one more is borderline.

**Also seen in current-engine prompts.**
- On the unmodified story, the officer recited a third-person narration sentence
  about Claire in 7 of 24 replies. We have not checked this on staging.
- Appended story text for one command says Josephine's phone "is still here -
  damaged a bit" while Claire is holding it.

**Errors in the test plan itself.**
- The evaluation's `K3` and `T1` setups do not establish Josephine's warning,
  which some tested clues need.
- The radio cases are labelled with a setup that is impossible for that clue.
  They actually ran with the memory card recovered and the warning heard. The
  card-related screen setups also add the warning.

## What the owner has already decided

- No list of player actions. No code or prompt line may name a player verb or a
  story word to decide an outcome. A design that only works after adding
  action-specific exceptions has failed.
- Shared runtime code stays story-agnostic. Facts are the only mutable truth.
  World-state logic lives in `packages/worldkeeper`. No keyword or pattern
  scanning of narration as a runtime gate.
- The command splitter stays unchanged. Commands run in order, each using its
  own turn, with one narration per typed line.
- Things that cannot move stay where they are. Today's behaviour for moving one
  is a fixed reply with no turn counted.
- The narrator creates nothing in the prototype, for now.
- The drawer-state idea and showing held things were accepted before these
  screens ran. If the evidence argues against either, say so and flag it for
  approval.
- Story source is edited only with the story CLI.
- Spending is capped in advance, and the work must have a real stopping point.
  The budget and adoption rule are in `evaluation.md`. The screens had their own
  limit of 400 requests or $1.00. They used 272 requests and $0.146. Any further
  billed run needs the owner's approval.
- The model runs on Cloudflare Workers AI. The Worker currently ignores
  `response_format` for this model (`worker/src/models.js`).

## What to do

1. **Establish the evidence.** Read the replies and prompts. Check the claims you
   rely on, and say which you confirmed, which you could not and which are
   wrong. Quote the prompt, reply or code.
2. **Establish the causes** of each problem. Separate what comes from the draft
   prompt, the proposal format, the engine's validation rules, what the world
   model can represent, the story data, the model, and the test design. Say how
   sure you are of each, and what would settle the ones you are unsure of. Check
   what free offline evidence can settle first.
3. **Recommend one route:** fix the design and test again, change part of the
   design, or stop the experiment. Judge it against the source design's stop
   conditions, and do not assume it should continue. Prefer techniques this
   project has already shown to work, and name the precedent. If you propose
   something new, say what you checked and why no precedent covers it.
4. **If the route continues,** give an ordered plan. For each change give:
   - exactly what changes and where;
   - for any prompt or story text, the exact text;
   - what behaviour it must keep, including correct attempts that already work;
   - what else it could affect, including how a wrong clue could still get
     through.
5. **Verification.** Say what offline checks come first. For any billed run,
   give the arms, the cases and sample counts, pass rules written in advance, the
   request and dollar limits, the estimated test time, and what makes us stop.
   The fix must not be tuned to the commands already used: use new near misses,
   and say how to keep some commands hidden from whoever writes the prompt. A
   pass must reflect what the full path would do, not only the one field a screen
   scores. Say what must be fixed in the evaluation before it can run.

Write player commands to the player-input guide. Write any model instructions to
the narrator-writing guide.

Write the plan's contents in your answer. Do not edit any file. Do not read files
outside the repository, except the build folder you create below. Make no model or network calls, and do not run
`screens.py run`. You may run the offline build and checks with
`PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src CLOUDFLARE_WORKER_URL=http://127.0.0.1:9/turn .venv/bin/python <script>`.
`screens.py build --out <new empty folder outside the repository>` rebuilds the
prompts and story copies, and `screens-run/refusals.py <that folder>` rechecks
the refused changes. Where the evidence does not settle something, say what is
missing instead of guessing.
