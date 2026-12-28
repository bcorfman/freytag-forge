"""A person in the scene who goes by a scoped name ("the runner") is never refused as if she were elsewhere."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IGNORED = reply(sw("$player.first looks around."), attempt={"about": [], "relocates": []})


def _run(command: str):
    state, engine = scene_engine(PACKAGE, "3A", turn_index=2)
    engine._activate_pacing()
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    return result, model


@pytest.mark.parametrize(
    "command",
    ["Ask the runner about the man in the treatment wing.", "Give the runner a message for the senior official."],
)
def test_the_runner_in_the_room_is_not_refused_as_elsewhere(command: str) -> None:
    result, model = _run(command)

    assert model.log, "the model was never asked"
    assert "medical level" not in result.published


def test_the_sealed_official_is_still_located() -> None:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A")
    placement = scene.metadata.character_placements["senior_official"]

    assert placement.parent == "detention_level"
    assert placement.text == "behind the wired window of the treatment-wing door"
