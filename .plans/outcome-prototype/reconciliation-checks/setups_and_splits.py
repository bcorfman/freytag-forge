from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.runtime.command_split import split_command
from storygame.story_package.loader import load_story_package
pkg = load_story_package(Path("data/stories/continuity-initiative"))
def walk(o,out,d=0):
    if type(o).__name__=="KnowledgeDefinition": out[o.id]=o; return
    if d>3: return
    if isinstance(o,(tuple,list)):
        for x in o: walk(x,out,d+1)
    elif hasattr(type(o),"model_fields"):
        for n in type(o).model_fields: walk(getattr(o,n),out,d+1)
items={}
walk(pkg,items)
print(len(items))
for k in sorted(i for i in items if i.startswith("k_sl_1a_")):
    it=items[k]
    print(k, it.source.storylet_id, "requires=",[(p.fact_id, getattr(p,"value",None)) for p in it.requires], "establishes=",[(e.op,e.fact_id,e.value) for e in it.establishes], "reach=",list(it.reach_entity_ids), "earn_when=",bool(it.earn_when))
for s in pkg.storylets if hasattr(pkg,"storylets") else []:
    if str(getattr(s,"id","")).startswith("SL-1A"): print(s)
st=RuntimeState.bootstrap(pkg); w=world_for(pkg, st.facts)
for e in ["josephine_drawer","back_door","josephine_phone","memory_card","workstation","sea_chest","truck_radio","claire"]:
    if w.exists(e): print(e, w.kind(e), "name=",w.name(e),"parent=",w.parent(e),"hidden=",w.is_hidden(e),"fixed=",w.is_declared_fixed(e),"axes=",w.axis_values(e))
print([ (c.from_place_id,c.to_place_id) for c in pkg.connections if c.from_place_id=="kitchen"])
print([(n.id,n.name) for n in pkg.world.npcs][:8])
for line in ["Open the drawer and take my phone out of my pocket.","Open the drawer and search the kitchen.","Go out to the truck. Bring my laptop inside.","Take the drawer with me and examine the back door.","Pick up Josephine's phone and open the drawer.","Examine the workstation and ask the officer about the back door."]:
    print(repr(line), split_command(line))
