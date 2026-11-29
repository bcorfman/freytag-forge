"""Round 31: speed up the work behind the tests that take ten seconds or more, without checking less."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

HEAD = f"""You are a Python 3.12 engineer making a measured speed-up with NO change in behaviour. Your current working directory is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>` (never the whole suite). Three other workers share this machine: use at most -n 4.

An independent check runs your code beside the current code on many generated inputs and requires the same answers. Never reduce what an existing test checks. No test you add may be skipped. Finish by running the tests named below and ruff check and ruff format on your files, write a short NOTES.md in the worktree root, and leave all changes uncommitted.
"""

SPEC_A = HEAD + """
TASK: story loading is slow. You own exactly these, and all must change: storygame/fast_yaml.py, storygame/story_source/__init__.py, storygame/story_source/compiler.py, storygame/story_cmds/cmd_new.py, tests/story_source/test_cmd_new.py.

1. storygame/fast_yaml.py `find_problem` must return EXACTLY what it returns today for every text, but be cheaper.
   - It finds tabs and byte-order marks by looping over every character in Python twice. Use `text.find`.
   - It then parses every text a second time to get events. Return None early, without parsing events, ONLY when there is no tab or byte-order mark AND the text cannot produce an event problem: (a) no "!" (a tag needs one); (b) no "---" or "..." at the start of a line (a line starts at the beginning of the text or after \\n, \\r, \\x85, \\u2028, \\u2029 or \\ufeff); (c) no "|" or ">" followed by any of + - 0-9 and then something other than space, \\n, \\r or end of text; AND (d) not both "&" and ("|" or ">") in the text, because for an anchored block scalar the event starts at the anchor, and today's header rule then applies there (keep that behaviour exactly, even though it looks odd).
   - When there IS a tab or byte-order mark, keep today's path: an unparseable text still returns None, so the real syntax error is reported.
2. storygame/story_source/compiler.py `compile_source_tree` reads the whole tree twice: once inside `check_source_tree` and again in `_read_validated`. Read it ONCE and validate that tree. In storygame/story_source/__init__.py add a function `check_read_tree(tree, reader_diagnostics) -> list[Diagnostic]` with the validation half of `check_source_tree`; `check_source_tree` becomes read plus that function. The compiler imports it inside the function (the package imports the compiler). Call `read_source_tree` in the compiler through a module-level import. Delete `_read_validated`. Compiled packages and SourceError diagnostics must be identical to today's.
3. storygame/story_cmds/cmd_new.py `_write_and_check` calls `check_source_tree` and then `compile_source_tree`, which checks again and raises SourceError with the same diagnostics, handled the same way. Remove the separate check. Command output, exit codes and file restoring must be identical.
4. tests/story_source/test_cmd_new.py: `test_new_beat_at_turn_passes_compiled_position_for_every_story_scene` loops over all 9 scenes in one test. Split it with `pytest.mark.parametrize` into one case per scene, reading the scene list from story.yaml at collection time. Keep the same function name and the same checks.

TESTS: tests/story_source, tests/test_story_package*.py, tests/test_architecture_boundaries.py, tests/test_entry_snapshot_errors.py, and `-m storygame.story_cli fmt --check`.
"""

SPEC_B = HEAD + """
TASK: the game's fact store, storygame/runtime/facts.py, does too much work. You own storygame/runtime/facts.py and tests/test_fact_store_index.py; both must change. Behaviour must be identical: contents, `matching` results and their order (keep sorting by `fact.key`, including any error that raises today), and the `version` number after every operation.

1. Every add, discard, remove or pop on `asserted` rebuilds the whole index. Index by predicate and then subject, and update only the changed fact with a method named `_reindex(self, fact)`. Bulk set operations and assigning `asserted` may still call `_rebuild_index`.
2. `matching` sorts on every call (millions of calls). Cache each sorted answer in a private attribute named `_sorted`, a dict keyed by (predicate, subject or None). A change must drop BOTH the (predicate, subject) and the (predicate, None) entries; a rebuild drops all.
3. `__deepcopy__` deep-copies every Fact, but Fact is frozen and holds only strings. Return a new store of the same type with its own new set holding the SAME Fact objects, record it in `memo[id(self)]` (two references to one store must stay one copy), and keep today's version number: today the copy's `version` is the original's version PLUS ONE. Keep the signature `__deepcopy__(self, memo)`. Do not change `clone` or `model_copy`.

TESTS to add to tests/test_fact_store_index.py with small stores of at most 5 facts: (i) after `matching(p)` and `matching(p, s)` have both been asked, one add and one retract are reflected in BOTH answers; (ii) a deep copy and its original change independently, in both directions. The independent check breaks each of these and requires a test in this file to fail on an assertion. You may update existing tests there that inspect the old private index layout, without weakening what they check.

RUN: tests/test_fact_store_index.py, tests/test_knowledge*.py, tests/test_runtime*.py, tests/test_narration_corpus.py, tests/test_entry_snapshots.py, tests/test_world_*.py, tests/test_architecture_boundaries.py.
"""

SPEC_C = HEAD + """
TASK: matching a name in the world is slow. You own packages/worldkeeper/src/worldkeeper/model.py and a NEW test file packages/worldkeeper/tests/test_name_index.py (this is world logic, so its tests live in that package and must not import storygame).

1. `_ancestors(kinds, kind)` is recomputed millions of times. Add `WorldSchema.ancestors(kind)`, cached per schema instance, returning a frozenset; kinds never change after the schema is built. Use it where `World` asks about a kind. Keep the `_ancestors` function.
2. `World._matching_ids(name)` walks every entity and builds every name form on every call. Move the building into a method `_name_index(self)` returning a dict from each normalized name form to the list of matching entity ids, in the same order and without duplicates, covering exactly today's forms: names and aliases (declared and wk_alias facts), owner possessives, "X floor" and "floor of X" for areas, "X's hand" and "X's hands" for characters. `_matching_ids` normalizes the query, looks it up and returns a new list.
3. Cache the index on the World instance ONLY when the backend has a `version` attribute that is not None (the game's store raises it on every change). The cache is valid only while the backend is the SAME OBJECT and has the same version: another backend with an equal version number must not reuse it. Without a version, build on every call, as today. Set up the cache attribute in `World.__init__`.
`resolve` and every other public answer must be identical to today's.

TESTS in the new file: with a small schema and a backend subclass of MemoryBackend that raises a `version` number on each assert and retract, resolve a name, add an alias, resolve the alias; also that retracting it stops it resolving; and that a plain MemoryBackend follows changes too. The independent check makes the index never rebuild and requires a test in this file to fail on an assertion.

RUN: packages/worldkeeper/tests, tests/test_draft_*.py, tests/test_world_*.py, tests/test_architecture_boundaries.py.
"""

SPEC_D = HEAD + """
TASK: factory/stations/prompt_snapshot.py `capture_scene` starts one `python -m bench prompt` process to list beats, then one more per capture, and each spends about a second loading. Capture a whole scene in ONE process. You own bench/cli.py, factory/stations/prompt_snapshot.py and tests/test_factory_prompt_snapshot.py (all must change); you may add one line about the new flag to bench/README.md.

1. bench/cli.py: add `prompt --capture-dir DIR`. It writes `<scene>.entry.txt` and one `<scene>.beat-<beat id>.txt` per beat of the scene (the beats `--list-beats` lists, in that order) into DIR, creating it, and prints each written file name on its own line. Each file's content must be byte-identical to what `prompt --scene S [--beat B] --text` prints today (use one shared function for the text). It honours --package and --variation. A beat that fails today must still fail the whole command with the same message and a non-zero exit. The other prompt modes print exactly what they print today.
2. `capture_scene` keeps its signature, runs exactly one command through `run` (same cwd, capture_output, text and timeout arguments, `--package` when given), passes the output folder as an absolute path (the command runs in another directory), raises SnapshotError as today, and returns the sorted written names taken from the command's output.
3. tests: update the fake runner and the tests that expect one command per capture. Keep every behaviour they check. Keep `test_real_bench_snapshot_round_trip_and_detects_baseline_edit` doing the same real work with the real runner.

RUN: tests/test_factory_prompt_snapshot.py, tests/test_bench*.py, tests/test_factory_line.py, tests/test_architecture_boundaries.py.
"""


def task(key, spec, ownership, verified):
    return {
        "key": key,
        "task_type": "code-fix",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=medium"],
        "max_attempts": 2,
        "timeout_s": 1800,
        "check_timeout_s": 600,
        "expect_files": ["NOTES.md"],
        "ownership": ownership,
        "spec": spec,
        "check": f"sh {WORK}/grader/slow/check_{key[-1]}.sh",
        "verified": verified,
    }


MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round31",
    "max_parallel": 4,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        task(
            "slow-a",
            SPEC_A,
            [
                "storygame/fast_yaml.py",
                "storygame/story_source/__init__.py",
                "storygame/story_source/compiler.py",
                "storygame/story_cmds/cmd_new.py",
                "tests/story_source/test_cmd_new.py",
            ],
            "Story loading gives the same results with one read and a cheaper validator.",
        ),
        task(
            "slow-b",
            SPEC_B,
            ["storygame/runtime/facts.py", "tests/test_fact_store_index.py"],
            "The fact store answers as before without rebuilding or deep-copying everything.",
        ),
        task(
            "slow-c",
            SPEC_C,
            ["packages/worldkeeper/src/worldkeeper/model.py", "packages/worldkeeper/tests/test_name_index.py"],
            "World name matching answers as before, from an index rebuilt only when facts change.",
        ),
        task(
            "slow-d",
            SPEC_D,
            [
                "bench/cli.py",
                "bench/README.md",
                "factory/stations/prompt_snapshot.py",
                "tests/test_factory_prompt_snapshot.py",
            ],
            "A scene's prompt captures are byte-identical and take one process.",
        ),
    ],
}

if __name__ == "__main__":
    out = Path(__file__).with_name("round31-manifest.json")
    out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print(out)
