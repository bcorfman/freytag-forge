from light import *

# Owner, 2026-12-17: the bench judges read nine legacy files (plot.md, storylets.md, ...) that moved to a frozen
# test copy when the story became compiled source. Build the judges' canon from the loaded story package instead.
SPEC = r'''TASK CANON (no real model or network call; judge tests use stubbed fetch). BUG: the bench judges build their "canon" by reading plot.md, storylets.md, storylet-routes.yaml, pacing.yaml and world.yaml from the story folder. Since the story became compiled source (data/stories/continuity-initiative/source/...), those files no longer exist there (a frozen copy lives in tests/fixtures/parity/continuity-initiative/legacy and must NOT be used or edited). Every bench run therefore ends with "ENOENT ... plot.md" and every replicate is marked failed. Three Node files each hold their own copy of the reader: bench/judge-canon.mjs (packageCanon, canonForInput), bench/continuity-judge.mjs (packageCanon with extraSceneIds) and bench/fact-tracking-judge.mjs (packageCanon with extraSceneIds).

THE CHANGE (this is ONE change: judge canon is built from the loaded story package instead of nine files):
1. New Python module bench/package_canon.py. `package_canon(package_path, scene_id, extra_scene_ids=())` loads the package with `storygame.story_package.loader.load_story_package(Path(package_path))` and returns a dict with exactly the keys scene_id, plot, storylets, routes, pacing, world (all strings except scene_id), built ONLY from the loaded objects (no file reads of the nine legacy names):
   - plot: for the scene, then each extra scene (de-duplicated, order kept, the scene itself first and never twice), one block `## Scene <id> - <objective>` followed by that scene's `prose` text (package.scenes[i].prose is the authored plot text for the scene) and then its scene metadata essentials as short labelled lines: objective, situation (if the metadata has it), pressure (if any). A block for scene 1A must not contain the text `## Scene 1B`.
   - storylets: for the primary scene only, each storylet of package.storylets whose scene_id matches, rendered `### <id> - <title>` then each `sections` entry as `**<name>** <text>` plus its earliest/target/latest turn.
   - routes: for the primary scene only, the matching entries of package.storylet_routes.storylets rendered as readable text (e.g. their model_dump_json or a compact `key: value` listing; one line or short block per route).
   - pacing: the primary scene's ScenePacing line (min_turns, nudge_after_turns, handoff_after_turns) plus the story budget_seconds.
   - world: the package world as JSON text (package.world.model_dump_json) or a readable summary of its locations, characters and items; any non-empty text that names them is acceptable.
   An unknown scene id raises ValueError naming it. Add `python -m bench.package_canon --package <path> --scene <id> [--extra <id> ...]` that prints the dict as JSON to stdout (exit 0), and prints the error to stderr and exits 2 on an unknown scene.
2. New shared Node file bench/package-canon.mjs exporting `packageCanon(sceneId, packagePath, extraSceneIds = [])`. It runs the Python module with child_process.execFileSync (no shell): python executable = process.env.BENCH_PYTHON, else <repo>/.venv/bin/python if that file exists, else "python3", where <repo> is the parent of the bench folder (use import.meta.dirname); set env PYTHONPATH to `<repo>:<repo>/packages/worldkeeper/src` joined with any existing PYTHONPATH; pass --package as resolve(packagePath) so a relative path keeps working from the current directory; parse the JSON and return it. If the Python call fails, throw an Error whose message includes the Python stderr (never swallow it).
3. bench/judge-canon.mjs, bench/continuity-judge.mjs and bench/fact-tracking-judge.mjs: delete each file's own reader (plot.md reading and the sceneBlock helper where it becomes unused) and call/re-export the shared packageCanon so their exported names and signatures stay as they are today (judge-canon.mjs still exports packageCanon and canonForInput; continuity-judge.mjs and fact-tracking-judge.mjs still export packageCanon(sceneId, packagePath, extraSceneIds = [])). The continuity and fact-tracking judges only send `{scene_id, plot}` to the model today; keep that. In canonForInput the branch for an input with no package_path (it calls sceneCanon from frontend/e2e/roleplay-judge.js) is left as it is.
No file under bench/ other than these three judge files, the two new files and their tests may change. Do not touch frontend/, data/, tests/fixtures/, the story source, or any prompt text.

TESTS FIRST (see each fail for the stated reason before the code; say what each first failure was):
 Python, new file tests/test_bench_package_canon.py (hermetic, real package at data/stories/continuity-initiative, no network):
 - test_package_canon_has_plot_for_the_selected_scene_only: for "1B", plot contains "## Scene 1B" and not "## Scene 1C" and not "## Scene 1A".
 - test_package_canon_extra_scenes_add_their_plot_blocks_in_order: scene "1A" with extras ("1B", "1B", "1A") gives plot containing "## Scene 1A" then "## Scene 1B", each exactly once, 1A first.
 - test_package_canon_storylets_routes_pacing_world_are_not_empty: for "1A" each of storylets, routes, pacing, world is a non-empty string; storylets contains "SL-1A-A"; pacing contains the scene's handoff_after_turns number as it is loaded (read it from the package in the test, do not hardcode).
 - test_package_canon_cli_prints_json_for_a_scene: run `python -m bench.package_canon --package data/stories/continuity-initiative --scene 1A` with subprocess (sys.executable, cwd repo root, env PYTHONPATH as the check sets it), exit 0, stdout parses as JSON with scene_id "1A".
 - test_package_canon_unknown_scene_is_an_error: ValueError for "9Z" naming it; and the CLI exits 2.
 - test_package_canon_never_reads_the_legacy_file_names: with the working copy of the story folder, a source scan finds none of the strings "plot.md", "storylets.md", "storylet-routes.yaml", "pacing.yaml", "world.yaml" in bench/package_canon.py, bench/package-canon.mjs, bench/judge-canon.mjs, bench/continuity-judge.mjs or bench/fact-tracking-judge.mjs (read those files as text; compare after reading, so this test file's own strings do not trip it).
 Node: update the existing bench/judge-canon.test.mjs, bench/continuity-judge.test.mjs and bench/fact-tracking-judge.test.mjs IN PLACE where an assertion pins old content of the legacy plot text (for example a phrase that existed only in plot.md): replace it with an assertion that holds for the new canon (for example `## Scene 1A` present, `## Scene 1B` absent, a phrase you read from the 1A plot text the new canon returns). Keep every test name. Add to bench/judge-canon.test.mjs: a test titled "package canon comes from the loaded story package, not legacy files" asserting the canon for "1B" at the relative package path has non-empty plot, storylets, routes, pacing and world, and that `existsSync("data/stories/continuity-initiative/plot.md")` is false.
Old tests that pin the old behaviour are updated, never deleted without a replacement. Time each new pytest test and say in your final message if any takes over 10 seconds; Node tests that spawn Python may take a few seconds each and that is fine.

shard timing: tests/shard_durations.json gets a row for tests/test_bench_package_canon.py (its measured seconds, two decimals, same format as the other rows, keys kept in the file's existing order style).

Edit only: bench/package_canon.py, bench/package-canon.mjs, bench/judge-canon.mjs, bench/continuity-judge.mjs, bench/fact-tracking-judge.mjs, bench/judge-canon.test.mjs, bench/continuity-judge.test.mjs, bench/fact-tracking-judge.test.mjs, tests/test_bench_package_canon.py, tests/shard_durations.json, and (only if a test there pins the old reading) tests/test_bench.py. Run targeted tests with `-n 0`: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_bench_package_canon.py tests/test_bench.py` and `node --test bench/judge-canon.test.mjs bench/continuity-judge.test.mjs bench/fact-tracking-judge.test.mjs bench/escalation-judge.test.mjs bench/jev-judge.test.mjs`. Your whole job must finish within about 25 minutes.
'''
names = ["test_package_canon_has_plot_for_the_selected_scene_only",
         "test_package_canon_extra_scenes_add_their_plot_blocks_in_order",
         "test_package_canon_storylets_routes_pacing_world_are_not_empty",
         "test_package_canon_cli_prints_json_for_a_scene",
         "test_package_canon_unknown_scene_is_an_error",
         "test_package_canon_never_reads_the_legacy_file_names"]
CHECK = r'''timeout 400 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_bench.py tests/test_bench_package_canon.py > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
timeout 300 node --test bench/judge-canon.test.mjs bench/continuity-judge.test.mjs bench/fact-tracking-judge.test.mjs bench/escalation-judge.test.mjs bench/jev-judge.test.mjs > $W/out/node.log 2>&1 || { tail -60 $W/out/node.log; exit 1; }
grep -E "(tests|pass|fail) [0-9]+$" $W/out/node.log || true
grep -q "package canon comes from the loaded story package, not legacy files" bench/judge-canon.test.mjs || { echo "missing node test: package canon comes from the loaded story package, not legacy files"; exit 1; }
for f in bench/judge-canon.mjs bench/continuity-judge.mjs bench/fact-tracking-judge.mjs; do
  grep -q "plot\.md" $f && { echo "$f still reads plot.md"; exit 1; }
  grep -q "package-canon" $f || { echo "$f does not use the shared package-canon.mjs"; exit 1; }
done
[ -f bench/package-canon.mjs ] || { echo "bench/package-canon.mjs missing"; exit 1; }
node -e '
import("./bench/judge-canon.mjs").then(({ packageCanon, canonForInput }) => {
  const c = packageCanon("1A", "data/stories/continuity-initiative");
  for (const k of ["plot","storylets","routes","pacing","world"]) if (!c[k] || !c[k].length) { console.error("empty " + k); process.exit(1); }
  if (!c.plot.includes("## Scene 1A") || c.plot.includes("## Scene 1B")) { console.error("plot block wrong"); process.exit(1); }
  const d = canonForInput({ scene_id: "1A", package_path: "data/stories/continuity-initiative" });
  if (d.scene_id !== "1A" || !d.plot.includes("## Scene 1A")) { console.error("canonForInput wrong"); process.exit(1); }
  console.log("canon ok", Object.fromEntries(Object.entries(c).map(([k, v]) => [k, String(v).length])));
});' || { echo "end-to-end canon smoke failed"; exit 1; }
[ -z "$(git status --porcelain -- data frontend packages tests/fixtures)" ] || { echo "files outside this task changed"; exit 1; }
'''
light("canon", SPEC, CHECK,
      r"^bench/(package_canon\.py|package-canon\.mjs|judge-canon\.mjs|continuity-judge\.mjs|fact-tracking-judge\.mjs|judge-canon\.test\.mjs|continuity-judge\.test\.mjs|fact-tracking-judge\.test\.mjs)$|^tests/(test_bench_package_canon|test_bench)\.py$|^tests/shard_durations\.json$",
      "The bench judges build their canon from the loaded story package", names)
