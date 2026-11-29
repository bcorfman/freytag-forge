"""Round 17: the handoff must not repeat the earned card find (a defect in round 16's own edit)."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story game. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>`. Never run the whole test suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120).

PROBLEM. In Scene 1A the sentence "Josephine always knew where Claire would look." is a reward for finding the memory card by hand (claims k_sl_1a_b_r0 and k_sl_1a_b_r0w). It was also added to delivery:continuity_initiative_known.fallback_text, the game's own handoff. That handoff can still play after the player has already found the card (it waits only for the files to be read), so the player would read the sentence twice.

TASK.
1. TEST FIRST. In tests/test_1a_drawer_words.py: remove the "delivery:continuity_initiative_known.fallback_text" case from the parametrize list of test_1a_josephine_codes_reach_the_player (keep its other cases and assertions), and add test_1a_handoff_does_not_repeat_the_card_find, which asserts that JOSEPHINE_KNEW_SENTENCE is not in that fallback text. Run it against the unchanged story and confirm it fails on a plain assertion.
2. Then remove the sentence (and one adjoining space) from delivery:continuity_initiative_known.fallback_text, so that "and reads the files on it. The card identifies" reads continuously. Story source may ONLY be edited with the story CLI: `... -m storygame.story_cli show <address>` prints a value and `... -m storygame.story_cli set <address> <yaml_value>` writes it (a JSON string is a safe quoted YAML string; build it in Python from the current value). Never edit data/stories by hand.
3. Run `... -m storygame.runtime.entry_snapshots write`. `... -m storygame.story_cli fmt --check` and `... -m storygame.runtime.entry_snapshots check` must succeed.

YOU OWN ONLY: data/stories/continuity-initiative/source/scenes/1A.yaml (through the CLI), data/stories/continuity-initiative/entry/*.json (through entry_snapshots write), and tests/test_1a_drawer_words.py. Change nothing else.

FINISH: run tests/test_1a_drawer_words.py and tests/test_1a_arrival_glance.py. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run, an independent check compares the loaded story with the old one and refuses any difference but this one; checks the CLI format and entry snapshots; runs your test file against the OLD story and requires your new test to fail on an assertion; runs focused tests within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "scene-1a-delight",
    "workdir": WORK + "/round17",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "handoff-no-repeat",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 900,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "data/stories/continuity-initiative/source/scenes/1A.yaml",
                "data/stories/continuity-initiative/entry",
                "tests/test_1a_drawer_words.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/story_p1fix/check.sh",
            "verified": "The game's handoff no longer repeats the sentence a player earns by finding the card.",
        }
    ],
}

out = Path(__file__).with_name("round17-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
