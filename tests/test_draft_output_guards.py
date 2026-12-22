from __future__ import annotations

import pytest

from storygame.runtime.draft_pressure import pressure_moment_for, with_pressure_moment
from tests.test_draft_pressure import rec
from tests.test_draft_turn import FakeModel, _add_shared, payload, reply, run_draft_line, state_for


def _clarify_result_for_command(state, command, names):
    before = payload(state)
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": reply(
                    "The draft prose.",
                    clarify=list(names),
                    attempt={"about": [], "relocates": []},
                ),
            }
        ]
    )
    return before, run_draft_line(state, command, fake, repair_used=True)


def _shared_mug_state():
    state = state_for()
    _add_shared(
        state,
        (("guard_red_mug", "red mug", "thing"), ("guard_blue_mug", "blue mug", "thing")),
        shared="mug",
    )
    return state


@pytest.fixture(scope="module")
def story_state():
    return state_for()


def test_pressure_moment_is_available_before_a_scene_change(story_state):
    """A pressure cue on an ordinary turn still selects its authored moment."""
    record = rec(
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        transition_cause="none",
        story_complete=False,
    )

    assert pressure_moment_for(story_state, record, ()) is not None


@pytest.mark.parametrize("transition_cause", ("earned", "play", "forced", "timer"))
def test_pressure_moment_is_not_appended_after_a_scene_change(story_state, transition_cause):
    """A turn that changes the scene never receives a pressure moment."""
    record = rec(
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        transition_cause=transition_cause,
        story_complete=False,
    )

    assert pressure_moment_for(story_state, record, ()) is None
    assert with_pressure_moment(story_state, record, ()).pressure_moment_sent is False


def test_pressure_moment_is_not_appended_after_story_completion(story_state):
    """A completed story never receives another pressure moment."""
    record = rec(
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        transition_cause="none",
        story_complete=True,
    )

    assert pressure_moment_for(story_state, record, ()) is None


def test_clarification_rejects_a_command_that_names_every_option():
    """Clarification is invalid when the command already names every option."""
    state = _shared_mug_state()
    before, result = _clarify_result_for_command(
        state,
        "Pick up the red mug and the blue mug.",
        ("red mug", "blue mug"),
    )

    assert not result.question
    assert any(refusal.code == "clarify_invalid" for refusal in result.records[0].refusals)
    assert payload(state) == before


def test_clarification_asks_when_the_command_names_only_the_shared_alias():
    """A shared bare noun still produces a question listing both options."""
    state = _shared_mug_state()
    _, result = _clarify_result_for_command(state, "Pick up the mug.", ("red mug", "blue mug"))

    assert result.question
    assert {name for _, name in result.question} == {"red mug", "blue mug"}


def test_clarification_still_asks_when_one_option_is_not_named():
    """Naming only one option does not suppress the clarification question."""
    state = _shared_mug_state()
    _, result = _clarify_result_for_command(state, "Pick up the red mug.", ("red mug", "blue mug"))

    assert result.question
