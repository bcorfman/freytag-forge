"""A neighbour standing at the fence is not refused as if he were elsewhere when she is in the side yard."""

from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _state
from tests.test_draft_turn import reply

IGNORED = reply(sw("$player.first looks around."), attempt={"about": [], "relocates": []})


def _ask(place: str):
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    result = run_draft_line(
        _state(2, place), sw("Ask $neighbor.first about $friend.first."), model, earlier=[], line_index=1
    )
    return result, model


def test_neighbor_is_not_refused_from_the_side_yard() -> None:
    result, model = _ask("side_yard")

    assert model.log, "the model was never asked"
    assert "could only call out" not in result.published


def test_neighbor_is_still_called_out_to_from_the_kitchen() -> None:
    result, model = _ask("kitchen")

    assert not model.log
    assert "could only call out" in result.published
