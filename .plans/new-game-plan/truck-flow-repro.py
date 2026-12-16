"""The owner's rules for reading the memory card (fake model, no model call)."""

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
FILES = {"k_sl_1a_b_r1", "k_sl_1a_b_r2"}


def turn(command, *, seated=False, laptop_held=False):
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    if laptop_held:
        assert world.move("player_laptop", "player").ok
    if seated:
        assert world.move("player", "truck_driver_seat").ok
    reply = {
        "prose": "Kristin tries.",
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])
    run_draft_line(state, command, fake)
    request = fake.requests[0]
    world = world_for(PACKAGE, state.facts)
    return world, request, FILES & set(request.handles.values())


failures = []


def check(label, ok):
    print("ok  " if ok else "FAIL", label)
    if not ok:
        failures.append(label)


world, request, files = turn("Read the memory card.")
check("indoors without the laptop she stays in the kitchen", world.parent("player") == "kitchen")
check("indoors without the laptop nothing on the card is offered", not files)
world, request, files = turn("Read the memory card.", laptop_held=True)
check("with the laptop brought inside the files are offered", "k_sl_1a_b_r1" in files)
check("with the laptop brought inside she stays in the kitchen", world.parent("player") == "kitchen")
world, request, files = turn("Plug the memory card into the laptop.", seated=True)
check("from the seat the files are offered", "k_sl_1a_b_r1" in files)
check("plugging the card in opens the laptop", world.axis_values("player_laptop").get("closed") == "open")
check("plugging the card in keeps her in the seat", world.parent("player") == "truck_driver_seat")
text = str(request.payload)
user = getattr(request, "user", "") or ""
check("the offered event covers plugging the card in", "plug" in text.casefold().split("opportunities")[-1])
assert not failures, failures
