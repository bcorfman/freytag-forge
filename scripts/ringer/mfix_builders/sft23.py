import os

from common import *

# SFT23: convert one scene at a time to the consolidated form. A sentence the scene says word for word in two or more
# places moves into one scene `lines:` entry and every place reads `$lines.<id>`. The compiled story must not change.
SCENES = ["1A", "1B", "2A", "2B", "2C", "3A", "3B", "3C"]

SPEC_T = r'''TASK SFT23-{S} (owner-approved 2026-12-15: "convert the other scenes"; free, no model or network call). Convert scene {S} of the Continuity Initiative story to the consolidated form. Scene 1C was converted earlier in the same way (see its `lines:` block in data/stories/continuity-initiative/source/scenes/1C.yaml and how its texts read `$lines.<id>`).

WHAT TO DO. In scene {S}'s two source files (data/stories/continuity-initiative/source/scenes/{S}.yaml and {S}.match.yaml) find every sentence of 7 or more words that the scene says word for word in two or more places, outside the `lines:` block (a "repeat"). Move each repeat into ONE scene line and make every place read `$lines.<id>`. A repeat is a whole sentence, or a whole field value that appears twice. If a sentence ends in a closing quotation mark that belongs to the speech, take the sentence without the stray quote only if the line text still reads exactly the same where it is used; otherwise take the whole quoted speech as one line. Skip a repeat only when the story CLI cannot address the place that holds it or the text spans several lines (a line value must be one single line); say which ones you skipped and why in your final message.

THE COMPILED STORY MUST NOT CHANGE. The package built from the edited source must equal the package built from HEAD, byte for byte: same text, same spaces, same order. Each reference `$lines.<id>` is replaced by the text of its line, so a sentence boundary space stays where it was (for example a field `A. B.` where A repeats becomes `$lines.a B.`). A line may itself use other lines, catalog variables ($player is Kristin, $theorist is Brandon, $friend is Michelle, $secret_system is JANUS) and catalog terms. Never type a literal character name: where the source uses `$player` or another variable, keep it. Never write a new sentence, never reword, never fix a typo or a space: copy the text exactly.

HOW. Story source is edited ONLY with the story CLI: `.venv/bin/python -m storygame.story_cli --story continuity-initiative <command>`. Read `--help`, and read storygame/story_cli.py and storygame/story_cmds/cmd_set.py (`_parse_address`, `_find_record`, `_locate`) first. `show <address>` prints the authored text of a place; `set scene:{S}.lines.<id> '<text>'` creates a line; `set <address> '<text>'` changes a place (an address looks like `reveal:<id>.variants.r1.text`, `claim:<id>.aliases[0]`, `beat:<id>.say[0].text`; the record kind and id come from the YAML you read). For long text call the CLI from a Python subprocess with a list of arguments so no shell quoting touches the text (write that driver script OUTSIDE the repository, in /tmp, and do not leave any file of yours in the repository). Before each `set` run `show` on the address to confirm it, and after a batch of edits compare the compiled package to HEAD's (see THE CHECK). Name each line by its ROLE in the scene, never by its content, ending in the lowercase scene id (for example `guard_closes_in_{s}`); ids match ^[a-z][a-z0-9_]*$ and are unique in the scene. Do not edit any other scene, the catalog, any code, any test, the plan, the entry snapshots or any frozen request file. Do NOT run `sync_derived` or `entry_snapshots`: because the compiled package does not change they need no update, and the check proves it.

THE CHECK (run it yourself as you work; it prints why it fails). Compare packages like this:
  git archive HEAD data | tar -x -C /tmp/head-{S}  (once)
  .venv/bin/python -c "import sys;from pathlib import Path;from storygame.story_package.loader import load_story_package;sys.stdout.write(load_story_package(Path(sys.argv[1])).model_dump_json())" <story dir>  for HEAD's copy (/tmp/head-{S}/data/stories/continuity-initiative) and for ours (data/stories/continuity-initiative); the two outputs must be identical.
It also needs: at least 60 percent of the repeats gone (a scan of the source counts the repeat occurrences left against HEAD's), every line you define used in two or more places, `names --check`, `fmt --check` and `sync_derived --check` clean, the frozen request files unchanged, and no file changed except scenes/{S}.yaml and scenes/{S}.match.yaml.

FINAL MESSAGE: how many repeats were found, how many converted, and each one skipped with the reason.
'''

CHECK_T = r'''bad=$(git status --porcelain --untracked-files=all | grep -v -E "data/stories/continuity-initiative/source/scenes/{S}(\.match)?\.yaml" || true)
[ -z "$bad" ] || { echo "only the two {S} source files may change: $bad"; exit 1; }
if git diff --quiet HEAD -- data/stories/continuity-initiative/source/scenes/{S}.yaml data/stories/continuity-initiative/source/scenes/{S}.match.yaml; then echo "scene {S} source has not changed"; exit 1; fi
rm -rf $W/head && mkdir -p $W/head && git archive HEAD data | tar -x -C $W/head
cat > $W/dump.py <<'PYEND'
import sys
from pathlib import Path
from storygame.story_package.loader import load_story_package
sys.stdout.write(load_story_package(Path(sys.argv[1])).model_dump_json())
PYEND
$PY $W/dump.py $W/head/data/stories/continuity-initiative > $W/out/head.json
$PY $W/dump.py data/stories/continuity-initiative > $W/out/now.json
cmp $W/out/head.json $W/out/now.json || { $PY - $W/out/head.json $W/out/now.json <<'PYEND'
import sys
a = open(sys.argv[1], encoding="utf-8").read()
b = open(sys.argv[2], encoding="utf-8").read()
i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
print("the compiled package changed. first difference at character", i)
print("HEAD:", a[max(0, i - 120):i + 160])
print("NOW :", b[max(0, i - 120):i + 160])
PYEND
exit 1; }
echo "compiled package identical to HEAD"
cat > $W/scan.py <<'PYEND'
import re
import subprocess
import sys

import yaml

scene = sys.argv[1]
base = "data/stories/continuity-initiative/source/scenes/"


def strings(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from strings(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from strings(v, f"{path}[{i}]")


def sents(t):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z$"])', t) if len(s.split()) >= 7]


def repeats(texts):
    cnt = {}
    for text in texts:
        d = yaml.safe_load(text)
        d.pop("lines", None)
        d.pop("terms", None)
        for _p, s in strings(d):
            for x in sents(s):
                cnt[x] = cnt.get(x, 0) + 1
    return sum(v for v in cnt.values() if v >= 2)


names = [f"{scene}.yaml", f"{scene}.match.yaml"]
head = [subprocess.run(["git", "show", "HEAD:" + base + n], capture_output=True, text=True, check=True).stdout for n in names]
now = [open(base + n, encoding="utf-8").read() for n in names]
before, after = repeats(head), repeats(now)
print(f"scene {scene}: repeat occurrences before {before}, after {after}")
assert before > 0, "HEAD has no repeats in this scene: nothing to convert"
assert after <= 0.4 * before, f"too many repeats left: {after} of {before} (need 60 percent gone)"
raw = "\n".join(now)
lines = yaml.safe_load(now[0]).get("lines") or {}
assert lines, "no scene lines were defined"
for key in lines:
    used = raw.count("$lines." + key)
    assert used >= 2, f"line {key} is used {used} time(s): a line must be shared by two or more places"
for ref in set(re.findall(r"\$lines\.([a-z][a-z0-9_]*)", raw)):
    assert ref in lines, f"$lines.{ref} is not defined"
print(f"{len(lines)} lines defined, each used at least twice")
PYEND
$PY $W/scan.py {S}
# the source fingerprint (entry/fingerprint.json) hashes the source text, so it is stale after any source edit even when the package is identical: rewrite it, then prove nothing else moved, the orchestrator applies the eight patches without that file and rewrites it once
timeout 600 $PY -m storygame.runtime.sync_derived > $W/out/sync.log 2>&1 || { tail -20 $W/out/sync.log; echo "sync_derived failed"; exit 1; }
moved=$(git status --porcelain --untracked-files=all | grep -v -E "data/stories/continuity-initiative/(source/scenes/{S}(\.match)?\.yaml|entry/fingerprint\.json)" || true)
[ -z "$moved" ] || { echo "sync_derived changed files beyond the two {S} source files, so the compiled story or a frozen request changed: $moved"; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { cat $W/out/fmt.log; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { cat $W/out/names.log; exit 1; }
''' + DRY_SAME

tasks = []
for scene in SCENES:
    key = "sft23-" + scene.lower()
    spec = SPEC_T.replace("{S}", scene).replace("{s}", scene.lower())
    check = CHECK_T.replace("{S}", scene)
    allowed = "^data/stories/continuity-initiative/source/scenes/" + scene + "(\\.match)?\\.yaml$|^data/stories/continuity-initiative/entry/fingerprint\\.json$"
    m = manifest(key, spec, check, allowed, "Scene " + scene + " repeats moved into scene lines; compiled package byte-identical to HEAD.", [], 3600, 4)
    t = m["tasks"][0]
    t["key"] = key
    tasks.append(t)
    os.makedirs(f"/home/bcorfman/dev/ringer-work/{key}", exist_ok=True)
    open(f"/home/bcorfman/dev/ringer-work/{key}/{key}.fast.sh", "w").write(FAST_CHECK)
big = {"run_name": "m-fixes-sft23", "repo": REPO, "workdir": "/home/bcorfman/dev/ringer-work/sft23", "max_parallel": 4, "worktrees": True, "tasks": tasks}
for t in tasks:
    t["workdir"] = None
    del t["workdir"]
os.makedirs("/home/bcorfman/dev/ringer-work/sft23", exist_ok=True)
json.dump(big, open(f"{REPO}/scripts/ringer/mfix-sft23-manifest.json", "w"), indent=2)
