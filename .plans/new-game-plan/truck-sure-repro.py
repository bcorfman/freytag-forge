"""Going to the truck always seats her; plugging in or reading the card at the laptop always reads it (no model call)."""

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def turn(command, *, seated=False, about=(), claim=False, review_says_no=False):
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(PACKAGE, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player").ok
    if seated:
        assert world.move("player", "truck_driver_seat").ok

    def model(request):
        if request.kind == "review":
            conflicts = []
            if review_says_no:
                fact = next((handle for handle in request.handles if handle.startswith("f")), None)
                conflicts = [{"caused_by": "draft", "draft_words": "Kristin", "fact_handle": fact, "uncertain": False}]
            return json.dumps(
                {
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "discovery_met": "no" if review_says_no else "yes",
                    "conflicts": conflicts,
                }
            )
        discovery = None
        if claim:
            discovery = next((h for h, i in request.handles.items() if i == "k_sl_1a_b_r1"), None)
        return json.dumps(
            {
                "prose": "Kristin does it.",
                "attempt": {"about": list(about), "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": discovery,
            }
        )

    result = run_draft_line(state, command, model)
    world = world_for(PACKAGE, state.facts)
    read = "do not trust the emergency broadcasts" in result.published.casefold()
    return world.parent("player"), read, result.records[-1].outcome, result.published


failures = []


def check(label, ok, detail):
    print("ok  " if ok else "FAIL", label, "" if ok else detail)
    if not ok:
        failures.append(label)


for command, about in (
    ("Head out to the truck.", ("truck",)),
    ("Head out to the truck.", ()),
    ("Go to my truck.", ("truck",)),
    ("Please walk out to the truck.", ()),
):
    got = turn(command, about=about)
    check(f"{command} with nobody reported moving seats her", got[0] == "truck_driver_seat", got)
for command in ("Look at the truck.", "Ask Walt about the truck."):
    got = turn(command, about=("truck",))
    check(f"{command} moves nobody", got[0] == "kitchen", got)
got = turn("Get out of the truck.", seated=True, about=("truck",))
check("getting out does not seat her again", not str(got[0]).endswith("passenger_seat") and got[2] == "committed", got)
for command in (
    "Plug the memory card into the laptop.",
    "Read the memory card.",
    "Insert the memory card into my laptop.",
):
    for claim in (True, False):
        got = turn(command, seated=True, claim=claim, review_says_no=True)
        check(f"{command} claim={claim} reads the card whatever the reviewer says", got[1] and got[2] == "committed", got)
got = turn("Read the memory card.", claim=True)
check("indoors without the laptop nothing is read", not got[1] and got[0] == "kitchen", got)
got = turn("Open the laptop.", seated=True)
check("opening the laptop alone reads nothing", not got[1], got)
got = turn("Show the memory card to Walt.", seated=True)
check("showing the card reads nothing", not got[1], got)
assert not failures, failures
