"""Round 32: deep model_copy on the fact store, and two fixes from the round 31 review."""

import json
from pathlib import Path

from build_round31_manifest import HEAD, WORK, task

SPEC_E = HEAD.replace("making a measured speed-up with NO change in behaviour", "fixing one bug") + """
BUG: `FactStore().model_copy(deep=True)` raises "FactStore.__deepcopy__() missing 1 required positional argument: 'memo'". Pydantic's model_copy calls `self.__deepcopy__()` with no argument, but the override in storygame/runtime/facts.py requires `memo`.
FIX: give `memo` a default of None and use a new dict when it is None. Change nothing else about copying (the memo behaviour and the version number stay as they are).
You own storygame/runtime/facts.py and tests/test_fact_store_index.py; both must change. FIRST add a test that a deep model_copy works and is independent of the original in both directions, run it, and see it fail with that error; then fix. The independent check runs your tests against the old facts.py and requires that failure.
RUN: tests/test_fact_store_index.py, tests/test_runtime*.py, tests/test_knowledge*.py, tests/test_factory_carry_matrix.py, tests/test_architecture_boundaries.py.
"""

SPEC_F = HEAD + """
TASK: two fixes. You own storygame/fast_yaml.py and factory/stations/prompt_snapshot.py (both must change), and may change tests/test_factory_prompt_snapshot.py.
1. storygame/fast_yaml.py `find_problem`: its search for "---" or "..." at a line start walks line by line and, for every line, calls text.find for six kinds of line break, scanning the rest of the file each time for the kinds that are absent. The cost grows with the square of the file size. Replace that loop with ONE compiled regular expression with the same meaning: "---" or "..." at the start of the text or right after \\n, \\r, \\x85, \\u2028, \\u2029 or \\ufeff. `find_problem` must return exactly what it returns today for every text.
2. factory/stations/prompt_snapshot.py `_command` still has `beat` and `list_beats` choices that nothing uses since a scene is captured in one call. Make its parameters exactly `scene, *, package, capture_dir` (capture_dir required) and delete the dead branches.
RUN: tests/story_source, tests/test_factory_prompt_snapshot.py, tests/test_architecture_boundaries.py.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round32",
    "max_parallel": 2,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        task("slow-e", SPEC_E, ["storygame/runtime/facts.py", "tests/test_fact_store_index.py"], "A deep model_copy of the fact store works."),
        task(
            "slow-f",
            SPEC_F,
            ["storygame/fast_yaml.py", "factory/stations/prompt_snapshot.py", "tests/test_factory_prompt_snapshot.py"],
            "The validator's cost grows with file size, and the dead command options are gone.",
        ),
    ],
}

if __name__ == "__main__":
    out = Path(__file__).with_name("round32-manifest.json")
    out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print(out)
