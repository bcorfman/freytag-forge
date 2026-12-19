from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_reply import ReplyRefused, parse_draft_reply
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def state_for() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def reply(*, additions=(), prose=None, attempt=None):
    return {
        "prose": sw(prose or "$player.first notices something."),
        "attempt": attempt if attempt is not None else {"about": ["workstation"], "relocates": []},
        "clarify": [],
        "additions": list(additions),
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def addition(name: str, *, parent: str = "workstation", kind: str = "thing", made_from=None):
    value = {
        "ref": "new1",
        "name": name,
        "kind": kind,
        "parent": parent,
        "description": "A newly noticed detail.",
        "role": "scenery",
    }
    if kind == "character":
        value["person"] = {"part": "A passerby.", "motivation": "Wants to help."}
    if made_from is not None:
        value["made_from"] = made_from
    return value


def run(state, command, model, *, repair_used=True):
    return run_draft_line(state, command, FakeModel(model), repair_used=repair_used)


def test_player_named_creation_is_dropped_without_an_entity():
    state = state_for()
    result = run(
        state,
        sw("Tape a blank $key_evidence.noun under the workstation."),
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(additions=[addition(sw("blank $key_evidence.noun"), parent="workstation")]),
            }
        ],
    )

    assert result.records[0].stop is None
    assert result.records[0].refusals[0].code == "player_named_creation"
    assert state.turn_index == 1
    assert not world_for(state.package, state.facts).matching_ids(sw("blank $key_evidence.noun"))


def test_player_named_creation_repairs_to_an_uncommanded_enrichment():
    state = state_for()
    model = [
        {"kind": "draft", "piece": 1, "reply": reply(additions=[addition(sw("blank $key_evidence.noun"))])},
        {"kind": "draft", "piece": 1, "reply": reply(additions=[addition("small card")])},
    ]
    result = run(state, sw("Tape a blank $key_evidence.noun under the workstation."), model, repair_used=False)

    record = result.records[0]
    assert record.stop is None
    assert record.repair is None
    assert not world_for(state.package, state.facts).matching_ids("small card")


@pytest.mark.parametrize("name", [sw("the blank $key_evidence.plural"), sw("a blank $key_evidence.noun")])
def test_articles_and_simple_plural_forms_are_player_named(name):
    state = state_for()
    result = run(
        state,
        sw("Tape blank $key_evidence.noun under the workstation."),
        [{"kind": "draft", "piece": 1, "reply": reply(additions=[addition(name)])}],
    )

    assert result.records[0].refusals[0].code == "player_named_creation"
    assert result.records[0].stop is None
    assert state.turn_index == 1


def test_a_named_person_is_refused_too():
    state = state_for()
    result = run(
        state,
        "Call the delivery driver.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(additions=[addition("delivery driver", parent="kitchen", kind="character")]),
            }
        ],
    )

    assert result.records[0].refusals[0].code == "player_named_creation"
    assert not world_for(state.package, state.facts).matching_ids("delivery driver")


def test_made_from_allows_a_thing_made_from_a_known_named_thing():
    state = state_for()
    result = run(
        state,
        "Fold a paper boat from a manuscript page.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    attempt={"about": ["manuscript pages"], "relocates": [], "makes": ["paper boat"]},
                    additions=[addition("paper boat", parent=sw("$player.first"), made_from=["manuscript pages"])],
                ),
            }
        ],
    )

    assert result.records[0].stop is None
    assert world_for(state.package, state.facts).matching_ids("paper boat")


def test_made_from_source_out_of_reach_is_refused():
    state = state_for()
    result = run(
        state,
        "Fold the house gate into a paper airplane.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    additions=[addition("paper airplane", parent=sw("$player.first"), made_from=["house gate"])]
                ),
            }
        ],
    )

    assert "player_named_creation" in {refusal.code for refusal in result.records[0].refusals}
    assert not world_for(state.package, state.facts).matching_ids("paper airplane")


def test_made_from_source_in_reach_is_still_accepted():
    state = state_for()
    result = run(
        state,
        "Tear a strip from the wall calendar to make a bookmark.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    attempt={"about": ["wall calendar"], "relocates": [], "makes": ["bookmark"]},
                    additions=[addition("bookmark", parent=sw("$player.first"), made_from=["wall calendar"])],
                ),
            }
        ],
    )

    assert result.records[0].stop is None
    assert world_for(state.package, state.facts).matching_ids("bookmark")


@pytest.mark.parametrize(
    "command,made_from",
    [
        ("Make a blank card from the workstation.", []),
        ("Make a blank card from the workstation.", ["workstation"]),
        ("Fold a paper boat from a page.", ["manuscript pages"]),
        ("Fold a paper boat from a manuscript page.", ["unknown pages"]),
        ("Fold a paper boat from a manuscript page.", ["manuscript pages", "unknown pages"]),
    ],
)
def test_invalid_made_from_does_not_license_player_named_creation(command, made_from):
    state = state_for()
    parent = "workstation" if command.startswith("Make") else sw("$player.first")
    name = "blank card" if command.startswith("Make") else "paper boat"
    result = run(
        state,
        command,
        [{"kind": "draft", "piece": 1, "reply": reply(additions=[addition(name, parent=parent, made_from=made_from)])}],
    )

    assert result.records[0].refusals[0].code == "player_named_creation"
    assert result.records[0].stop is None
    assert state.turn_index == 1


def test_invalid_made_from_is_refused_even_for_an_enrichment():
    state = state_for()
    result = run(
        state,
        "Look around.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(additions=[addition("loose tile", made_from=["unknown thing"])]),
            }
        ],
    )

    assert result.records[0].refusals[0].code == "player_named_creation"


def test_dropped_named_thing_publishes_the_failed_search_line():
    state = state_for()
    result = run(
        state,
        "Make a paper airplane.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    prose="The paper airplane is now on the workstation.",
                    additions=[addition("paper airplane", parent=sw("$player.first"))],
                ),
            }
        ],
    )

    published = result.records[0].text
    assert "paper airplane" in published
    assert "is now on the workstation" not in published
    assert any(
        wording in published
        for wording in (
            "finds no paper airplane",
            "no paper airplane anywhere",
            "looks for the paper airplane and comes up empty",
        )
    )
    assert not world_for(state.package, state.facts).matching_ids("paper airplane")


def test_dropped_named_thing_failed_search_line_is_general():
    state = state_for()
    result = run(
        state,
        "Whittle a wooden spoon.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    prose="The wooden spoon sits finished on the counter.",
                    additions=[addition("wooden spoon", parent=sw("$player.first"))],
                ),
            }
        ],
    )

    published = result.records[0].text
    assert "wooden spoon" in published
    assert "sits finished on the counter" not in published
    assert any(
        wording in published
        for wording in (
            "finds no wooden spoon",
            "no wooden spoon anywhere",
            "looks for the wooden spoon and comes up empty",
        )
    )
    assert not world_for(state.package, state.facts).matching_ids("wooden spoon")


def test_refused_enrichment_not_named_in_the_command_keeps_the_model_prose():
    state = state_for()
    result = run(
        state,
        "Look around.",
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    prose="The room feels unusually quiet.",
                    additions=[addition("loose tile", made_from=["unknown thing"])],
                ),
            }
        ],
    )

    assert "The room feels unusually quiet." in result.records[0].text


def test_parser_rejects_non_string_made_from_entries():
    raw = json.dumps(reply(additions=[{**addition("small card"), "made_from": ["workstation", 3]}]))

    with pytest.raises(ReplyRefused) as error:
        parse_draft_reply(raw)
    assert error.value.code == "bad_type"
    assert error.value.field == "additions.0.made_from.1"


def test_request_lists_made_from():
    state = state_for()
    payload = build_draft_payload(
        state, command="Look around.", projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    )

    additions = payload["reply_format"]["additions"]
    assert "made_from" in additions["optional"]
    assert len(additions["made_from"]) < 260


def test_enrichment_with_a_name_not_fully_in_the_command_still_works():
    state = state_for()
    result = run(
        state,
        "Look around.",
        [{"kind": "draft", "piece": 1, "reply": reply(additions=[addition("loose tile")])}],
    )

    assert result.records[0].stop is None
    assert world_for(state.package, state.facts).matching_ids("loose tile")
