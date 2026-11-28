from common import *
from storygame.runtime.command_split import split_command
print("== 2c retest: re-activate the storylet between the two commits")
for pair in [("k_sl_1a_f_r1","k_sl_1a_f_r3"),("k_sl_1a_j_r1","k_sl_1a_j_r3")]:
    t = start(); t.turn_index = 2
    t.apply_proposal(proposal(pair[0]))
    t.active_event_ids.add(PACKAGE.knowledge_indexes.by_id[pair[0]].source.storylet_id)
    try: t.apply_proposal(proposal(pair[1])); print(" ", pair, "applied")
    except Exception as ex: print(" ", pair, "FAILED", ex)
print("== 1: today's free-reply candidates in the kitchen and at the truck")
s = start(); w = world(s)
ids = tuple(i.id for i in PACKAGE.world.items); fixed = {i.id for i in PACKAGE.world.items if i.fixed}
c = set(w.fixed_visible_items(ids, PACKAGE.protagonist_id, fixed, None))
print("  workstation in candidates:", "josephine_workstation" in c, "| drawer:", "josephine_drawer" in c)
print("  kitchen candidates:", sorted(i for i in c if w.area(i) == "kitchen"))
print("== 2a extra: pieces already written as sentences")
for text in ["Open the drawer. Close it.", "Pick up the phone. Take the drawer with me."]:
    import spacy
    from storygame.runtime.command_split import _get_pipeline
    print(" ", repr(text), "split_command ->", split_command(text), "| sentences ->", [x.text for x in _get_pipeline()(text).sents])
