from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package import StoryPackageError, load_story_package
from storygame.story_package.obligations import required_storylet_ids
from storygame.story_source.diagnostics import SourceError
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _quiet_turn(_input: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": "The investigation continues."}]}


def test_turn_index_keeps_counting_and_scene_entry_resets_relative_turns() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="friend_lead_actionable", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_return_pressure", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    engine = RuntimeEngine(state, _quiet_turn)

    engine.turn("Investigate.")
    assert state.turn_index == 1
    assert state.current_scene_id == "1A"
    assert state.turn_index - state.scene_entered_at_turn == 1

    window = next(item for item in PACKAGE.pacing.scenes if item.scene_id == "1A")
    for _ in range(window.min_turns - 1):
        engine.turn("Investigate the next concrete clue.")
    assert state.turn_index == window.min_turns
    assert state.current_scene_id == "1B"
    assert state.scene_entered_at_turn == window.min_turns
    assert state.turn_index - state.scene_entered_at_turn == 0

    engine.turn("Inspect the room.")
    assert state.turn_index == window.min_turns + 1
    assert state.turn_index - state.scene_entered_at_turn == 1


def test_min_turns_floor_blocks_a_committed_trigger_until_source_turns_are_played() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="friend_lead_actionable", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_return_pressure", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    engine = RuntimeEngine(state, _quiet_turn)

    window = next(item for item in PACKAGE.pacing.scenes if item.scene_id == "1A")
    engine.turn("Rush toward the exit.", clock_seconds=3600)
    for _ in range(window.min_turns - 2):
        engine.turn("Search the room for the next lead.", clock_seconds=0)
    assert state.current_scene_id == "1A"

    engine.turn("Take the lead and go.", clock_seconds=0)
    assert state.current_scene_id == "1B"


@pytest.mark.nightly
def test_each_scene_entry_starts_with_a_full_relative_turn_allowance() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(state, _quiet_turn)

    for transition in PACKAGE.pacing.transitions:
        window = next(item for item in PACKAGE.pacing.scenes if item.scene_id == transition.source_scene_id)
        for _ in range(window.min_turns):
            if state.current_scene_id == transition.target_scene_id:
                break
            engine.turn("Take another careful turn.")
        if state.current_scene_id != transition.target_scene_id:
            for trigger in transition.triggers:
                state.facts.assert_fact(
                    Fact(predicate=trigger.fact_id, subject="story", value=str(trigger.equals).lower())
                )
            engine.turn("Follow the opening.")
        assert state.current_scene_id == transition.target_scene_id
        assert state.turn_index == state.scene_entered_at_turn


def test_every_declared_pacing_event_lands_inside_its_scene_window() -> None:
    windows = {window.scene_id: window for window in PACKAGE.pacing.scenes}

    assert all(event.at_turn <= windows[event.scene_id].handoff_after_turns - 2 for event in PACKAGE.pacing.events)


def _assert_reaction_window_contract(package) -> frozenset[str]:
    windows = {window.scene_id: window for window in package.pacing.scenes}
    required_ids = required_storylet_ids(package)

    for storylets in (package.storylets, package.storylet_routes.storylets):
        for storylet in storylets:
            if storylet.id not in required_ids:
                assert storylet.latest_turn < windows[storylet.scene_id].handoff_after_turns, storylet.id

    for event in package.pacing.events:
        assert event.at_turn <= windows[event.scene_id].handoff_after_turns - 2, event.id

    return required_ids


def test_optional_storylets_and_pacing_events_leave_two_turns_to_react() -> None:
    required_storylet_ids = _assert_reaction_window_contract(PACKAGE)

    incident_storylets = {
        storylet_id
        for incident in PACKAGE.incidents
        for storylet_id in (
            incident.recovery_storylet_id,
            *(outcome.storylet_id for outcome in incident.outcomes),
        )
        if storylet_id is not None
    }
    assert incident_storylets <= required_storylet_ids | {"SL-3C-H"}


def test_scene_windows_and_storylet_targets_leave_room_for_every_beat() -> None:
    expected_windows = {
        "1A": (13, 14, 15),
        "1B": (8, 10, 13),
        "1C": (8, 8, 11),
        "2A": (7, 8, 11),
        "2B": (8, 10, 15),
        "2C": (8, 9, 16),
        "3A": (9, 11, 15),
        "3B": (5, 6, 8),
        "3C": (10, 11, 12),
    }
    windows = {window.scene_id: window for window in PACKAGE.pacing.scenes}

    assert {
        scene_id: (window.min_turns, window.nudge_after_turns, window.handoff_after_turns)
        for scene_id, window in windows.items()
    } == expected_windows
    assert sum(window.handoff_after_turns for window in windows.values()) * 45 <= PACKAGE.pacing.budget_seconds
    for scene_id, window in windows.items():
        storylets = [storylet for storylet in PACKAGE.storylet_routes.storylets if storylet.scene_id == scene_id]
        targets = [storylet.target_turn for storylet in storylets]
        expected_targets = {
            "1A": [2, 3, 3, 4, 4, 4, 5, 5, 5, 6, 8, 8, 10, 13],
            "1B": [2, 2, 3, 3, 3, 4, 6, 6, 10],
            "1C": [2, 2, 2, 2, 2, 3, 3, 3, 6],
            "2A": [1, 2, 2, 2, 2, 2, 3, 6],
            "2B": [1, 5, 6, 6, 6],
            "2C": [1, 6, 6, 6, 6, 8, 13],
            "3A": [2, 3, 4, 4, 6, 6, 8, 8, 8, 8, 8, 9, 12, 12],
            "3C": [1, 2, 2, 3, 4, 4, 4, 6, 6, 6, 7],
        }.get(scene_id)
        if expected_targets is None:
            assert targets == sorted(targets)
        else:
            assert sorted(targets) == expected_targets
        assert all(
            storylet.earliest_turn <= storylet.target_turn <= window.handoff_after_turns for storylet in storylets
        )


def test_every_scene_has_at_least_as_many_turns_as_it_has_beats() -> None:
    """A scene with fewer turns than beats cannot cover them, whatever the narrator does.

    This shipped once: 36 authored beats against a 30-turn budget, six scenes
    short, and 3C given two turns for four beats. The handoff then dumped the
    undelivered beats as flat exposition and a player reported it. The hosted
    judge had been complaining in every scene, but its prose is stochastic and
    the cause was misread as narration quality for three rounds. The property is
    static, so it belongs here rather than in an LLM's opinion.
    """

    windows = {window.scene_id: window for window in PACKAGE.pacing.scenes}
    short = {
        scene.metadata.scene_id: (len(scene.beats), windows[scene.metadata.scene_id].handoff_after_turns)
        for scene in PACKAGE.scenes
        if windows[scene.metadata.scene_id].handoff_after_turns < len(scene.beats)
    }
    assert not short, f"scenes with fewer turns than beats (beats, turns): {short}"


def test_storylet_activation_uses_scene_relative_turns_after_a_late_clock() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="story_elapsed_seconds", subject="story", value="600"))
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    engine = RuntimeEngine(state, _quiet_turn)

    engine._activate_pacing()  # noqa: SLF001 - exercise the pacing boundary directly.
    assert "SL-1A-B" not in state.active_event_ids

    state.turn_index = 2
    engine._activate_pacing()  # noqa: SLF001 - the second scene-relative turn opens the storylet.
    assert "SL-1A-B" in state.active_event_ids


def test_storylet_activation_earns_forward_after_an_earlier_same_scene_beat() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.fired_event_ids.add("SL-1A-A")
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.turn_index = 2
    engine = RuntimeEngine(state, _quiet_turn)

    engine._activate_pacing()  # noqa: SLF001 - exercise the pacing boundary directly.

    assert "SL-1A-B" in state.active_event_ids


def test_earned_forward_activation_never_crosses_scene_boundaries() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.fired_event_ids.update({"SL-1A-A", "SL-1A-B", "SL-1A-C", "SL-1A-D"})
    engine = RuntimeEngine(state, _quiet_turn)

    engine._activate_pacing()  # noqa: SLF001 - exercise the pacing boundary directly.

    assert not any(event_id.startswith("SL-1B-") for event_id in state.active_event_ids)


def test_loader_rejects_handoff_sum_over_budget(tmp_path: Path) -> None:
    root = compiled_story_copy(tmp_path)
    over = sum(window.handoff_after_turns for window in PACKAGE.pacing.scenes) * 45 - 1
    patch_source(root / "source", "story.yaml", "budget_seconds", over)

    with pytest.raises((StoryPackageError, SourceError), match="handoff sum.*budget_seconds"):
        load_compiled_copy(root)


@pytest.mark.parametrize(
    ("message", "target"),
    [
        pytest.param(
            "patrol_arrives_1a.*last say entry",
            "realization_last",
            id="loader_rejects_guarded_last_pacing_realization",
        ),
        pytest.param(
            "pacing event 'patrol_arrives_1a'.*unknown realization predicate",
            "realization_unknown",
            id="loader_rejects_unknown_pacing_realization_fact",
        ),
        pytest.param(
            "patrol_arrives_1a.*fact 'no_such_fact' is not declared",
            "event",
            id="loader_rejects_unknown_pacing_event_guard_fact",
        ),
    ],
)
def test_loader_rejects_invalid_pacing_event_guards(tmp_path: Path, message: str, target: str) -> None:
    root = compiled_story_copy(tmp_path)
    event_address = "beats[patrol_arrives_1a]"
    if target == "realization_last":
        event_address += ".say[0].when"
    if target == "event":
        event_address += ".when"
    if target == "realization_unknown":
        event = next(event for event in PACKAGE.pacing.events if event.id == "patrol_arrives_1a")
        text = event.realizations[0].text
        patch_source(
            root / "source",
            "scenes/1A.yaml",
            "beats[patrol_arrives_1a].say",
            [
                {"when": {"no_such_fact": True}, "text": text, "verbatim": True},
                {"text": text, "verbatim": True},
            ],
        )
    else:
        patch = {"patrol_return_pressure": True} if "last say entry" in message else {"no_such_fact": True}
        patch_source(root / "source", "scenes/1A.yaml", event_address, patch)

    with pytest.raises((StoryPackageError, SourceError), match=message):
        load_compiled_copy(root)
