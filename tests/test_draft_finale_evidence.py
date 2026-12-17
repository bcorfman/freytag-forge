from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, world_for
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
EVIDENCE_REPLY = {
    "prose": (
        "Kristin approaches the executive desk, where the broadcast controls are located, and prepares to send the "
        "evidence package. Michelle stands beside her, a determined look on her face. The national broadcast is "
        "already underway, and Brandon's confession has authenticated Michelle's evidence. With the detention-site "
        "locations secured and the external relay open, Kristin is ready to take the next step."
    ),
    "attempt": {"about": ["evidence package", "broadcast controls"], "relocates": ["evidence package"]},
    "clarify": [],
    "additions": [],
    "changes": [{"op": "place", "thing": "evidence package", "to": "broadcast chamber", "by": "Kristin"}],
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


def test_the_evidence_package_is_in_the_finale() -> None:
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "3C").metadata
    package = next(item for item in PACKAGE.world.items if item.id == "finale_evidence_package")
    controls = next(item for item in PACKAGE.world.items if item.id == "national_broadcast_controls")

    assert package.fixed is not True
    names = (*world_for(PACKAGE, _state().facts).names(package.id), *package.scoped_aliases)
    assert {"evidence package", "Michelle's evidence package"} <= set(names)
    assert controls.fixed is True
    control_names = (*world_for(PACKAGE, _state().facts).names(controls.id), *controls.scoped_aliases)
    assert {"national broadcast controls", "news networks", "networks"} <= set(control_names)
    assert {package.id, controls.id} <= set(scene.item_ids)
    assert scene.item_placements[package.id].parent == controls.id
    assert scene.item_placements[controls.id].parent == "broadcast_chamber"
    assert world_for(PACKAGE, _state().facts).parent(package.id) == controls.id


def test_sending_the_evidence_package_commits() -> None:
    state = _state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": EVIDENCE_REPLY}])

    result = run_draft_line(state, "Send the evidence package from the broadcast controls.", fake)

    assert result.records[0].repair is None
    assert result.records[0].refusals == []
    assert world_for(PACKAGE, state.facts).parent("finale_evidence_package") == "broadcast_chamber"
