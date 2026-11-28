from pathlib import Path
from storygame.runtime.state import RuntimeState
from storygame.runtime.facts import Fact
from storygame.runtime.validation import ProgressionValidator
from storygame.story_package.loader import load_story_package
pkg = load_story_package(Path("data/stories/continuity-initiative")); v = ProgressionValidator(pkg)
print("things/people a later transition needs:", sorted({d for t in v._reachable_transitions("1A") for d in t.required_dependencies}))
for who in ("michelle", "patrol_officer", "brandon"):
    st = RuntimeState.bootstrap(pkg); st.facts.assert_fact(Fact(predicate="incapacitated", subject=who, value="true"))
    print(who, "incapacitated -> warning for:", v.unsatisfied_dependencies("1A", st.facts))
