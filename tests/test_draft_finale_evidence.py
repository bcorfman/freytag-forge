from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
EVIDENCE_REPLY = {
    "prose": (sw("$player.first plugs the data case into the broadcast mast and the evidence goes out.")),
    "attempt": {"about": ["data case", "broadcast mast"], "relocates": []},
    "clarify": [],
    "additions": [],
    "changes": [],
    "commitments": [],
    "discovery": None,
}


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "3C"
    state.phase = "resolution"
    state._assert_scene_entry_fact("3C")
    apply_scene_placements(PACKAGE, state.facts, "3C")
    for fact_id in ("broadcast_started", "relay_open", "theorist_confession_available", "detention_locations_secured"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return state


def test_the_evidence_case_and_mast_are_in_the_finale() -> None:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "3C").metadata
    case = next(item for item in PACKAGE.world.items if item.id == "evidence_case")
    mast = next(item for item in PACKAGE.world.items if item.id == "broadcast_mast")
    controls = next(item for item in PACKAGE.world.items if item.id == "national_broadcast_controls")

    assert case.fixed is False
    names = (*world_for(PACKAGE, _state().facts).names(case.id), *case.scoped_aliases)
    assert {"Steel data case", "data case", "case", "sealed case"} <= set(names)
    assert mast.fixed is True
    assert controls.fixed is True
    control_names = (*world_for(PACKAGE, _state().facts).names(controls.id), *controls.scoped_aliases)
    assert {"national broadcast controls", "news networks", "networks"} <= set(control_names)
    assert {case.id, mast.id, controls.id} <= set(scene.item_ids)
    assert scene.item_placements[case.id].parent == "player"
    assert scene.item_placements[mast.id].parent == "broadcast_chamber"
    assert scene.item_placements[controls.id].parent == "broadcast_chamber"


def test_plugging_the_evidence_case_into_the_mast_commits() -> None:
    state = _state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": EVIDENCE_REPLY}])

    result = run_draft_line(state, "Plug my case into the broadcast mast.", fake)

    assert result.records[0].repair is None
    assert result.records[0].refusals == []
    assert world_for(PACKAGE, state.facts).parent("evidence_case") == "player"
