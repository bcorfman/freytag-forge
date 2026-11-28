"""Post-hoc: which proposals would the world model refuse? Run from the repository root:
python .plans/outcome-prototype/screens-run/refusals.py BUILD_DIR   (BUILD_DIR from screens.py build)"""
import json, sys
from collections import Counter
from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
sys.path.insert(0, ".plans/outcome-prototype/screens")
import screens

package = load_story_package(Path(sys.argv[1]) / "story-both")
run = Path(".plans/outcome-prototype/screens-run")
rows = [r for r in map(json.loads, open(run / "replies.jsonl")) if r["sample"] != 0 and r["screen"] in (1, 2, 6)]
def set_axis(entity, value):
    state = RuntimeState.bootstrap(package)
    return world_for(package, state.facts).set_axis(entity, value)
for entity, value in [("truck_radio", "on"), ("truck_radio", "comparing broadcasts"), ("memory_card", "examined"),
                      ("back_door", "off hinges"), ("josephine_drawer", "open")]:
    result = set_axis(entity, value)
    print(f"World.set_axis({entity}, {value!r}) ok={result.ok} {getattr(result, 'reason', '')}")
cases = {c["id"]: c for c in json.load(open(run.parent / "screens/cases.json"))["screen6"]["cases"]}
unusable, refused, grant, lost = Counter(), Counter(), Counter(), Counter()
for r in rows:
    ok, _, why, value = screens.sample_result(r, r)
    name = r["case"] + ("" if r["piece"] is None else f".{r['piece']}")
    if not ok:
        unusable[name] += 1
        continue
    bad = any((c["change"] == "set_state" and not set_axis(r["handles"][c["thing"]], c["value"]).ok)
              or (c["change"] == "travel" and not c["place"].startswith("p")) for c in value["changes"])
    refused[name] += bad
    if r["screen"] == 6 and r["opportunities"].get(value["opportunity"]) == cases[r["case"]]["reveal"]:
        grant[name] += 1
        lost[name] += bad
print(f"replies {len(rows)} | unusable (retry path) {sum(unusable.values())} {dict(unusable)}")
print(f"usable but with a refused set_state or a travel to a thing {sum(refused.values())} {dict(+refused)}")
for name in grant:
    print(f"  screen 6 {name} {cases[name]['kind']}: chose reveal {grant[name]}, of which dropped by a refusal {lost[name]}")
print("R3N1 proposed changes:", dict(Counter(json.dumps([{k: r["handles"].get(v, v) for k, v in c.items()}
      for c in json.loads(r["narration"])["changes"]]) for r in rows if r["case"] == "R3N1")))
