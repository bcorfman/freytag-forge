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
from tests.scene_harness import authored_handoff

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


def test_the_antagonist_cuts_in_on_the_first_turn() -> None:
    """The first neutral turn identifies the terrorists and keeps the national controls live."""
    state, engine, provider = _start("3C")
    provider.selected = ()

    narration = join_narration(engine.turn(STALL_COMMAND).segments).casefold()

    assert "terrorists" in narration
    assert "national broadcast controls" in narration
    assert _fact(state, "antagonist_on_air_3c")


def test_the_cut_in_plays_once_and_not_after_the_broadcast_is_credited() -> None:
    """The cut-in is absent after broadcast credit and occurs no more than once on a fresh path."""
    credited, credited_engine, credited_provider = _start("3C", ("truth_no_longer_containable",))
    credited_provider.selected = ()
    credited_narration = join_narration(credited_engine.turn(STALL_COMMAND).segments).casefold()
    assert "terrorists" not in credited_narration

    fresh, fresh_engine, fresh_provider = _start("3C")
    fresh_provider.selected = ()
    turns = [join_narration(fresh_engine.turn(STALL_COMMAND).segments).casefold() for _ in range(3)]
    cut_in_turns = [text for text in turns if "terrorists" in text]
    assert 0 < len(cut_in_turns) <= 1
    assert not _fact(fresh, "truth_no_longer_containable")


def test_sending_the_evidence_through_the_national_controls_earns_the_first_credit() -> None:
    """Sending evidence through the national controls credits exposure and unlocks the case storylet."""
    state, engine, provider = _start("3C")
    provider.selected = ("k_sl_3c_a_r1",)
    try:
        engine.turn("Send the evidence through the national broadcast controls.")
    except ProposalValidationError as exc:
        raise AssertionError(f"the national-controls handoff was rejected: {exc}") from exc

    assert _fact(state, "truth_no_longer_containable")

    provider.selected = ("k_sl_3c_b_r1",)
    try:
        engine.turn("Take the portable data case from Rebecca.")
    except ProposalValidationError as exc:
        raise AssertionError(f"the SL-3C-B handoff was rejected: {exc}") from exc


def test_the_two_credit_commands_do_not_both_match_one_input() -> None:
    """The evidence command and the spoken answer resolve to separate credit choices."""
    state, engine, provider = _start("3C")
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    assert _fact(state, "antagonist_on_air_3c")

    r1 = authored_handoff(engine, state, "Send the evidence through the national broadcast controls.")
    r2 = authored_handoff(engine, state, "Tell the country that Charles is lying.")

    assert r1 is not None and r1.candidate.id == "k_sl_3c_a_r1"
    assert r2 is not None and r2.candidate.id == "k_sl_3c_a_r2"
    assert not (r1 is not None and r2 is not None and r1.candidate.id == r2.candidate.id)


def test_an_ending_never_says_last_seen_twice() -> None:
    """The hurt-at-relay ending does not repeat the theorist's last-seen line."""
    ending = PACKAGE.pacing.ending
    assert ending is not None and ending.scene_id == "3C"

    # Use the compiled authored ending rather than a long evacuation sequence. When
    # theorist_hurt_at_relay is true, the base ending and its matching addition render
    # together, so check their combined text for duplicate relay-last-seen wording.
    hurt_addition = next(variant.text for variant in ending.variants if "theorist_hurt_at_relay" in variant.requires)
    rendered = f"{ending.text} {hurt_addition}".casefold()
    relay_last_seen_mentions = rendered.count("last seen") + rendered.count("last anyone saw")
    assert relay_last_seen_mentions <= 1


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("Send the evidence.", "k_sl_3c_a_r1"),
        ("Plug the case into the controls.", "k_sl_3c_a_r1"),
        ("Plug the evidence case into the broadcast mast.", "k_sl_3c_a_r1"),
        ("Answer his claim.", "k_sl_3c_a_r2"),
        ("Tell everyone the truth.", "k_sl_3c_a_r2"),
        ("Answer his terrorist claim on the national broadcast.", "k_sl_3c_a_r2"),
        ("Show my RETAINED photograph on the national broadcast.", "k_sl_3c_a_r2"),
    ],
)
def test_natural_commands_reach_exactly_the_right_credit(command: str, expected: str) -> None:
    """Natural phrasings after the cut-in reach exactly one credit, the right one."""
    state, engine, provider = _start("3C")
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == expected, command
