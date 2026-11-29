import json
from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.runtime.command_split import split_command
from storygame.story_package.loader import load_story_package
pkg=load_story_package(Path("data/stories/continuity-initiative")); w=world_for(pkg,RuntimeState.bootstrap(pkg).facts)
base=Path(".plans/outcome-prototype/transactions")
cases=json.loads((base/"cases.json").read_text()); problems=[]; made={"paper boat"}
for c in cases:
    if c["story"]!="continuity-initiative": continue
    if split_command(c["line"])!=c["pieces"] and len(c["pieces"])>1 or len(split_command(c["line"]))!=len(c["pieces"]): problems.append((c["id"],"split",split_command(c["line"])))
    new={a["name"] for k in c["calls"] if "reply" in k and k["kind"]=="draft" for a in k["reply"]["additions"]}
    refs={a["ref"] for k in c["calls"] if "reply" in k and k["kind"]=="draft" for a in k["reply"]["additions"]}
    for k in c["calls"]:
        if k["kind"]!="draft" or "reply" not in k: continue
        r=k["reply"]
        names=r["attempt"]["about"]+r["attempt"]["relocates"]+r["clarify"]+[x for ch in r["changes"] for x in (ch["thing"],ch.get("to"),ch.get("by")) if x]+[a["parent"] for a in r["additions"]]+[x for m in r["commitments"] for x in [m["by"],m.get("to"),*m["about"]] if x]
        for n in names:
            if n not in new and n not in refs and n not in made and w.resolve(n) is None: problems.append((c["id"],"unresolved",n))
for r in json.loads((base/"captured-rejects.json").read_text()):
    if not any(json.loads(l)["id"]==r["id"] and json.loads(l)["sample"]==r["sample"] for l in open(base.parent/"screens-run/replies.jsonl")): problems.append((r["id"],"missing row"))
print("problems:",problems)
print("drawer axes:",w.axis_values("josephine_drawer"))
for n in ["paper boat","blank memory card","delivery driver","loose tile","small brass key","first box","second box","courier","tiny stranger","spare key"]:
    if w.resolve(n): print("new name already exists:",n)
