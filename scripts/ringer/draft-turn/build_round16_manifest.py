"""Round 16: Scene 1A delight edits P1 and P2 (approved by the owner on 2026-11-28), story data only."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story game. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>`. Never run the whole test suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Time budget: your focused runs together should stay under 150 s each.

TASK. The story owner approved new wording in Scene 1A. Make exactly these six edits. Story source may ONLY be edited with the story CLI: `... -m storygame.story_cli show <address>` prints a value and `... -m storygame.story_cli set <address> <yaml_value>` writes it (a JSON string is a valid YAML string, which is the safe way to quote apostrophes and double quotes; build the new value in Python from the current one and pass it as one argument). Never edit data/stories by hand or with an editor.

1. delivery:continuity_initiative_known.cue_text — append, after "Claire did not carve them.", one space and: In college they left notes for each other under desk drawers.
2. delivery:continuity_initiative_known.fallback_text — between "and reads the files on it." and "The card identifies", insert: Josephine always knew where Claire would look.
3. claim:k_sl_1a_b_r0.text — between "and she pockets it." and "Her laptop", insert: Josephine always knew where Claire would look.
4. claim:k_sl_1a_b_r0w.text — the same insertion as 3.
5. claim:k_sl_1a_b_r1.text — between "and a damaged recording." and "The recording warns", insert: Josephine titled the folders after their old dorm, so only Claire would read them as a message.
6. scene:1A.entry — replace the sentence "She called Josephine's name." with: She called for Josie.

Sentences are separated by exactly one space. Change nothing else in the story: no other field, no match file, no outline prose.

Then run `... -m storygame.runtime.entry_snapshots write` (it regenerates the files under data/stories/continuity-initiative/entry/). `... -m storygame.story_cli fmt --check` and `... -m storygame.runtime.entry_snapshots check` must both succeed.

TESTS. Six existing tests pin the old wording, in tests/test_1a_arrival_glance.py, tests/test_1a_drawer_words.py, tests/test_1a_kitchen_start.py and tests/test_opening_retry.py. Update their expected text to the new wording. Keep every test function and its name; do not weaken an assertion (for example, do not turn an exact comparison into a substring check). Also add ONE new parametrized test named test_1a_josephine_codes_reach_the_player to tests/test_1a_drawer_words.py: load the story package and assert that the texts at the claim and delivery addresses of edits 2, 3 and 4 contain the sentence of edit 3, and that the text of edit 5 contains its new sentence (storygame.story_source.lookup.story_text reads a value by address, or read the loaded package). It must fail on a plain assertion against the old story. Write the tests FIRST, run them against the unchanged story and confirm they fail, then edit the story.

YOU OWN ONLY: data/stories/continuity-initiative/source/scenes/1A.yaml (through the CLI), data/stories/continuity-initiative/entry/*.json (through entry_snapshots write), and the four test files named above. Do not touch tests/fixtures.

FINISH: run the four test files plus tests/test_prompt_budget.py and tests/test_cloudflare_transport.py. Write a short NOTES.md in the worktree root (what you changed, anything unexpected). Leave all changes uncommitted.

After your run, an independent check compares the loaded story with the old one and refuses ANY difference beyond the approved wording; checks the CLI format and the entry snapshots; runs your four test files against the OLD story and requires the six updated tests and your new test to fail on assertions; runs the focused tests within a time limit; and runs ruff.
"""

MANIFEST = {
    "run_name": "scene-1a-delight",
    "workdir": WORK + "/round16",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "josephine-codes",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1200,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "data/stories/continuity-initiative/source/scenes/1A.yaml",
                "data/stories/continuity-initiative/entry",
                "tests/test_1a_arrival_glance.py",
                "tests/test_1a_drawer_words.py",
                "tests/test_1a_kitchen_start.py",
                "tests/test_opening_retry.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/story_p12/check.sh",
            "verified": (
                "Josephine's private codes now reach the player in Scene 1A with exactly the approved wording, "
                "and tests pin it."
            ),
        }
    ],
}

out = Path(__file__).with_name("round16-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
