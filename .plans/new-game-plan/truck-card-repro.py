"""Holding the memory card indoors, reading it must walk, sit and offer the files (no model call)."""

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

package = load_story_package(Path("data/stories/continuity-initiative"))
state = RuntimeState.bootstrap(package)
state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
state.active_event_ids.add("SL-1A-B")
world = world_for(package, state.facts)
assert world.reveal("key_evidence").ok
assert world.move("key_evidence", "player").ok
reply = {
    "prose": "Kristin reads the card.",
    "attempt": {"about": [], "relocates": []},
    "clarify": [],
    "additions": [],
    "changes": [],
    "commitments": [],
    "discovery": None,
}
fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])
result = run_draft_line(state, "Read the files on the memory card.", fake)
where = world_for(package, state.facts).parent("player")
offered = "k_sl_1a_b_r1" in fake.requests[0].handles.values()
print(result.records[0].outcome, where, "files offered:", offered)
assert where == "truck_driver_seat" and offered
