# The officer beat fires in real turns on the axis copy; then check the drawer's state.
import json, os
from pathlib import Path
from unittest.mock import patch
from common import *
import storygame.runtime.cloudflare as cf
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.facts import Fact
os.environ["FREYTAG_SEMANTIC_REVEAL"] = "0"
P = load_story_package(Path(__file__).parent / "ax")
print("axis copy loads: yes")
class R:
    def __init__(s,b): s.b=json.dumps(b).encode()
    def __enter__(s): return s
    def __exit__(s,*a): return None
    def read(s): return s.b
cf.urlopen = lambda req, **k: R({"narration": json.dumps({"segments":[{"kind":"narration","text":"Kristin looks around the kitchen."}],"selected_knowledge_ids":[]})})
s = RuntimeState.bootstrap(P)
engine = RuntimeEngine(s, cf.CloudflareTurnProvider(worker_url="https://worker.invalid/turn", token="", state=s))
w = lambda: world_for(s.package, s.facts)
seen = False
for turn in range(1, 12):
    engine.turn("Look around the kitchen.")
    gap = any(f.value == "true" for f in s.facts.matching("drawer_gap_pointed_out"))
    print(f"turn {turn:2} gap fact={gap!s:5} drawer states={w().axis_values('michelle_drawer')}")
    if gap and not seen:
        seen = True; break
def things(state, cmd, refers):
    p = ItemFactsProvider(worker_url="https://worker.invalid/turn", token="", state=deepcopy(state), item_facts={}, mode="single_call", seed_from_package=True, held_by=True)
    with patch.object(cf.CloudflareTurnProvider, "_request_item_facts", return_value={"refers": refers, "same_as": {}, "kind": {}}):
        p.prepare_turn(cmd)
    u = p._section_user_prompt(p.assemble_turn_prompt(cmd)["context"])
    print(f"\n{cmd!r} refers={refers}")
    print("  THINGS:", u[u.find("THINGS:")+8:u.find("CONSTRAINTS")].strip().replace("\n", " | "))
    print("  clue sentence also present:", "Kristin closes the drawer and finds a gap." in u)
things(s, "Feel along the gap under the drawer.", ["drawer"])
things(s, "Look around the kitchen.", [])
