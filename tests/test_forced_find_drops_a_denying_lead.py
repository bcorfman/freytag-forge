"""A forced exact find never publishes a model lead that says the thing cannot be done.

Replay 16 (3C, turn 6): the model wrote "the controls are not immediately visible", invented a map, and the
authored pump scene played right after it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
READY_3C = ("truth_no_longer_containable", "executive_captured", "pumps_call_given_3c")
DENIAL = sw("$player.first looks for the controls, but they are not immediately visible in the dim tunnel.")
MAP = {
    "ref": "new1",
    "name": "maintenance corridors map",
    "kind": "thing",
    "parent": "broadcast chamber",
    "description": "A faded map of the maintenance corridors on the wall.",
}


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _run_3c(model_reply):
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=READY_3C, turn_index=5)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": model_reply}] * 3)
    command = "Power the drainage pumps."
    return state, run_draft_line(state, command, model, earlier=[], line_index=1).published


@pytest.mark.parametrize("discovery", [None, "o1"])
def test_a_denial_with_an_invented_scenery_thing_does_not_lead_the_scene(discovery) -> None:
    denial = reply(DENIAL, attempt={"about": [], "relocates": []}, additions=[MAP], discovery=discovery)
    state, text = _run_3c(denial)
    assert "not immediately visible" not in text
    assert "coughing back to life" in text
    assert _has(state, "evacuation_complete")


def test_a_denial_with_a_refused_change_does_not_lead_the_scene() -> None:
    bad = {"op": "state", "thing": "floodwater", "value": "rising", "by": "none"}
    denial = reply(DENIAL, attempt={"about": [], "relocates": []}, changes=[bad], discovery="o1")
    state, text = _run_3c(denial)
    assert "not immediately visible" not in text
    assert "coughing back to life" in text
    assert _has(state, "evacuation_complete")


def test_a_plain_denial_still_gives_only_the_authored_scene() -> None:
    state, text = _run_3c(reply(DENIAL, attempt={"about": [], "relocates": []}))
    assert "not immediately visible" not in text
    assert "coughing back to life" in text
    assert _has(state, "evacuation_complete")


def test_a_valid_change_the_model_makes_still_lands_with_its_narration() -> None:
    """The model may enrich: a real change keeps the model's own narration of it."""
    take = {"op": "place", "thing": "new1", "to": sw("$player.first"), "by": sw("$player.first")}
    enriching = reply(
        sw("$player.first tears the faded map off the wall on her way to the pumps."),
        attempt={"about": [], "relocates": []},
        additions=[MAP],
        changes=[take],
        discovery="o1",
    )
    state, text = _run_3c(enriching)
    assert "tears the faded map" in text
    assert "coughing back to life" in text
    assert _has(state, "evacuation_complete")


CASES = [
    (
        "1A",
        ("patrol_in_house", "patrol_on_scene", "drawer_gap_pointed_out"),
        8,
        None,
        "Reach beneath the workstation drawer.",
        "taped",
    ),
    (
        "1B",
        ("theorist_identified", "missing_may_be_alive", "bench_clues_recovered"),
        6,
        "SL-1B-C",
        sw("Ask $theorist.first for the gate code."),
        "how fast his fingers know it",
    ),
    (
        "1B",
        ("bench_clues_recovered",),
        5,
        "SL-1B-B",
        "Show the photograph to the man.",
        "missing people are being moved alive",
    ),
]


@pytest.mark.parametrize(("scene", "facts", "turn", "storylet", "command", "authored"), CASES)
def test_every_kind_of_forced_find_drops_a_denying_lead(scene, facts, turn, storylet, command, authored) -> None:
    from storygame.runtime.world_model import world_for

    state, _engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=turn)
    if storylet:
        state.active_event_ids.add(storylet)
    area = world_for(state.package, state.facts).parent(state.package.world.protagonist_id).replace("_", " ")
    prop = {**MAP, "parent": area}
    denial = reply(DENIAL, attempt={"about": [], "relocates": []}, additions=[prop], discovery="o1")
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": denial}] * 3)
    text = run_draft_line(state, command, model, earlier=[], line_index=1).published
    assert "not immediately visible" not in text
    assert authored in text
