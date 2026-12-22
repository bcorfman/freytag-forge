from __future__ import annotations

from pathlib import Path

import pytest

from storygame.personas import _ScriptedProvider
from storygame.runtime.contracts import join_narration
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import authored_handoff, scene_engine

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
SCENE = load_document(STORY / "source" / "scenes" / "3C.yaml")
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start(facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    snapshot = load_entry_snapshot(STORY, "3C")
    state = state_from_snapshot(PACKAGE, snapshot, STORY)
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


def _idle_run(facts: tuple[str, ...] = ()) -> tuple[RuntimeState, list[str], list[set[str]]]:
    state, engine, provider = _start(facts)
    narration: list[str] = []
    facts_after: list[set[str]] = []
    for _ in range(17):
        provider.selected = ()
        narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
        facts_after.append({fact.predicate for fact in state.facts.asserted})
        if state.story_complete:
            break
    return state, narration, facts_after


def _beat(beat_id: str) -> dict:
    return next(beat for beat in SCENE["beats"] if beat["id"] == beat_id)


def test_a_player_who_stalls_is_warned_and_then_answered_for() -> None:
    """The friend warns on turn 3 and answers the antagonist with the live revolts alone on turn 5."""
    _, narration, facts = _idle_run()
    assert "or i will" in narration[2].casefold()
    assert "friend_warned_on_air_3c" in facts[2]
    assert "live revolts alone" in narration[4].casefold()
    assert "truth_no_longer_containable" in facts[4]
    assert "exposure_answered_by_friend_3c" in facts[4]


def test_an_idle_run_still_gets_rebecca_at_the_case_then_the_prisoners_then_the_pump_call() -> None:
    _, narration, facts = _idle_run()
    assert "executive_at_case_3c" in facts[5]
    assert "her hand closes on the handle" in narration[5].casefold()
    assert "take her by the arms" in narration[6].casefold()
    assert "executive_captured" in facts[6]
    assert "pumps_call_given_3c" in facts[7]
    assert "power the pumps and hold the barrier" in narration[7].casefold()


def test_the_neutral_ending_says_who_answered_and_what_happened_to_the_case() -> None:
    state, narration, _ = _idle_run(("executive_expects_decoy",))
    assert state.story_complete
    ending = narration[-1].casefold()
    assert "not kristin, who answered" in ending
    assert "copies are with independent networks" in ending
    assert "empty twin" in ending


def test_after_the_broadcast_rebecca_reaches_the_case_and_asks_for_it() -> None:
    state, engine, provider = _start()
    provider.selected = ("k_sl_3c_a_r1",)
    engine.turn("Send the evidence through the national broadcast controls.")
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    first = join_narration(engine.turn(STALL_COMMAND).segments).casefold()
    assert _fact(state, "executive_at_case_3c")
    assert "her hand closes on the handle" in first


def test_confronting_rebecca_closes_the_case_and_the_pump_call_names_both_choices() -> None:
    state, engine, provider = _start()
    provider.selected = ("k_sl_3c_a_r1",)
    engine.turn("Send the evidence through the national broadcast controls.")
    provider.selected = ()
    engine.turn(STALL_COMMAND)
    provider.selected = ("k_sl_3c_b_r1",)
    engine.turn("Confront Rebecca.")
    assert _fact(state, "executive_captured")
    provider.selected = ()
    texts = [join_narration(engine.turn(STALL_COMMAND).segments).casefold() for _ in range(3)]
    joined = " ".join(texts)
    assert "pumps_call_given_3c" in {fact.predicate for fact in state.facts.asserted}
    assert "power the pumps and hold the barrier" in joined
    assert "seal off the lower levels" in joined


def test_restoring_power_to_the_pumps_alone_earns_the_clean_evacuation() -> None:
    state, engine, _ = _start(("truth_no_longer_containable", "executive_captured"))
    handoff = authored_handoff(engine, state, "Restore power to the drainage pumps.")
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_3c_c_r1"


def test_giving_up_the_lower_levels_still_earns_the_costly_evacuation() -> None:
    state, engine, _ = _start(("truth_no_longer_containable", "executive_captured"))
    handoff = authored_handoff(engine, state, "Seal off the lower levels and let the water have them.")
    assert handoff is not None
    assert handoff.candidate.id == "k_sl_3c_c_r2"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("Confront Rebecca's guards.", "k_sl_3c_b_r1"),
        ("Copy the archive to independent networks.", "k_sl_3c_b_r2"),
    ],
)
def test_the_two_rebecca_answers_stay_disjoint(command: str, expected: str) -> None:
    state, engine, _ = _start(("truth_no_longer_containable",))
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None
    assert handoff.candidate.id == expected


def test_the_speech_answer_also_sends_the_files() -> None:
    reveal = next(s for s in SCENE["reveals"] if s["storylet_id"] == "SL-3C-A")
    r2 = reveal["variants"]["r2"]
    assert r2["commits"].get("national_facility_locations_broadcast") is True
    assert "independent networks" in r2["text"]
    assert reveal["guidance"]["available_while"].get("exposure_answered_by_friend_3c") is False
    b = next(s for s in SCENE["reveals"] if s["storylet_id"] == "SL-3C-B")
    assert b["guidance"]["available_while"].get("executive_taken_by_prisoners_3c") is False


def test_the_new_beats_are_guarded_so_they_never_contradict_an_active_run() -> None:
    assert _beat("friend_warns_on_air_3c")["when"] == {"truth_no_longer_containable": False}
    assert _beat("friend_answers_on_air_3c")["when"] == {"truth_no_longer_containable": False}
    assert _beat("executive_reaches_case_3c")["when"]["truth_no_longer_containable"] is True
    assert _beat("executive_reaches_case_3c")["when"]["exposure_answered_by_friend_3c"] is False
    assert _beat("executive_reaches_case_late_3c")["when"]["exposure_answered_by_friend_3c"] is True
    assert _beat("pumps_call_3c")["when"]["executive_taken_by_prisoners_3c"] is False
    assert _beat("pumps_call_late_3c")["when"]["executive_taken_by_prisoners_3c"] is True
    assert _beat("prisoners_take_executive_3c")["when"]["executive_captured"] is False
    assert _beat("pumps_call_3c")["when"]["executive_captured"] is True


def test_beat_set_facts_in_3c_still_get_their_cue_but_early_scenes_keep_deadline_facts_uncued() -> None:
    _state, engine, _provider = _start()
    engine._activate_pacing()  # noqa: SLF001 - inspect deterministic cue staging.
    assert engine.state.staged_cue_fact_id == "truth_no_longer_containable"

    early_state, early_engine = scene_engine(PACKAGE, "1C")
    early_engine._activate_pacing()  # noqa: SLF001 - a deadline-set fact in a non-resolution scene stays uncued.
    assert early_state.staged_cue_fact_id != "facility_proof"
