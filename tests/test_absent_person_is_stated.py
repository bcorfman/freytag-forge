"""A command that names only people who are not here tells the model they are not here.

Recheck on staging: "Question the officer." before the patrol arrived reached the model with no officer in the request,
and the model merged him with the neighbor outside ("question the officer, $neighbor.first").
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW_YES = {"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []}


def _reply() -> dict:
    return {
        "prose": sw("$player.first waits."),
        "attempt": {"about": [], "relocates": [], "makes": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def _request(scene: str, command: str, true_facts=(), turn_index: int = 2):
    state, engine = scene_engine(PACKAGE, scene, true_facts=true_facts, turn_index=turn_index)
    engine._activate_pacing()
    model = FakeModel(
        [
            {"kind": kind, "piece": 1, "reply": reply}
            for kind, reply in (("draft", _reply()), ("review", REVIEW_YES)) * 3
        ]
    )
    result = run_draft_line(state, command, model, earlier=[], line_index=turn_index + 1)
    return model, result


def _standing(model) -> list[str]:
    return [str(line) for line in model.requests[0].payload.get("standing_facts", [])]


def test_an_absent_named_person_is_stated() -> None:
    model, _ = _request("1A", "Question the officer.")
    assert "The officer is not here." in _standing(model)
    assert sw("$officer.last") not in json.dumps(model.requests[0].payload)


def test_a_departed_person_is_stated() -> None:
    model, _ = _request("1A", "Question the officer.", true_facts=("patrol_departed",))
    assert "The officer is not here." in _standing(model)


def test_a_present_person_is_not_stated() -> None:
    model, _ = _request("1A", "Question the officer.", true_facts=("patrol_in_house",))
    assert not any("is not here" in line for line in _standing(model))


def test_a_present_target_beside_an_absent_name_is_not_stated() -> None:
    model, _ = _request(
        "2C", sw("Ask $executive.first where $friend.first is."), true_facts=("theorist_identified",), turn_index=1
    )
    assert not any("is not here" in line for line in _standing(model))


def test_a_reachable_person_keeps_the_located_answer() -> None:
    model, result = _request("1A", sw("Talk to $neighbor.first."))
    assert not model.requests
    assert result.published
