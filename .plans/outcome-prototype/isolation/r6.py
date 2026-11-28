# Real turns through RuntimeEngine; storylets activated only by the engine itself.
import json, os
from common import *
import storygame.runtime.cloudflare as cf
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.reveal_eligibility import explain_reveal
from storygame.runtime.facts import Fact
os.environ["FREYTAG_SEMANTIC_REVEAL"] = "0"
class R:
    def __init__(s,b): s.b=json.dumps(b).encode()
    def __enter__(s): return s
    def __exit__(s,*a): return None
    def read(s): return s.b
s = RuntimeState.bootstrap(PACKAGE)
rows = {}
def has(f): return any(x.value == "true" for x in s.facts.matching(f))
def fake(req, **k):
    e = {i[-4:]: explain_reveal(s, "player", PACKAGE.knowledge_indexes.by_id[i]).reason for i in ("k_sl_1a_c_r1","k_sl_1a_c_r2")}
    rows[s.turn_index] = (e, [n for n in ("patrol_on_scene","patrol_in_house","patrol_departed","josephine_warning_known") if has(n)], "SL-1A-C" in s.active_event_ids)
    return R({"narration": json.dumps({"segments":[{"kind":"narration","text":"Claire looks around the kitchen."}],"selected_knowledge_ids":[]})})
cf.urlopen = fake
engine = RuntimeEngine(s, cf.CloudflareTurnProvider(worker_url="https://worker.invalid/turn", token="", state=s))
for turn in range(1, 15):
    if turn == 3:
        for f in ("memory_card_recovered","josephine_warning_known"): s.facts.assert_fact(Fact(predicate=f, subject="story", value="true"))
    try: engine.turn("Look around the kitchen.")
    except Exception as ex: print("turn", turn, "failed", type(ex).__name__, str(ex)[:120]); break
    if s.current_scene_id != "1A": break
r = ROUTES["SL-1A-C"]; print("SL-1A-C window: earliest", r.earliest_turn, "latest", r.latest_turn, "| earlier-target storylets must have fired to open early")
for t,(e,p,active) in sorted(rows.items()):
    print(f"turn {t:2} active={active!s:5} c_r1={e['c_r1']:20} c_r2={e['c_r2']:20} {[x.replace('patrol_','') for x in p if x!='josephine_warning_known']}")
