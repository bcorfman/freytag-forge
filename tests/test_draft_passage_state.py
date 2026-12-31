from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import Passage

ROOT = Path(__file__).parents[1]
CLAIM = "k_sl_1a_b_r0"


def _state() -> RuntimeState:
    package = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    for reveal_id in ("k_sl_1a_f_r1", "k_sl_1a_f_r3"):
        reveal = package.knowledge_indexes.by_id[reveal_id]
        for effect in reveal.establishes:
            state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()))
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=reveal_id, value="true"))
        state.fired_event_ids.add(reveal.source.storylet_id)
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    return state


def _reply(prose: str, **overrides):
    value = {
        "prose": prose,
        "attempt": {"about": ["memory card", "Josie"], "relocates": ["memory card"]},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": "o1",
    }
    value.update(overrides)
    return value


def _review():
    return {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}


def test_passage_uses_request_state_when_reply_moves_its_holding():
    state = _state()
    passage = Passage(
        id="tell_moment",
        scene_id="1A",
        notes=("A discovery is made.",),
        holding="key_evidence",
        tells=CLAIM,
        sets="friend_abduction_suspicion",
        words=("memory card", "Josie"),
    )
    state.package = state.package.model_copy(
        update={"world": state.package.world.model_copy(update={"passages": (passage,)})}
    )
    prose = "Claire finds a memory card taped beneath the CJD drawer, and Josie is on her mind."

    result = run_draft_line(
        state,
        "Search the drawer.",
        FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": _reply(
                        prose,
                        changes=[{"op": "place", "thing": "memory card", "to": "kitchen", "by": "Claire"}],
                    ),
                },
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
    )

    assert result.published == prose
    assert result.records[0].changes[0].to == "kitchen"
    assert any(fact.predicate == "friend_abduction_suspicion" and fact.value == "true" for fact in state.facts.asserted)
