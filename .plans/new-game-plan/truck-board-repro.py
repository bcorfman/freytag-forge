"""Heading to the truck always ends in the driver's seat, whatever move the reply reports (no model call)."""

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def turn(command, *, start="kitchen", to=None):
    state = RuntimeState.bootstrap(PACKAGE)
    if start != "kitchen":
        assert world_for(PACKAGE, state.facts).move("player", start).ok
    changes = [{"op": "place", "thing": "Kristin", "to": to, "by": "Kristin"}] if to else []

    def model(request):
        if request.kind == "review":
            return json.dumps(
                {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}
            )
        return json.dumps(
            {
                "prose": "Kristin goes.",
                "attempt": {"about": ["Kristin", "truck"], "relocates": ["Kristin"] if to else []},
                "clarify": [],
                "additions": [],
                "changes": changes,
                "commitments": [],
                "discovery": None,
            }
        )

    result = run_draft_line(state, command, model)
    return world_for(PACKAGE, state.facts).parent("player"), result.records[-1].outcome, result.published


failures = []


def check(label, ok, detail):
    print("ok  " if ok else "FAIL", label, "" if ok else detail[:2])
    if not ok:
        failures.append(label)


for label, kwargs in (
    ("kitchen, reply moves her outside", {"to": "outside the house"}),
    ("kitchen, reply reports no move", {}),
    ("yard, reply reports no move", {"start": "outside_house"}),
    ("yard, reply moves her outside", {"start": "outside_house", "to": "outside the house"}),
):
    got = turn("Head out to the truck.", **kwargs)
    check(label, got[0] == "truck_driver_seat" and "driver's seat" in got[2], got)
for command in ("Go to Kristin's old apartment.", "Go to the front seat of the bus.", "Walk to the gate."):
    got = turn(command, start="outside_house")
    check(f"{command} does not seat her", got[0] == "outside_house", got)
assert not failures, failures
