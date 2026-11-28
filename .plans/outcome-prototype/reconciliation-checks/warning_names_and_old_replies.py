import json
from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProgressionValidator
from storygame.runtime.world_model import world_for
from storygame.runtime.command_split import split_command
from storygame.story_package.loader import load_story_package
pkg = load_story_package(Path("data/stories/continuity-initiative"))
st = RuntimeState.bootstrap(pkg); w = world_for(pkg, st.facts); v = ProgressionValidator(pkg)
print("baseline", v.unsatisfied_dependencies("1A", st.facts))
w.set_status("josephine_phone","destroyed"); print("phone destroyed", v.unsatisfied_dependencies("1A", st.facts))
w.set_status("memory_card","destroyed"); print("both", v.unsatisfied_dependencies("1A", st.facts))
for e in pkg.world.items+pkg.world.npcs:
    if e.id in ("workstation_chair","manuscript_pages","mug_of_tea","reading_glasses","tea_mug","josephine_workstation","patrol_officer","neighbor","frank"): print(e.id, e.name, w.kind(e.id), w.parent(e.id))
for n in ["Josephine's kitchen","drawer","back door","Josephine's phone","Josephine's memory card","workstation","Officer Delgado","reading glasses","mug of tea","outside the house","paper boat","manuscript pages"]:
    print(repr(n), w.resolve(n))
for line in ["Pick up Josephine's phone and take the drawer with me.","Fold a paper boat from a manuscript page and set it on the workstation.","Pick up Josephine's phone and open the drawer."]:
    print(split_command(line))
rows=[json.loads(l) for l in open(".plans/outcome-prototype/screens-run/replies.jsonl")]
want={("F3",1),("F1",1),("L2",1)}
for r in rows:
    if r["screen"]==6 and r["case"] in ("R1N1","R3N1","R2N1") and r["sample"]==1: print(r["id"], r["sample"], r["narration"])
    if (r["case"],r["sample"]) in want and r["screen"]==1: print(r["id"], r["sample"], r["narration"])
