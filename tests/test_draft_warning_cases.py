from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]


def _state(case_id: str | None = None) -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))


def test_warning_case_turns_do_not_create_warning_state() -> None:
    state = RuntimeState.bootstrap(load_story_package(ROOT / "data/stories/continuity-initiative"))
    reply = {
        "prose": sw("$player.first looks around."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    result = run_draft_line(state, "Look around.", FakeModel([{"kind": "draft", "piece": 1, "reply": reply}]))

    assert result.records[0].stop != "warning"
    assert state.pending_draft is None
