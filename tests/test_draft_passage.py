from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Passage

ROOT = Path(__file__).parents[1] / "data" / "stories" / "continuity-initiative"


def _state():
    package = load_story_package(ROOT)
    snapshot = load_entry_snapshot(ROOT, "1A")
    return state_from_snapshot(package, snapshot, ROOT)


def _payload(state):
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return build_draft_payload(state, command="Inspect the room.", projection=projection)


def test_passage_is_sent_when_conditions_hold():
    state = _state()
    passage = Passage(id="moment", scene_id="1A", notes=("A bell rings.", "Someone turns."))
    state.package = state.package.model_copy(
        update={"world": state.package.world.model_copy(update={"passages": (passage,)})}
    )

    payload = _payload(state)

    assert payload["moment"] == {"notes": ["A bell rings.", "Someone turns."]}
    line = (
        "The moment list is notes, not sentences. Cover every note, in order, in sentences of your own, "
        "without copying its wording. Put speech in quotation marks. Show a feeling through what a person does."
    )
    assert payload["instructions"][payload["instructions"].index(line) + 1] == (
        "Return only a JSON object that follows the reply format."
    )


def test_passage_is_not_sent_when_conditions_do_not_hold():
    state = _state()
    passage = Passage(id="moment", scene_id="1A", notes=("A bell rings.",), when={"not_asserted": True})
    state.package = state.package.model_copy(
        update={"world": state.package.world.model_copy(update={"passages": (passage,)})}
    )

    payload = _payload(state)

    assert "moment" not in payload
    assert all("The moment list is notes" not in line for line in payload["instructions"])
