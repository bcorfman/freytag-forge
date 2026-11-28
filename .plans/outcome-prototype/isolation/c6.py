from common import *
from storygame.runtime.reveal_eligibility import explain_reveal
from storygame.runtime.facts import Fact
from storygame.story_package.gap_rules import _normalized_earn_when
new = load_story_package(Path(__file__).parent / "ci")
ids = ["k_sl_1a_h_r1","k_sl_1a_d_r1","k_sl_1a_c_r1","k_sl_1a_c_r2"]
print("copy with prerequisites loads and validates: yes")
for i in ids: print(" ", i, "earn_when =", new.knowledge_indexes.by_id[i].earn_when)
seen = {}
for k in new.knowledge.knowledge:
    if "1A" in k.available_in_scenes and k.earn_when: seen.setdefault(_normalized_earn_when(k.earn_when), []).append(k.id)
print("shared sentences in 1A:", [v for v in seen.values() if len(v) > 1])
left = [k.id for k in new.knowledge.knowledge if "1A" in k.available_in_scenes and not k.earn_when and k.source.kind != "scene_entry"]
print("1A reveals still without a sentence:", left)
def setf(s, *facts):
    for f in facts: s.facts.assert_fact(Fact(predicate=f, subject="story", value="true"))
def elig(label, facts):
    s = start(); s.turn_index = 5; setf(s, *facts)
    print(f"  {label:58}", {i[2:]: explain_reveal(s, "player", PACKAGE.knowledge_indexes.by_id[i]).reason for i in ids})
print("when does the engine offer them?")
elig("nothing yet", [])
elig("warning heard; patrol has never arrived", ["memory_card_recovered","josephine_warning_known"])
elig("warning heard; patrol in the house", ["memory_card_recovered","josephine_warning_known","patrol_on_scene","patrol_in_house"])
print("what k_sl_1a_c_r2 sets:", [(o.op,o.fact_id) for o in PACKAGE.knowledge_indexes.by_id["k_sl_1a_c_r2"].establishes])
t = next(t for t in PACKAGE.pacing.transitions if t.id=="t_1a_1b"); print("1A exit needs:", [p.fact_id for p in t.triggers])
print("WITH added prerequisites:")
def elig2(label, facts):
    s = RuntimeState.bootstrap(new); s.active_event_ids.update(r.id for r in new.storylet_routes.storylets if r.id.startswith("SL-1A")); s.turn_index = 5; setf(s, *facts)
    print(f"  {label:58}", {i[2:]: explain_reveal(s, "player", new.knowledge_indexes.by_id[i]).reason for i in ids[2:]})
elig2("warning heard; patrol has never arrived", ["memory_card_recovered","josephine_warning_known"])
elig2("warning heard; patrol in the house", ["memory_card_recovered","josephine_warning_known","patrol_on_scene","patrol_in_house"])
elig2("warning heard; patrol has left", ["memory_card_recovered","josephine_warning_known","patrol_departed"])
