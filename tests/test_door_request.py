from __future__ import annotations

import copy
import json
from pathlib import Path

from storygame.runtime import draft_wire
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def test_door_request_uses_draft_wire_and_closes_the_door() -> None:
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    state = RuntimeState.bootstrap(package)
    assert world_for(state.package, state.facts).move("player", "back_hall", by="player").ok
    requests = []
    reply = copy.deepcopy(draft_wire.EXAMPLE)
    reply["prose"] = sw("$player.first pushes the back door closed.")
    reply["attempt"] = {"about": ["back door"], "relocates": []}
    reply["changes"] = [{"op": "state", "thing": "back door", "value": "closed", "by": sw("$player.first")}]

    def model(request):
        requests.append(request)
        if request.kind == "review":
            return json.dumps({"answers_command": "yes", "conflicts": [], "changes_match": "yes"})
        return json.dumps(reply)

    run_draft_line(state, "Push the back door closed.", model)

    request = requests[0]
    assert request.kind == "draft"
    system, user = draft_wire.render_draft(request.payload)
    assert system
    lines = user.split("\n\nTHINGS:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    back_door = next(line for line in lines if line.startswith("- back door."))
    deadbolt = next(line for line in lines if line.startswith("- back door deadbolt."))
    assert "State: open." in back_door
    assert "It stands ajar." in back_door
    assert "Place: back hall." in back_door
    assert "State:" not in deadbolt
    assert world_for(state.package, state.facts).open_state("back_door") == "closed"
