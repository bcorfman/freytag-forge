from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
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
    return state


def _with_passage(state: RuntimeState, **fields) -> RuntimeState:
    passage = Passage(id="tell_moment", scene_id="1A", notes=("A discovery is made.",), **fields)
    state.package = state.package.model_copy(
        update={"world": state.package.world.model_copy(update={"passages": (passage,)})}
    )
    return state


def _reply(prose: str, **overrides):
    value = {
        "prose": prose,
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": "o1",
    }
    value.update(overrides)
    return value


def _prose() -> str:
    return "Claire finds a memory card taped beneath the CJD drawer, and Josie is on her mind."


def _review():
    return {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}


def test_told_passage_removes_protected_instruction_and_its_not_yet_known_line():
    state = _with_passage(_state(), tells=CLAIM)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")

    payload = build_draft_payload(state, command="Search the drawer.", projection=projection)

    assert any("The moment list is notes, not sentences." in line for line in payload["instructions"])
    assert "Leave protected discovery text to the game." not in payload["instructions"]
    assert "Whether Josie left anything behind for Claire." not in payload.get("not_known_yet", [])


def test_told_passage_publishes_model_prose_once_and_commits_discovery():
    state = _with_passage(_state(), tells=CLAIM)
    prose = _prose()

    result = run_draft_line(
        state,
        "Search the drawer.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _reply(prose)},
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
    )

    assert result.published == prose
    assert result.published.count(prose) == 1
    assert result.records[0].deliveries == [CLAIM]


def test_told_passage_repairs_missing_terms_then_falls_back_to_authored_text():
    state = _with_passage(_state(), tells=CLAIM)
    first = _reply("Claire finds something beneath the drawer.")
    second = _reply("Claire finds something beneath the drawer.")
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": first},
            {"kind": "draft", "piece": 1, "reply": second},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )

    result = run_draft_line(state, "Search the drawer.", fake)

    assert len(fake.log) == 3
    assert "memory card" in fake.log[1]["payload"]["repair"]["problems"][0]["problem"]
    assert result.records[-1].deliveries == [CLAIM]
    assert result.published != first["prose"]

    already_used_state = _with_passage(_state(), tells=CLAIM)
    already_used = run_draft_line(
        already_used_state,
        "Search the drawer.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _reply(first["prose"])},
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
        repair_used=True,
    )
    assert already_used.records[-1].deliveries == [CLAIM]


def test_told_passage_sets_fact_only_when_published_text_contains_all_words():
    state = _with_passage(_state(), tells=CLAIM, sets="friend_abduction_suspicion", words=("memory card", "Josie"))
    result = run_draft_line(
        state,
        "Search the drawer.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _reply(_prose())},
                {"kind": "review", "piece": 1, "reply": _review()},
            ]
        ),
    )

    assert any(fact.predicate == "friend_abduction_suspicion" and fact.value == "true" for fact in state.facts.asserted)
    assert result.records[0].outcome == "committed"
