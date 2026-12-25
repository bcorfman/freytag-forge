"""A neighbour standing at the fence is not refused as if he were elsewhere when she is in the side yard."""

from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.test_1a_five_run_fixes import _state
from tests.test_draft_turn import reply

IGNORED = reply("Claire looks around.", attempt={"about": [], "relocates": []})


def _ask(place: str):
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    result = run_draft_line(_state(2, place), "Ask Frank about Josephine.", model, earlier=[], line_index=1)
    return result, model


def test_frank_is_not_refused_from_the_side_yard() -> None:
    result, model = _ask("side_yard")

    assert model.log, "the model was never asked"
    assert "could only call out" not in result.published


def test_frank_is_still_called_out_to_from_the_kitchen() -> None:
    result, model = _ask("kitchen")

    assert not model.log
    assert "could only call out" in result.published


def test_the_missing_name_lookup_does_not_find_frank_elsewhere_from_the_side_yard() -> None:
    from storygame.runtime.draft_names import elsewhere_entity

    assert elsewhere_entity(_state(2, "side_yard"), "Frank") is None


def test_the_missing_name_lookup_still_finds_frank_elsewhere_from_the_kitchen() -> None:
    from storygame.runtime.draft_names import elsewhere_entity

    assert elsewhere_entity(_state(2, "kitchen"), "Frank") == "neighbor"
