from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_live import render_request
from storygame.runtime.draft_names import elsewhere_entity
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    assert world_for(state.package, state.facts).move("player", "kitchen", by="player").ok
    return state


def test_a_short_name_in_this_room_is_not_somewhere_else() -> None:
    assert elsewhere_entity(_state(), "sink") is None


def test_the_holding_note_ends_with_one_period() -> None:
    seen: list[str] = []

    def model(request):
        seen.append(render_request(request)[1])
        raise SystemExit

    with pytest.raises(SystemExit):
        run_draft_line(_state(), "Open the cupboard.", model)

    assert "Things can be put inside it, and it has room." in seen[0]
    assert "inside it.." not in seen[0]
