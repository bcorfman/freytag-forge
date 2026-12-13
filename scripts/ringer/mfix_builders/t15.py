from common import *
SPEC = r'''TASK (two small helper scripts that let a Ringer spec and check start from facts instead of the worker's search). Both are stdlib-only Python 3.12 with `from __future__ import annotations`, typed, short functions, run as `.venv/bin/python scripts/<name>.py ...`; print plain text; exit 0 unless stated.
A. scripts/impact_scan.py: finds the tests that mention the code a change touches (motivation: two Ringer tasks failed on tests that pin a list of a record's fields or a set of story ids that the worker never searched for).
  Usage: `impact_scan.py --files PATH [PATH ...] [--names NAME ...] [--base GITREF] [--tests-only] [--max-lines N]`.
  - Names: the given --names plus, for every given .py file, the names it defines at module level or in classes (class names, function names, dataclass/annotated field names) that are ADDED OR CHANGED relative to --base (default: all names when no --base). Use `ast` on the old and new text (old text via `git show BASE:path`; an untracked/new file counts every name as added). Drop names shorter than 5 characters and the dunder names.
  - Scan every `tests/**/*.py` plus `tests/**/*.json` for whole-word matches (`\bNAME\b`), inside string literals and code alike. Output: first a line `impact scan: N test files mention M names`, then for each test file (sorted) `tests/x.py: NAME1, NAME2` followed by up to --max-lines (default 3) lines `  <lineno>: <stripped line, at most 120 chars>` per file, preferring lines where several names occur or where the name sits in a list/tuple/set/dict literal (those are the "pinned lists").
  - `--tests-only` prints only the sorted test file paths, one per line (no header), so a script can pass them to pytest.
  - A name that matches more than 40 test files is reported once as `broad name: NAME (K files)` and excluded from the per-file output, to keep the result readable.
B. scripts/context_pack.py: an outline of source files for a worker's spec (motivation: workers spend their first minutes on orientation calls).
  Usage: `context_pack.py PATH [PATH ...] [--symbols NAME ...]`.
  For each file print `== path (N lines)` then one line per top-level class, function and method: `<start>-<end> <kind> <qualified name>(<arguments as written, shortened to 80 chars>)` plus the first line of its docstring after ` - ` when there is one. With --symbols, print only those names and, for each, its full source text with line numbers instead of the one-line outline (a missing symbol prints `missing symbol: NAME` and makes the exit code 1). A non-.py file prints `== path (N lines)` only. Output must be deterministic.
NEW TESTS (exact names, two new files tests/test_impact_scan.py and tests/test_context_pack.py, built on tmp_path git repositories where git is needed; assert exact output lines):
- test_impact_scan_lists_the_tests_that_mention_an_added_name  (impact_scan)
- test_impact_scan_ignores_unchanged_names_when_a_base_is_given
- test_impact_scan_prefers_lines_with_a_list_literal
- test_impact_scan_tests_only_prints_sorted_paths
- test_impact_scan_reports_a_broad_name_once
- test_context_pack_outlines_classes_functions_and_methods
- test_context_pack_symbols_prints_numbered_source_and_flags_a_missing_symbol
- test_context_pack_is_deterministic_and_handles_non_python_files
Add a row for each new test file to tests/shard_durations.json. Add one short paragraph to docs/agent-workflow-guide.md at the end of "Working rules": use `impact_scan.py` before writing a spec that changes a model, record or id list, and `context_pack.py` to embed a file outline in a spec. Time every new test; report any over 10 seconds.
'''
names=["test_impact_scan_lists_the_tests_that_mention_an_added_name","test_impact_scan_ignores_unchanged_names_when_a_base_is_given","test_impact_scan_prefers_lines_with_a_list_literal","test_impact_scan_tests_only_prints_sorted_paths","test_impact_scan_reports_a_broad_name_once","test_context_pack_outlines_classes_functions_and_methods","test_context_pack_symbols_prints_numbered_source_and_flags_a_missing_symbol","test_context_pack_is_deterministic_and_handles_non_python_files"]
CHECK = r'''# real use on this repository: the scan must find the tests that pin the draft record's fields
$PY scripts/impact_scan.py --files storygame/runtime/draft_record.py --names pressure_moment_sent --max-lines 2 > $W/out/scan.log 2>&1 || { cat $W/out/scan.log; exit 1; }
grep -q "tests/test_draft_record.py" $W/out/scan.log || { cat $W/out/scan.log; echo "scan missed tests/test_draft_record.py"; exit 1; }
$PY scripts/context_pack.py storygame/runtime/draft_pressure.py > $W/out/pack.log 2>&1 || { cat $W/out/pack.log; exit 1; }
grep -q "pressure_moment_for" $W/out/pack.log || { cat $W/out/pack.log; echo "outline missed pressure_moment_for"; exit 1; }
'''
allowed="^scripts/impact_scan\\.py$|^scripts/context_pack\\.py$|^tests/test_impact_scan\\.py$|^tests/test_context_pack\\.py$|^tests/shard_durations\\.json$|^docs/agent-workflow-guide\\.md$"
write("t15", manifest("t15", SPEC, CHECK, allowed, "impact_scan finds tests that mention changed names and context_pack outlines files; both tested and used on real files.", names, 3000))
