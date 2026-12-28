from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_reply import parse_draft_reply
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def _reply(*, prose=sw("$player.first looks around the kitchen."), additions=None, changes=None):  # noqa: B008
    return {
        "prose": prose,
        "attempt": {"about": ["kitchen"], "relocates": []},
        "clarify": [],
        "additions": [] if additions is None else additions,
        "changes": [] if changes is None else changes,
        "commitments": [],
        "discovery": None,
    }


def _addition(name: str, *, kind: str = "thing", description: str = "A detail."):
    value = {
        "ref": "new1",
        "name": name,
        "kind": kind,
        "parent": "kitchen",
        "description": description,
    }
    if kind == "character":
        value["person"] = {"part": "A federal officer.", "motivation": "Wants answers."}
    return value


def test_extra_person_keys_are_ignored():
    reply = _reply(additions=[{**_addition("a visitor", kind="character"), "unexpected": "ignored"}])
    reply["additions"][0]["person"]["who they are here"] = "ignored"

    parsed = parse_draft_reply(json.dumps(reply))

    assert parsed.additions[0].person.part == "A federal officer."
    assert parsed.additions[0].person.motivation == "Wants answers."

    ignored_person = _addition("a detail")
    ignored_person["person"] = {"part": "ignored", "motivation": "ignored"}
    assert parse_draft_reply(json.dumps(_reply(additions=[ignored_person]))).additions[0].person is None


def test_a_bad_addition_is_dropped_and_the_turn_is_published():
    state = _state()
    prose = sw("$player.first looks around the kitchen, but the coffee maker is not there.")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    prose=prose,
                    additions=[_addition("coffee maker", description="")],
                ),
            }
        ]
    )

    result = run_draft_line(state, "Look around the kitchen.", model, repair_used=True)

    assert result.published == prose
    assert result.records[0].stop is None
    assert result.records[0].denied_additions == ["coffee maker"]
    assert result.records[0].refusals[0].fields == ["additions.0.description"]
    assert len(model.requests) == 1


def test_a_player_named_thing_is_still_not_created():
    state = _state()
    prose = sw("$player.first checks for her laptop, but it is not in the kitchen.")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(prose=prose, additions=[_addition("laptop")])}])

    result = run_draft_line(state, sw("Search $friend.first's files on my laptop."), model, repair_used=True)

    assert "laptop" in result.published
    assert prose not in result.published
    assert result.records[0].stop is None
    assert not world_for(state.package, state.facts).matching_ids("laptop")


def test_a_non_addition_refusal_still_fails_the_piece():
    state = _state()
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    additions=[_addition("coffee maker", description="")],
                    changes=[
                        {"op": "place", "thing": "missing thing", "to": sw("$player.first"), "by": sw("$player.first")}
                    ],
                ),
            }
        ]
    )

    result = run_draft_line(state, "Look around the kitchen.", model, repair_used=True)

    assert result.records[0].stop == "piece_failure"
    assert any(item.fields == ["changes.0.thing"] for item in result.records[0].refusals)
