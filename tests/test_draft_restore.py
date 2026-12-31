from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_data

ROOT = Path(__file__).parents[1]
CASES = {case["id"]: case for case in sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))}


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def _reply(prose: str = sw("$player.first studies the back door."), **overrides) -> dict:
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def test_a_lost_line_returns_the_fun_state() -> None:
    state = _state()
    before = state.model_dump(mode="json", exclude={"package"})
    model = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply()},
            {"kind": "error", "piece": 2, "error": "offline"},
        ]
    )
    result = run_draft_line(state, sw("Pick up $friend.first's phone and open the drawer."), model)
    assert result.records[-1].line_restored is True
    assert state.model_dump(mode="json", exclude={"package"}) == before
