from common import *
FILES = ["storygame/story_cmds/cmd_rename.py"]
SPEC = r'''TASK SF3C (owner-approved 2026-12-15, screenplay-form consolidation, decision 8): one-time rename of the content-named item id `blanket_stencils` to the role id `captive_numbers`, through the story CLI only. Only the id changes: no text, name, alias, placement text or any other value.
STEPS (in this order):
1. Run, on its own line:
   .venv/bin/python -m storygame.story_cli --story continuity-initiative rename entity:blanket_stencils captive_numbers
   It must return 0. It rewrites catalog.yaml (the items key) and four lines of scenes/1C.yaml (the items list, the placements key and the H variant's entities and reach). Do not edit any YAML file by hand. Note: `item:blanket_stencils` is NOT a valid address; `entity:` is.
2. Run `.venv/bin/python -m storygame.runtime.entry_snapshots write`, then `.venv/bin/python -m storygame.runtime.sync_derived` (this regenerates entry/1C.json, entry/fingerprint.json and the EXPECTED_SCHEMA_HASH pin in tests/test_package_view_scope.py; nothing else should change).
3. Update the id literal only, in tests that pin it: tests/test_richer_1c.py (the mapping near line 18 and the placement assertion near line 60) and tests/test_late_scene_repro.py (the alias-to-id mapping near lines 145-147). Find any other test that names `blanket_stencils` with `grep -rn --include="*.py" blanket_stencils tests` and update only the id. Do not change any assertion's meaning.
4. Run `.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check` and `... names --check`; both must pass.
NO NEW TESTS: this is a migration; the check proves it. Do not edit storygame/ or scripts/.
Edit only: data/stories/continuity-initiative/source/catalog.yaml and scenes/1C.yaml (through the CLI), data/stories/continuity-initiative/entry/1C.json and entry/fingerprint.json (regenerated), tests/test_package_view_scope.py (regenerated pin), tests/test_richer_1c.py, tests/test_late_scene_repro.py, and another test only if it names the old id.
''' + "\n" + impact(FILES, ["blanket_stencils"])
names = []
CHECK = r'''grep -rq --include="*.py" "blanket_stencils" tests && { echo "a test still names blanket_stencils"; exit 1; } || true
grep -rq --include="*.yaml" "blanket_stencils" data/stories/continuity-initiative/source && { echo "the source still names blanket_stencils"; exit 1; } || true
bad=$(git status --porcelain -- storygame scripts packages .plans || true)
[ -z "$bad" ] || { echo "no code or plan file may change: $bad"; exit 1; }
rm -rf $W/head && mkdir -p $W/head && git archive HEAD data | tar -x -C $W/head
cat > $W/dump.py <<'EOF'
import sys
from pathlib import Path
from storygame.story_package.loader import load_story_package
sys.stdout.write(load_story_package(Path(sys.argv[1])).model_dump_json())
EOF
$PY $W/dump.py $W/head/data/stories/continuity-initiative > $W/out/head.json
$PY $W/dump.py data/stories/continuity-initiative > $W/out/now.json
$PY - $W/out/head.json $W/out/now.json <<'EOF'
import sys
head = open(sys.argv[1], encoding="utf-8").read()
now = open(sys.argv[2], encoding="utf-8").read()
assert "captive_numbers" not in head, "captive_numbers already occurs in the HEAD package"
assert "blanket_stencils" not in now, "the new package still holds blanket_stencils"
assert now.replace("captive_numbers", "blanket_stencils") == head, "the package changed by more than the id"
print("package identical after substituting the id back")
EOF
$PY - $W/head/data/stories/continuity-initiative/entry data/stories/continuity-initiative/entry <<'EOF'
import json
import sys
from pathlib import Path
head, now = Path(sys.argv[1]), Path(sys.argv[2])
def norm(value):
    if isinstance(value, dict):
        return {key: norm(item) for key, item in value.items()}
    if isinstance(value, list):
        return sorted((norm(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    return value
for path in sorted(head.glob("*.json")):
    if path.name == "fingerprint.json":
        continue
    old = path.read_text(encoding="utf-8")
    new = (now / path.name).read_text(encoding="utf-8")
    if path.name == "1C.json":
        assert norm(json.loads(new.replace("captive_numbers", "blanket_stencils"))) == norm(json.loads(old)), "entry/1C.json changed by more than the id (fact order may differ; content may not)"
    else:
        assert new == old, f"entry/{path.name} changed"
print("entry snapshots: only the id changed")
EOF
''' + DRY_SAME + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { cat $W/out/fmt.log; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { cat $W/out/names.log; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 8 tests/test_richer_1c.py tests/test_late_scene_repro.py tests/test_package_view_scope.py tests/test_entry_snapshots.py tests/test_1c_clock.py tests/test_world_placements.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^data/stories/continuity-initiative/source/catalog\\.yaml$|^data/stories/continuity-initiative/source/scenes/1C\\.yaml$|^data/stories/continuity-initiative/entry/(1C|fingerprint)\\.json$|^tests/test_.*\\.py$"
write("sf3c", manifest("sf3c", SPEC, CHECK, allowed, "blanket_stencils is renamed captive_numbers through the story CLI; the compiled package and entry/1C.json equal HEAD's after substituting the id back; frozen requests byte-identical; sync_derived --check clean.", names, 2400, 8))
