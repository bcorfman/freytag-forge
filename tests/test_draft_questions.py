from __future__ import annotations

import json
import shutil
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import dumps_document, load_document
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]


def _case(case_id: str) -> dict:
    cases = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
    return next(case for case in cases if case["id"] == case_id)


def _state(case: dict) -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories" / case["story"]))


def test_a_question_is_stored_with_its_command() -> None:
    case = _case("T18")
    state = _state(case)

    result = run_draft_line(state, case["line"], FakeModel(case["calls"]))

    question = state.pending_reference_question
    assert result.published == sw("$player.first picks up the phone.\n\nDo you mean the drawer or the back door?")
    assert question is not None
    assert question.original_command == "Open the drawer."
    assert question.noun == "drawer"
    assert question.options == (("friend_drawer", "drawer"), ("back_door", "back door"))
    assert question.turn_index == 1
    assert question.scene_entered_at_turn == 0


def test_the_stored_choices_are_the_published_ones(tmp_path: Path) -> None:
    package = tmp_path / "package"
    shutil.copytree(ROOT / "data/stories/continuity-initiative", package)
    catalog_path = package / "source/catalog.yaml"
    catalog = load_document(catalog_path)
    catalog["items"]["workstation_chair"]["scoped_aliases"].append("phone")
    catalog_path.write_text(dumps_document(catalog), encoding="utf-8")
    state = RuntimeState.bootstrap(load_story_package(package))
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first opens the drawer and moves the phone."),
                    "attempt": {"about": ["phone"], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [
                        {"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")},
                        {"op": "place", "thing": "phone", "to": sw("$player.first"), "by": sw("$player.first")},
                    ],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )

    result = run_draft_line(state, "Open the drawer and move the phone.", fake)

    question = state.pending_reference_question
    assert question is not None
    assert question.options == (("friend_phone", sw("$friend.first's phone")), ("workstation_chair", "wooden chair"))
    assert all(shown_name in result.published for _entity_id, shown_name in question.options)


def test_the_answer_reruns_only_that_command() -> None:
    case = _case("T18")
    state = _state(case)
    run_draft_line(state, case["line"], FakeModel(case["calls"]))
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first opens the drawer."),
                    "attempt": {"about": ["drawer"], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [{"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")}],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )

    result = run_draft_line(state, "the drawer", fake, line_index=2)

    assert result.records[0].command == "Open the drawer."
    assert result.records[0].piece_index == 1
    assert result.records[0].line_index == 2
    assert state.pending_reference_question is None
    assert "The player was asked which one they meant and answered: drawer." in fake.requests[0].payload["instructions"]


def test_a_line_that_is_not_an_answer_is_a_new_line() -> None:
    case = _case("T18")
    state = _state(case)
    run_draft_line(state, case["line"], FakeModel(case["calls"]))
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first studies the back door."),
                    "attempt": {"about": ["back door"], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )

    result = run_draft_line(state, "Inspect the room.", fake)

    assert result.records[0].command == "Inspect the room."
    assert fake.requests[0].payload["command"] == "Inspect the room."
    assert state.pending_reference_question is None
