from common import *

# SFT25: converting 1A and 3C to scene lines broke tests that resolve RAW source text with the catalog only
# (bench overrides in bench/core.py; tests/test_3c_families_offer_arm.py and friends call resolve_source_text).
# `$lines.<id>` is not a catalog variable, so resolution raised "unknown story variable $lines.x". The tool must
# understand scene lines, the way the loader (resolve_story_variables in variables.py) already does.
SPEC = r'''TASK SFT25 (free, no model or network call; tooling fix with tests). Only this one Ringer run is going; use `-n 0` for targeted runs.

PROBLEM. storygame/story_source/variables.py: `resolve_source_text(value, catalog)` resolves `$variables` in RAW source text (the text of a scene or match YAML file) with the catalog only, keeping the YAML layout, for the bench override tool (bench/core.py, around line 451) and for tests (tests/test_3c_families_offer_arm.py calls it directly on 3C.yaml). A scene source file may now define a top-level `lines:` mapping of single-line texts and other strings in that scene file or its `.match.yaml` file may read `$lines.<id>` (the loader's `resolve_story_variables` in the same module already expands them: see the `scene_match` / `local_values = {**values, "lines": line_values}` code). `resolve_source_text` does not know `lines`, so on a converted scene it raises VariableError "unknown story variable $lines.<id>". Today only scenes 1C, 1B, 2A, 2B, 2C, 3A, 3B use lines; 1A and 3C are about to, and then bench overrides on 1A and the 3C tests fail.

FIX.
1. `resolve_source_text(value, catalog, lines=None)`: a new optional argument `lines`, a mapping of line id to line text (the scene's `lines`). When `lines` is None, use the text's OWN top-level `lines` mapping if it parses as a YAML mapping that has one (so a scene file resolves by itself); otherwise there are none. `$lines.<id>` is then replaced by the line text with the catalog variables inside it resolved too, and with any `$lines.<other>` inside it resolved (lines may use other lines; keep the loader's behaviour and its error for an unknown id, a cycle, or a non-string line). The existing protection of the `from:` sequences and every other behaviour stay as they are. After expansion the top-level `lines:` block of the same text is REMOVED from the returned text (every reference has been expanded in place, so keeping the definitions would make each line's text appear one extra time; cut exactly the block's text span, from the `lines:` key to the end of its value, and keep everything else byte for byte). A text without a `lines:` block, or with no `$lines.` reference and no block, returns exactly what it returns today.
2. bench/core.py (the override code that calls resolve_source_text, around line 451): when the override target is a scene file (`source/scenes/<S>.yaml`) or its match file (`source/scenes/<S>.match.yaml`), pass the scene's `lines` (read from `source/scenes/<S>.yaml` in the effective package; none if the file has no `lines`). Nothing else about the override changes. A replacement `old` that now occurs more than once (because a sentence lives in a shared line used in several places) still raises the existing "must occur exactly once" error; do not change that rule.
3. Tests, exact names, written FIRST and seen to fail on their assertion before the fix (say what the first failure was), in a NEW file tests/test_resolve_source_text_lines.py, each under 10 s:
- test_a_scene_file_resolves_its_own_lines_and_drops_the_block (a small scene-like YAML text with a `lines:` block, one line using a catalog variable and another line, referenced twice from a record: the result has the expanded text in both places, no `lines:` key, every other character unchanged; the result still parses as YAML).
- test_a_match_file_takes_the_lines_it_is_given (a match-like text with a reference and no block, resolved with `lines=` the scene's mapping).
- test_text_without_lines_is_resolved_exactly_as_before (a text with a catalog variable and no block: same output as before the change; a `$lines.missing` reference with no definition still raises VariableError).
- test_the_bench_override_reads_text_that_lives_in_a_scene_line (build a small temporary story package copy the way tests/test_bench.py builds its effective package for an override, or call the bench override function on a temp copy of the real continuity-initiative package: set a scene line on a temp copy of source/scenes/2A.yaml via direct file edit, point a record at it with `$lines.<id>`, and apply an override whose `old` is a text that occurs once in the resolved file; the override applies and the file loads).
Follow the style of tests/test_bench.py for the temporary package. Keep every existing test passing: run tests/test_bench.py, tests/story_source/ , tests/test_3c_families_offer_arm.py, tests/test_3c_families_offer_probe.py, tests/test_3c_recall_live.py and tests/test_3c_surface_binding.py.
New test file: also let `.venv/bin/python -m storygame.runtime.sync_derived` run once at the end so tests/shard_durations.json lists it.
Edit only: storygame/story_source/variables.py, bench/core.py, tests/test_resolve_source_text_lines.py, tests/shard_durations.json. No story source, no other file.
'''
names = [
    "test_a_scene_file_resolves_its_own_lines_and_drops_the_block",
    "test_a_match_file_takes_the_lines_it_is_given",
    "test_text_without_lines_is_resolved_exactly_as_before",
    "test_the_bench_override_reads_text_that_lives_in_a_scene_line",
]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "storygame/story_source/variables\.py|bench/core\.py|tests/test_resolve_source_text_lines\.py|tests/shard_durations\.json|scripts/mutation_exemptions/sft25\.json" || true)
[ -z "$bad" ] || { echo "unexpected changed files: $bad"; exit 1; }
timeout 900 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_bench.py tests/story_source tests/test_3c_families_offer_arm.py tests/test_3c_families_offer_probe.py tests/test_3c_recall_live.py tests/test_3c_surface_binding.py tests/test_resolve_source_text_lines.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
timeout 600 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
'''
allowed = ("^storygame/story_source/variables\\.py$|^bench/core\\.py$|^tests/test_resolve_source_text_lines\\.py$"
           "|^tests/shard_durations\\.json$")
m = manifest("sft25", SPEC, CHECK, allowed, "resolve_source_text and the bench override understand scene lines; bench and 3C tests still pass.", names, 3000, 8)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2400 ] || { echo \"check took $((end-start)) s, budget 2400 s\"")
assert "budget 2400 s" in task["check"]
task["check_timeout_s"] = 2700
write("sft25", m)
