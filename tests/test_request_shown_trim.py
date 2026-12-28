"""A request that is still too large drops its oldest already_shown lines instead of failing the turn.

Staging, target24-3A turn 11: every fired timed line stays in already_shown and nothing trimmed it, so the request
passed the size limit, the turn ended in request_too_large, did not advance, and typing the same command failed forever.
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime import draft_request
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequestTooLarge
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IDLE = {
    "prose": sw("$player.first waits and listens."),
    "attempt": {"about": [], "relocates": [], "makes": []},
    "clarify": [],
    "additions": [],
    "changes": [],
    "commitments": [],
    "discovery": None,
}
TIGHT_LIMIT = 11_900  # a stress limit just under the real 12 KiB cap, not the cap itself


def _wait(state, earlier):
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3)
    result = run_draft_line(state, "Wait.", model, earlier=earlier, line_index=1)
    # The real engine passes only the current command's records, not every prior idle turn.
    earlier[:] = result.records
    return result


def _payload(state, earlier) -> dict:
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return build_draft_payload(state, command="Wait.", projection=projection, earlier=earlier)


def _idle_3a(turns: int):
    state, engine = scene_engine(PACKAGE, "3A", turn_index=0)
    engine._activate_pacing()
    earlier: list = []
    for _ in range(turns):
        _wait(state, earlier)
    return state, earlier


def test_long_3a_wait_never_ends_in_request_too_large(monkeypatch) -> None:
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", TIGHT_LIMIT)
    state, engine = scene_engine(PACKAGE, "3A", turn_index=0)
    engine._activate_pacing()
    codes: list[str] = []
    earlier: list = []
    for _ in range(16):
        if state.current_scene_id != "3A":
            break
        result = _wait(state, earlier)
        codes += [getattr(item, "code", None) for record in result.records for item in record.refusals]
    assert "request_too_large" not in codes
    assert state.current_scene_id == "3B"


def test_shown_lines_drop_oldest_first(monkeypatch) -> None:
    state, earlier = _idle_3a(5)
    record = earlier[0]
    # Keep both pieces in the latest command's records; earlier turns are not part of this request.
    earlier[:] = [
        record.model_copy(
            update={
                "piece_index": index,
                "text": story_text(f"beat:{event_id}.say[0].text", package=PACKAGE),
            }
        )
        for index, event_id in enumerate(("loop_word_3a", "block_still_listening_3a"), start=1)
    ]
    full = _payload(state, earlier)
    assert len(full["already_shown"]) >= 2
    monkeypatch.setattr(draft_request, "REQUEST_LIMIT_BYTES", len(json.dumps(full)) - 50)
    try:
        trimmed = _payload(state, earlier)
    except DraftRequestTooLarge:
        trimmed = None
    assert trimmed is not None
    shown = full["already_shown"]
    kept = trimmed.get("already_shown", [])
    assert len(kept) < len(shown)
    assert shown[len(shown) - len(kept) :] == kept


def test_in_budget_request_is_unchanged() -> None:
    state, earlier = _idle_3a(5)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    untrimmed = draft_request._build_draft_payload(state, command="Wait.", projection=projection, earlier=earlier)
    assert len(json.dumps(untrimmed)) <= draft_request.REQUEST_LIMIT_BYTES
    assert json.dumps(_payload(state, earlier)) == json.dumps(untrimmed)
