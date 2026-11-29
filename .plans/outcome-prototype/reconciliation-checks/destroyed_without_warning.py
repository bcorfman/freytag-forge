from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.facts import Fact
from storygame.runtime.validation import ProgressionValidator, unavailable_entity_ids
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
pkg = load_story_package(Path("data/stories/continuity-initiative"))
v = ProgressionValidator(pkg)
st = RuntimeState.bootstrap(pkg); w = world_for(pkg, st.facts)
w.set_status("memory_card","destroyed"); w.set_status("josephine_phone","destroyed")
print("via World.set_status:", w.status("memory_card"), "unavailable:", {"memory_card","josephine_phone"} & unavailable_entity_ids(pkg, st.facts), "deps:", v.unsatisfied_dependencies("1A", st.facts))
st = RuntimeState.bootstrap(pkg)
for e in ("memory_card","josephine_phone"):
    st.facts.assert_fact(Fact(predicate="destroyed", subject=e, value="true"))
print("via 'destroyed' fact:", unavailable_entity_ids(pkg, st.facts), "deps:", v.unsatisfied_dependencies("1A", st.facts))
print("reachable required:", sorted({d for t in v._reachable_transitions("1A") for d in t.required_dependencies}))
print("fallbacks card:", v._fallbacks("memory_card"))
