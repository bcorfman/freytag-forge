"""The 3C pump and barrier step is delivered on its plain commands even when the live model improvises a block.

Replay 10: "Power the maintenance pumps." and "Power the drainage pumps." got narration about stuck switches and a
door that was already open, and the player lost eleven turns before the scripted ladder ended the scene.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
BLOCKED = reply("The switches are stuck and the machinery stays still.", attempt={"about": [], "relocates": []})
READY = ("truth_no_longer_containable", "executive_captured", "pumps_call_given_3c")

PUMP_PHRASES = [
    "Power the maintenance pumps.",
    "Power the drainage pumps.",
    "Activate the drainage pump controls.",
    "Start the pumps.",
    "Turn on the drainage pumps.",
    "Switch on the pumps.",
    "Restore power to the drainage pumps.",
    "Hold the watertight barrier.",
    "Hold the barrier.",
    # Full-run replay: a player who has just read the call for the pumps uses the barrier and pump controls by name.
    "Power the maintenance pumps with my authorization.",
    "Use my gate authorization on the barrier controls.",
    "Hold the barrier controls.",
    "Operate the barrier controls.",
    "Reach the barrier controls.",
    "Operate the maintenance pump controls.",
]


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


@pytest.mark.parametrize("command", PUMP_PHRASES)
def test_the_pump_step_is_delivered_even_if_the_model_blocks_it(command: str) -> None:
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=READY, turn_index=5)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": BLOCKED}] * 3)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    assert "That did not work" not in result.published
    assert _has(state, "evacuation_complete")


@pytest.mark.parametrize(
    "command",
    [
        "Look at the pumps.",
        "Inspect the barrier.",
        "Examine the drainage pump controls.",
        "Look at the barrier controls.",
        "Use my gate authorization on the surface gates.",
    ],
)
def test_looking_at_the_pumps_does_not_deliver_the_step(command: str) -> None:
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=READY, turn_index=5)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": BLOCKED}] * 3)
    run_draft_line(state, command, model, earlier=[], line_index=1)
    assert not _has(state, "evacuation_complete")


def test_the_pump_claim_is_forced() -> None:
    assert PACKAGE.knowledge_indexes.by_id["k_sl_3c_c_r1"].draft_exact_handoff
