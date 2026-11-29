"""Round 30: one YAML parser (libyaml) for story files, with the text validated first."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh`. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 4 <files>` (never the whole suite).

GOAL (the owner's words: "I only want the fast YAML parser", "I am not accepting damaged files"): PyYAML's pure-Python parser must no longer be used anywhere in storygame/ or factory/. The libyaml parser (`yaml.CSafeLoader`) is the only reader, and the text is validated BEFORE it is used. libyaml accepts some damaged text that the old parser rejected, so narrow rules reject it.

1. NEW module storygame/fast_yaml.py (not inside storygame/story_source: that package imports the story package loader, which would make an import cycle). It is the only module that calls PyYAML to read (`yaml.load`, `yaml.parse`, ...). Interface:
- At import, if `yaml.__with_libyaml__` is false or yaml has no CSafeLoader, raise ImportError with a message containing the word "libyaml".
- `class StoryYamlError(yaml.MarkedYAMLError)` for rejected text, raised with `problem=<plain reason>` and a `problem_mark=yaml.Mark(name, 0, zero_based_line, 0, None, None)`, so str(error) names the file and the line.
- `find_problem(text) -> tuple[int, str] | None`: zero-based line and reason of the first thing not allowed, else None. Rules, and ONLY these:
  a. any tab character anywhere;
  b. any byte-order mark U+FEFF anywhere;
  and, from the events of `yaml.parse(text, Loader=yaml.CSafeLoader)`:
  c. any event whose `tag` attribute is not None (explicit YAML tags, including a bare "!");
  d. a DocumentStartEvent or DocumentEndEvent with `explicit` true (--- and ... markers);
  e. a block scalar (style "|" or ">") whose header (the indicator plus any of + - 0-9, starting at `event.start_mark.index` in the text) is not followed by a space, "\\n", "\\r" or the end of text.
  If parsing events raises yaml.YAMLError, return None: the load itself then reports the real syntax error.
  Do NOT reject "?", "!", "|" or ">" in ordinary text, flow collections such as [Who?] (the story CLI writes that), anchors or aliases.
- `check(text, name="<string>")`: raise StoryYamlError if find_problem(text) returns something. It must call `find_problem` by its module-level name (the independent check replaces that function).
- `load(text, name="<string>")`: check, then load with yaml.CSafeLoader from a stream object whose `.name` is `name`, so that syntax errors name the file.

2. storygame/story_source/reader.py: one tracking loader class, `_TrackingLoader(_TrackingLoaderMixin, yaml.CSafeLoader)`. Remove `_FAST_LOADER`, `_SLOW_ONLY` and the whole fallback. For each file: read the text with `path.read_text(encoding="utf-8")`, call `fast_yaml.check(text, str(path))`, then parse from a stream named str(path). Keep line numbers, duplicate-key records and diagnostic names as they are. A rejected file is an L1.syntax diagnostic like any other syntax error.

3. Replace every other pure-Python PyYAML READ (`yaml.safe_load`) in storygame/ and factory/ with `fast_yaml.load`, passing the file path as `name` when there is one. They are in: story_cli.py, story_package/loader.py, audit.py, story_source/lock.py, story_source/examples.py, story_source/parity.py, story_cmds/cmd_set.py, story_cmds/cmd_fmt.py, and factory/stations/wiring.py (there it is inside a script written as a string: update that script's import too). Pass text, not a stream. Existing `except yaml.YAMLError` clauses keep working. Leave `yaml.safe_dump` (writing) alone. Leave storygame/story_source/yamlio.py alone: it is a different library (ruamel) used to rewrite files without losing formatting.

4. storygame/story_cmds/cmd_new.py `_used_ids` only READS ids, yet it loads every file with the slow ruamel `load_document`. Use `fast_yaml.load` there. Keep `load_document` for documents that get rewritten.

5. storygame/story_cmds/cmd_fmt.py: today a file ruamel cannot parse makes `fmt --check` crash with a traceback. Instead, print one line to stderr naming the file's relative path and the error, add the path to the `refused` list, and go on to the next file. The command then exits 1. Keep the signature and return shape of `format_source_tree`.

TESTS, in tests/story_source/test_reader.py (the only test file you may change):
- delete `test_fast_and_slow_loaders_have_the_same_results` (there is no second loader any more) and rewrite `test_broken_yaml_keeps_python_error_wording_and_file` so it checks that the diagnostic is L1.syntax and names the file and the line, not the old parser's wording, under a name that says so;
- for EACH of rules a to e, a small test through `require_story_source().read_source_tree` that expects an L1.syntax diagnostic. Each must be able to fail alone: for a and b put the character inside a quoted string, where nothing else would reject it. The independent check switches off one rule at a time and requires a test here to fail on its assertion;
- one test that a file with [Who?], "Stop!" in prose, "a|b" in a quoted string, an anchor with an alias, and a normal block scalar after non-ASCII text is accepted;
- one test that the ruamel writer's output (storygame.story_source.yamlio.dumps_document) for strings containing a tab, U+FEFF and "!" is accepted and reads back equal.
No test may be skipped.

FINISH: run tests/story_source, tests/test_entry_snapshots.py, tests/test_factory_stations.py, the tests/test_audit*.py and tests/test_story_package*.py files and tests/test_architecture_boundaries.py; run `-m storygame.story_cli fmt --check` and `-m storygame.runtime.entry_snapshots check`; run ruff check and ruff format on your changed files. Change no story data. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run an independent check compares your reader with the original pure-Python reader on tens of thousands of damaged files (nothing the old one rejects may be accepted, except "?" inside [ ] or {{ }}; whatever is accepted must read identically), on thousands of documents written by the story CLI's writer (all must be accepted unchanged), and on every story file.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round30",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "fastyaml",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "storygame/fast_yaml.py",
                "storygame/story_source/reader.py",
                "storygame/story_source/lock.py",
                "storygame/story_source/examples.py",
                "storygame/story_source/parity.py",
                "storygame/story_cli.py",
                "storygame/story_cmds/cmd_fmt.py",
                "storygame/story_cmds/cmd_new.py",
                "storygame/story_cmds/cmd_set.py",
                "storygame/story_package/loader.py",
                "storygame/audit.py",
                "factory/stations/wiring.py",
                "tests/story_source/test_reader.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/fastyaml/check.sh",
            "verified": "Only libyaml reads story files; damaged text is refused before use; CLI output is accepted.",
        }
    ],
}

out = Path(__file__).with_name("round30-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
