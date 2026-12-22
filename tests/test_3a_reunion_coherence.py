from __future__ import annotations

from pathlib import Path

import pytest

from storygame.personas import _ScriptedProvider
from storygame.runtime.contracts import join_narration
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import scene_entry_texts
from tests.scene_harness import authored_handoff, scene_engine

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start(scene_id: str, facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    snapshot = load_entry_snapshot(STORY, scene_id)
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


@pytest.mark.parametrize(
    "command",
    (
        "Ask Josephine about the notched metal.",
        "Go to Josephine.",
        "Speak to Josephine.",
    ),
)
def test_talking_to_josephine_earns_the_reunion_on_the_first_turn(command: str) -> None:
    """Asking, going to, or speaking to Josephine uniquely matches the reunion, which credits her arrival immediately."""
    state, engine = scene_engine(PACKAGE, "3A")
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_a_r1", command

    state, engine, provider = _start("3A")
    provider.selected = ("k_sl_3a_a_r1",)
    try:
        engine.turn("Ask Josephine about the notched metal.")
    except ProposalValidationError:
        raise AssertionError("the reunion was rejected before friend_reached could be credited") from None
    assert _fact(state, "friend_reached")


def test_the_3a_entry_has_no_notched_piece_line() -> None:
    """No compiled 3A entry variant makes Josephine speak about the notched piece."""
    snapshot = load_entry_snapshot(STORY, "3A")
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    scene = next(scene.metadata for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A")
    snapshot_facts = {fact.predicate for fact in state.facts.asserted if fact.value == "true"}

    for true_facts in (snapshot_facts, snapshot_facts | {"transfer_door_opened"}):
        entry_text = " ".join(scene_entry_texts(scene, true_facts)).casefold()
        assert "notched piece" not in entry_text
        assert "you kept it" not in entry_text


def test_the_contradicting_reunion_lines_do_not_fire_after_the_reunion() -> None:
    """Once the reunion is credited, later early-scene pacing cannot describe Josephine waiting to meet the player."""
    state, engine, provider = _start("3A")
    provider.selected = ("k_sl_3a_a_r1",)
    engine.turn("Ask Josephine about the notched metal.")

    provider.selected = ()
    narration = [join_narration(engine.turn(STALL_COMMAND).segments) for _ in range(8)]
    joined = " ".join(narration).casefold()
    friend_sighted = next(event for event in PACKAGE.pacing.events if event.id == "friend_sees_player_3a")
    friend_sighted_text = friend_sighted.realizations[0].text.casefold()

    assert "cross the floor" not in joined
    assert friend_sighted_text not in joined


def test_asking_josephine_about_the_other_sites_still_earns_the_second_reunion_text() -> None:
    """The more specific ask about other sites reaches the second reunion text, not the first."""
    state, engine = scene_engine(PACKAGE, "3A")
    handoff = authored_handoff(engine, state, "Ask Josephine about the other sites.")
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_a_r2"
