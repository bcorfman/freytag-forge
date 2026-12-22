from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = ROOT / "data/stories/continuity-initiative"
DELIVERY_TEXT = (
    "The captives have emerged into Los Angeles. News drones, civilians, and local responders begin arriving. "
    + sw(
        "$theorist.first’s voice comes through the emergency speakers. “Reports from other detention sites are reaching the "  # noqa: E501
    )
    + "broadcast chamber. Families of the missing are calling there for news.” "
    + sw(
        "The emergency speakers crackle, and the calm voice of the emergency statement comes through, the one that signs off as the acting coordinator of the federal emergency response, breath in the same place and all. "  # noqa: E501
        "“Residents are reminded that the broadcast chamber is closed. Do not return to the broadcast chamber.” Then $theorist.first, hoarse, coughing on the smoke from the relay housing: "  # noqa: E501
        "“That's not $antagonist.first... that's me. He breathes on schedule... I'm breathing whenever I can get it... I'm not kidding about the chamber, $player.first. Everyone does what that dumb voice says... so I made it say something decent once. "  # noqa: E501
        "$friend.first... hold on to her. Go up... Find out what home means now... and tell me about it someday.”"  # noqa: E501
    )
    + " Then his voice falls silent. Your "
    + sw(
        "barrier holds the way from the maintenance network to $executive.first's executive office open for now. The broadcast "  # noqa: E501
    )
    + "chamber remains reachable while the barrier holds."
)
ENTRY_FACTS = ("broadcast_started", "theorist_confession_available", "detention_locations_secured")


def _package():
    return load_story_package(PACKAGE_ROOT)


def _state(package, *, facts: tuple[str, ...], fired: tuple[str, ...]) -> RuntimeState:
    state = RuntimeState(package=package, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")
    for fact_id in (*ENTRY_FACTS, *facts):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.fired_event_ids.update(fired)
    return state


def _engine(state: RuntimeState) -> RuntimeEngine:
    return RuntimeEngine(
        state,
        lambda _command: {"segments": [{"kind": "narration", "text": "The broadcast continues."}]},
    )


def _with_delivery(package, event_id: str, text: str):
    routes = package.storylet_routes
    events = tuple(
        event.model_copy(update={"delivery_text": text}) if event.id == event_id else event
        for event in routes.resolution_events
    )
    return package.model_copy(update={"storylet_routes": routes.model_copy(update={"resolution_events": events})})


def test_canonical_delivery_is_returned_once_after_commit() -> None:
    package = _with_delivery(_package(), "resolution_escape", DELIVERY_TEXT)
    engine = _engine(_state(package, facts=("truth_no_longer_containable",), fired=("SL-3C-C", "SL-3C-F")))

    first = engine.turn("Inspect the broadcast chamber.")
    second = engine.turn("Inspect the broadcast chamber again.")

    assert [segment.text for segment in first.segments].count(DELIVERY_TEXT) == 1
    assert [segment.text for segment in second.segments].count(DELIVERY_TEXT) == 0
    assert "resolution_escape" in engine.state.fired_event_ids


def test_canonical_event_without_delivery_text_returns_no_delivery_segment() -> None:
    package = _package()
    engine = _engine(
        _state(
            package,
            facts=ENTRY_FACTS,
            fired=("SL-3C-A",),
        )
    )

    result = engine.turn("Inspect the broadcast chamber.")
    expected = sw(
        "$friend.first's broadcast carries the evidence, detention locations, and $theorist.first's confession across the "  # noqa: E501
    ) + sw("country. $antagonist.first can no longer contain the truth through one channel.")

    assert all(segment.text != expected for segment in result.segments)


def test_loader_rejects_blank_canonical_delivery_text(tmp_path: Path) -> None:
    copied = compiled_story_copy(tmp_path)
    patch_source(copied / "source", "scenes/3C.yaml", "bridge[resolution_escape].delivery_text", "   ")

    with pytest.raises(SourceError, match="delivery_text must not be empty"):
        load_compiled_copy(copied)


def test_real_escape_delivery_sets_only_escape_facts() -> None:
    package = _package()
    engine = _engine(_state(package, facts=("truth_no_longer_containable",), fired=("SL-3C-C", "SL-3C-F")))

    result = engine.turn("Inspect the broadcast chamber.")
    texts = [segment.text for segment in result.segments]
    true_facts = {fact.predicate for fact in engine.state.facts.asserted if str(fact.value).lower() == "true"}

    assert texts.count(DELIVERY_TEXT) == 1
    assert "captives_reaching_surface" in true_facts
    assert "national_network_fragmenting" not in true_facts
    assert "community_rescue_efforts_begun" not in true_facts
