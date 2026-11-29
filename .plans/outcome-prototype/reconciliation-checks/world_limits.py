import tempfile
from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.world_model import world_for
from storygame.runtime.validation import unavailable_entity_ids
from storygame.story_package.loader import load_story_package

pkg = load_story_package(Path("data/stories/continuity-initiative"))
st = RuntimeState.bootstrap(pkg)
w = world_for(pkg, st.facts)
me = pkg.world.protagonist_id
here = w.area(me)
print("area", here)
# 1 duplicate of a hidden thing
print("hidden memory_card:", w.is_hidden("memory_card"), "name:", w.name("memory_card"))
r = w.create(w.name("memory_card"), here); print("create dup of hidden ->", r.ok, r.reason)
# 2 shared name
a = w.create("zzz crate", here, kind="container"); b = w.create("zzz parcel", here)
w.add_alias(a.id, "zzz twin"); print("alias b:", w.add_alias(b.id, "zzz twin"))
st.facts.assert_fact(w._fact("wk_alias", b.id, None, "zzz twin"))
print("resolve shared:", w.resolve("zzz twin"), "| create shared ->", w.create("zzz twin", here))
# 3 move checks no reach: a thing held by a far character
areas = [e for e in w.entity_ids() if w.is_a(e,"area")]
far = next(x for x in areas if not w.together(me, x))
t = w.create("zzz distant lamp", far)
print("move far thing into hand ->", w.move(t.id, me))
# 4 create inside hidden parent
box = w.create("zzz box", here, kind="container"); st.facts.assert_fact(w._fact("wk_hidden", box.id, None, "true"))
print("create in hidden parent ->", w.create("zzz coin", box.id).ok, "| fixed kwarg:", "fixed" in w.create.__code__.co_varnames)
print("new thing axes:", w.axis_values(a.id))
# 5 export/import with created entities
out = w.export_state(); print("import_state ->", w.import_state(out))
# 6 save/load
d = Path(tempfile.mkdtemp()); s = RuntimeStateSqliteStore(d/"s.db"); s.save("x", st); l = s.load("x", pkg)
lw = world_for(pkg, l.facts); print("loaded:", lw.name(a.id), lw.parent(a.id), lw.resolve("zzz crate"))
# 7 missing status vs unavailable
print("set missing:", w.set_status("josephine_phone","missing").ok, "unavailable:", "josephine_phone" in unavailable_entity_ids(pkg, st.facts))
