from pathlib import Path

import pytest

from bench.core import advance_state_to_scene
from storygame.runtime.reference_resolution import resolve_references
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _state(scene_id: str) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, scene_id)
    return state


def test_unique_scoped_alias_is_recorded_without_rewriting_the_command() -> None:
    result = resolve_references(_state("1A"), "Inspect the chair.")

    assert result.outcome == "resolved"
    assert result.command == "Inspect the chair."
    assert result.resolutions == (("chair", "workstation_chair"),)


def test_scoped_alias_counts_but_plain_alias_does_not() -> None:
    assert resolve_references(_state("1A"), "Inspect the chair.").resolutions
    plain_alias = resolve_references(_state("1A"), sw("Talk to $friend.nickname."))
    assert plain_alias.outcome == "passthrough"
    assert plain_alias.command == sw("Talk to $friend.nickname.")


@pytest.mark.nightly
def test_answers_match_full_name_distinguishing_word_and_ordinal() -> None:
    state = _state("2B")
    command = "Read the photo."

    clarification = resolve_references(state, command).question
    assert clarification is not None
    full_name = resolve_references(state, "pinned photo", clarifies=command)
    distinguishing = resolve_references(state, sw("$friend.first"), clarifies=command)
    ordinal = resolve_references(state, "second", clarifies=command)
    expected_ordinal_command = {
        "pinned photo": "Read the pinned photo.",
        sw("$friend.first's photograph"): sw("Read $friend.first's photograph."),
    }[clarification.options[1][1]]

    assert full_name.command == "Read the pinned photo."
    assert distinguishing.command == sw("Read $friend.first's photograph.")
    assert ordinal.command == expected_ordinal_command
    assert all(result.outcome == "answered" for result in (full_name, distinguishing, ordinal))


def test_unrelated_answer_drops_question_and_runs_fresh_command() -> None:
    result = resolve_references(_state("2B"), "Look around.", clarifies="Read the terminal.")

    assert result.outcome == "dropped"
    assert result.command == "Look around."
    assert result.question is None


def test_changed_scene_drops_client_held_question() -> None:
    state = _state("1A")

    result = resolve_references(state, "Look around.", clarifies="Read the terminal.")

    assert result.outcome == "dropped"
    assert result.command == "Look around."
