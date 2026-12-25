"""A name the player or the model gives that is only a shortened form of a present thing is not denied."""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_fallback import fallback_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _state
from tests.test_draft_player_named import addition, reply

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
DENIALS = ("finds no", "searches, but", "comes up empty")


def test_a_shortened_name_of_a_thing_here_is_said_to_be_here() -> None:
    line = fallback_line(_state(6, "kitchen"), (), missing_name="red pages", command="Read the red pages.")

    assert "right here" in line
    assert not any(phrase in line for phrase in DENIALS)


def test_a_shortened_name_of_a_thing_the_player_has_not_met_does_not_say_where_it_is() -> None:
    line = fallback_line(_state(6, "back_hall"), (), missing_name="red pages", command="Read the red pages.")

    assert "kitchen" not in line
    assert any(phrase in line for phrase in DENIALS)


def test_a_thing_that_is_not_in_the_story_is_still_denied() -> None:
    line = fallback_line(
        _state(6, "kitchen"), (), missing_name="maintenance console", command="Check the maintenance console."
    )

    assert any(phrase in line for phrase in DENIALS)


def test_a_dropped_addition_that_is_a_shortened_name_keeps_the_models_prose() -> None:
    state = _state(6, "kitchen")
    prose = sw("$player.first turns the red-penned pages over, one by one.")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    prose=prose,
                    attempt={"about": ["manuscript pages"], "relocates": []},
                    additions=[addition("red pages", parent="manuscript_pages")],
                ),
            }
        ]
    )

    result = run_draft_line(state, sw("Study the red pages."), model, earlier=[], line_index=1)

    assert "turns the red-penned pages over" in result.published
    assert not any(phrase in result.published for phrase in DENIALS)
    assert world_for(PACKAGE, state.facts).area("player") == "kitchen"


def test_a_dropped_addition_of_the_wrong_kind_is_not_rescued() -> None:
    state = _state(6, "kitchen")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    prose=sw("$player.first turns the red-penned pages over, one by one."),
                    attempt={"about": ["manuscript pages"], "relocates": []},
                    additions=[addition("red pages", parent="manuscript_pages", kind="character")],
                ),
            }
        ]
    )

    result = run_draft_line(state, sw("Study the red pages."), model, earlier=[], line_index=1)

    assert "turns the red-penned pages over" not in result.published


def test_a_present_person_called_by_a_two_word_alias_is_said_to_be_here() -> None:
    line = fallback_line(
        _state(6, "kitchen", patrol_in_house=True),
        (),
        missing_name="federal officer",
        command="Ask the federal officer about the list.",
    )

    assert "right here" in line
    assert "is not here" not in line
