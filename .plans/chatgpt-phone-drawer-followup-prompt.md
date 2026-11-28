# ChatGPT prompt: scene 1A phone and drawer fix, after the first build

Paste everything below the line into ChatGPT Desktop. It has the project files
open, so it reads them itself. Bring the answer back to Claude Code, which
turns the chosen plan into Ringer tasks. Nothing is run or billed until the
owner approves the plan.

---

You are helping finish a fix for two narration problems in `freytag-forge`. The
first version is built but stopped before shipping. You can read the repository.

## The original problems

A staging smoke test of commit `94e2db4c` sent two commands in scene 1A:
"Look carefully at Josephine's phone." and then "Search for Josephine's work bag
and any clue to where she went."

1. **Phone.** After Claire picked up Josephine's phone and read it, the second
   reply said there was no sign of the phone.
2. **Drawer.** The second reply told the player about Claire's initials carved
   in the drawer, then its last line told the player again.

## What the owner has already decided

- When matching a command to last turn's clue, ignore character names, character
  aliases and personal pronouns. Do not ignore group names or every entity name.
- Remove the drawer and initials material from scene 1A's always-visible text.
- The new drawer cue is: "Claire's initials, CJD, are newly carved into a drawer
  of Josephine's workstation. Claire did not carve them."
- Do not show carried items in every narrator prompt for now.

If your evidence argues against one of these, say so and flag it for approval.

## Current state

The work is uncommitted on branch `phone-drawer-fix`, based on `94e2db4c`. Read
the working tree for the new code. Use `git show 94e2db4c:<path>` for the old
code.

These are Claude Code's findings. Treat them as claims to check. They come from
offline runs with faked model replies, so none of them shows how the live
narrator behaves.

- The recorded bag command no longer puts "(meaning the Josephine's phone)" on
  the narrator's player line.
- In an offline replay of the two smoke turns, the bag-turn narrator prompt has
  no carving text, and the new cue appears once after the narration. That prompt
  also does not mention the phone, although the state still shows Claire
  holding it.
- One turn after the new cue, these commands each get "(meaning the drawer)":
  "Do not open the back door.", "Ask what Frank did.", "Do not leave." and
  "Ask if she did it." They did not with the new matcher and the old cue. No
  reveal was selected and the memory card was not recovered.
- One turn after the phone text, "Call Josephine." and "Search the house." each
  get "(meaning the Josephine's phone)". Claude Code infers that the old code did
  this too but did not replay these two on it.
- In an in-memory trial that also ignored `do does did not don't didn't is are
  was were be been have has had can could will would should`, the four drawer
  commands became plain. "Search beneath CJD.", "Search the initials beneath."
  and three gap follow-ups still resolved to the drawer. The trial did not cover
  the phone commands or any test file.
- The default test suite passed on the uncommitted tree: 5,415 passed and 26
  skipped. Ruff, story format and snapshot checks passed.
- Not checked: whether the carving sentences still in scene 1A's second outline
  beat (1A.2) ever reach a narrator prompt. The final fantasy-setting cue tests
  were not rerun on the old code.

The earlier plan has a stop rule: if unrelated word matches remain, stop and
design a typed reference proposal instead of growing a list of ignored words.

## Read first

- `AGENTS.md`, then `docs/scene-fixing-guide.md`,
  `docs/world-model-grounding.md` and the detail files it points to,
  `docs/narrator-writing-guide.md`, `docs/player-input-guide.md` and
  `docs/contributor-guide.md`.
- `.plans/phone-drawer-fix-plan.md`. The "Implementation record" is the current
  state. The sections from "Recommendation" on are the earlier proposal. Any
  recommendation in the record is Claude Code's; reach your own.
- `storygame/runtime/recent_cue.py` and `tests/test_recent_cue_*.py`, plus the
  rest of the working-tree diff.
- `.plans/phone-drawer-fix-evidence/`: `after_cue.py` (commands after the new
  cue), `after_phone.py` (commands after the phone text), `filler_trial.py`,
  `acceptance_probe.py`, their saved `.out.txt` files, and `replay-after.json`.
  The old-cue comparison output was not saved.
- `.plans/phone-drawer-diagnosis/`: the first investigation's offline replay,
  rebuilt prompt and saved billed probe replies. Do not read
  `.plans/phone-drawer-diagnosis.md`.
- Earlier decisions and fixes in `.plans/`, including
  `.plans/1a-transcript-continuity-plan.md` and
  `.plans/1a-password-and-officer-plan.md`. Search it for anything about how a
  command is matched to an earlier clue or object.

You may run the evidence scripts, which fake every model reply. Run them with
`PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src .venv/bin/python <script>`.

## What to do

1. **Check the findings.** Verify each claim you rely on, and say which you
   confirmed, which you could not and which are wrong. Quote the output or code.
2. **Find the full reach.** Establish why these false matches happen and how far
   they go. Check other 1A clues and other scenes, using commands written to the
   player-input guide. Also settle the 1A.2 question above.
3. **Plan the next step.** Say what has to change before this branch can ship,
   what can wait, and whether shipping a partial fix is acceptable. Address the
   stop rule directly, including what a typed reference design would be and
   whether it is needed now. Prefer techniques this project has already shown to
   work, and name the precedent. If you propose something new, say what you
   checked and why no precedent covers it. For each change give:
   - exactly what changes and where;
   - what behavior it must keep, especially the follow-ups that should still
     resolve to the right object;
   - what else it could affect;
   - for story text, the exact text. Story source is edited only with the story
     CLI.
4. **Verification.** Say which deterministic tests would catch these false
   matches without listing only the commands above, and give commands to hold
   back from the implementer. Then say what the pending live screen should change,
   given what is now known. For any billed run, give the arms, the number of
   samples, pass rules written in advance, the cost and what would make us stop.
   Say how long the proposed test runs will take.

The fixes must work for any story: no story-specific branches in shared runtime
code, and no keyword or pattern scanning of narration as a runtime gate.

Recommend one route and order its steps. Write the plan's contents in your
answer. Do not edit any file, make no model or network calls, and do not run
`probe.py` without `--dry`. Where the evidence does not settle something, say
what is missing instead of guessing.
