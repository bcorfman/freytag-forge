"""Concept-level checks for the completed Markdown scene-roleplay contract."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from storygame.runtime.command_split import split_command
from storygame.runtime.engine import SCENE_ENTRY_REQUEST, RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
POLICY_INPUTS = (
    "Pursue the immediate objective decisively.",
    "Investigate every useful clue.",
    "Ask for help and make a shared plan.",
    "Take the safest legal route forward.",
    "Confront the obstacle directly.",
    "Improvise a strange but legal way to advance the current scene.",
)


def _move_kristin_to_truck(state: RuntimeState) -> None:
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "outside_house").ok
    assert world.move("player", "truck_driver_seat").ok


def _selection_provider(state: RuntimeState, calls: list[str]) -> Callable[[str], object]:
    def provider(player_input: str) -> object:
        calls.append(player_input)
        assert state.current_scene_id == "1A"
        return {
            "segments": [
                {
                    "kind": "narration",
                    "text": story_text("claim:k_sl_1a_b_r1.text"),
                    "grounding_ids": ["k_sl_1a_b_r1"],
                }
            ],
            "selected_knowledge_ids": ["k_sl_1a_b_r1"],
        }

    return provider


@pytest.mark.parametrize("player_input", POLICY_INPUTS)
def test_every_policy_style_reaches_the_provider_as_normalized(player_input: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    calls: list[str] = []
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    _move_kristin_to_truck(state)
    engine = RuntimeEngine(state, _selection_provider(state, calls))

    engine.turn(player_input)

    assert calls == [" ".join(split_command(player_input))]
    assert "SL-1A-B" in state.fired_event_ids


def test_route_package_has_the_fixed_canonical_scene_chain() -> None:
    assert PACKAGE.storylet_routes.canonical_scene_chain == ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")


def test_storylet_event_cannot_be_reused_after_acceptance() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    assert world_for(PACKAGE, state.facts).move("player_laptop", "player").ok
    state.active_event_ids.add("SL-1A-B")
    knowledge_id = "k_sl_1a_b_r2"
    event_payload = {
        "segments": [
            {
                "kind": "narration",
                "text": (
                    sw(
                        "$player.first finds and secures $friend.first's $key_evidence.noun under the KMS drawer, then plays its damaged "  # noqa: E501
                    )
                    + "recording: do not trust emergency broadcasts."
                ),
                "grounding_ids": [knowledge_id],
            }
        ],
        "selected_knowledge_ids": [knowledge_id],
    }

    RuntimeEngine(state, lambda _: event_payload).turn(sw("Recover $friend.first's damaged recording."))

    assert "SL-1A-B" in state.fired_event_ids
    with pytest.raises(ProposalValidationError, match="not eligible"):
        RuntimeEngine(state, lambda _: event_payload).turn("Try to repeat it.")


def test_declared_pressure_event_advances_facts_without_parsing_waiting() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(state, lambda _: {"segments": [{"kind": "narration", "text": "Wait."}]})

    event = next(event for event in PACKAGE.pacing.events if event.id == "patrol_returns_1a")
    turn_count = event.at_turn
    # These are deliberate non-events: advance the declared pressure clock without player action.
    for turn_index in range(turn_count):
        engine.turn("Wait." if turn_index % 2 == 0 else "Keep waiting.")

    assert Fact(predicate="patrol_return_pressure", subject="story", value="true") in state.facts.asserted
    assert {
        "patrol_arrives_1a",
        "patrol_enters_1a",
        "patrol_leaves_1a",
        "patrol_returns_1a",
    } <= state.fired_event_ids
    assert Fact(predicate="story_elapsed_seconds", subject="story", value=str(turn_count * 60)) in state.facts.asserted


def test_scene_opening_starts_with_authored_entry_text_and_commits_no_canon(provider_opening_package) -> None:
    """The runtime must never author scene prose of its own."""

    state = RuntimeState.bootstrap(provider_opening_package)
    before = state.snapshot()
    entry_text = provider_opening_package.scenes[0].metadata.entry_text
    requests: list[str] = []

    def provider(player_input: str) -> object:
        requests.append(player_input)
        return {
            "segments": [{"kind": "narration", "text": sw("$player.first steps into a house that answers nothing.")}]
        }

    opening = RuntimeEngine(state, provider).opening()

    assert requests == [SCENE_ENTRY_REQUEST]
    assert opening.segments[0].text == entry_text
    # The authored entry text already ends its paragraph, so the continuation follows the
    # break it wrote rather than being pushed one space to the right of the margin.
    assert (
        opening.narration == f"{entry_text.rstrip()}\n\n{sw('$player.first steps into a house that answers nothing.')}"
    )
    assert sw(" $player.first steps into") not in opening.narration
    assert state.snapshot() == before


def test_scene_opening_prefers_a_provider_that_narrates_scene_entry_itself(provider_opening_package) -> None:
    state = RuntimeState.bootstrap(provider_opening_package)

    class _OpeningProvider:
        def opening(self) -> object:
            return {"segments": [{"kind": "narration", "text": "The kitchen light is still on."}]}

        def __call__(self, player_input: str) -> object:
            raise AssertionError("an opening must not be requested as an ordinary turn")

    opening = RuntimeEngine(state, _OpeningProvider()).opening()

    entry_text = provider_opening_package.scenes[0].metadata.entry_text
    assert opening.narration == f"{entry_text.rstrip()}\n\nThe kitchen light is still on."
    assert opening.selected_knowledge_ids == ()


def test_scene_opening_rejects_protected_future_term_without_mutating_state(provider_opening_package) -> None:
    state = RuntimeState.bootstrap(provider_opening_package)
    before = state.snapshot()

    class _LeakingOpeningProvider:
        def opening(self) -> object:
            return {
                "segments": [
                    {
                        "kind": "narration",
                        "text": sw("$secret_system watches from the shadows, already aware of $player.first."),
                    }
                ]
            }

    with pytest.raises(ProposalValidationError) as error_info:
        RuntimeEngine(state, _LeakingOpeningProvider()).opening()

    assert error_info.value.code == "protected_narration_leak"
    assert state.snapshot() == before
