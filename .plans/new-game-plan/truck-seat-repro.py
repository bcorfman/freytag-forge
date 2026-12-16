import json
from pathlib import Path
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

P = load_story_package(Path("data/stories/continuity-initiative"))
def reply(changes, about=("Kristin", "truck"), relocates=("Kristin",)):
    return {"prose": "Kristin goes to her truck.", "attempt": {"about": list(about), "relocates": list(relocates)},
            "clarify": [], "additions": [], "changes": changes, "commitments": [], "discovery": None}
ch = lambda to: {"op": "place", "thing": "Kristin", "to": to, "by": "Kristin"}
for label, start, changes in (("to truck, from kitchen", "kitchen", [ch("Kristin's truck")]),
                              ("to driver seat, from kitchen", "kitchen", [ch("driver's seat")]),
                              ("no move, from kitchen", "kitchen", []),
                              ("to truck, from outside", "outside_house", [ch("Kristin's truck")])):
    s = RuntimeState.bootstrap(P); w = world_for(s.package, s.facts)
    w.reveal("key_evidence"); w.move("key_evidence", "player")
    if start != "kitchen": print(" setup", w.move("player", start).ok)
    r = run_draft_line(s, "Head out to the truck.", lambda q: json.dumps(reply(changes) if q.kind == "draft" else {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}))
    w = world_for(s.package, s.facts)
    print(label, "->", r.records[-1].outcome, [x.code for x in r.records[-1].refusals], w.parent("player"), "|", r.published[:120])
