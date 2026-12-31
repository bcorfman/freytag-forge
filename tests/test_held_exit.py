from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")


def _state(turn_index: int) -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.turn_index = turn_index
    state.fired_event_ids.update(event.id for event in PACKAGE.pacing.events if event.at_turn < 10)
    world = world_for(PACKAGE, state.facts)
    assert world.move("player", "friend_home", by="player").ok
    assert world.move("officer", "friend_home", by="player").ok
    for fact_id in ("patrol_on_scene", "patrol_in_house", "officer_demanded_card"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return state


def _model() -> FakeModel:
    return FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": "Claire waits.",
                    "attempt": {"about": [], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )


def test_due_beat_request_carries_appended_text_on_due_turn() -> None:
    model = _model()
    run_draft_line(_state(9), "Wait.", model)

    beat = next(
        realization.text
        for event in PACKAGE.pacing.events
        if event.id == "patrol_leaves_1a"
        for realization in event.realizations
        if realization.when
    )
    instructions = model.requests[0].payload["instructions"]
    assert f"After your reply, the game will add this exact text: {beat}" in instructions
    assert "Do not write this event yourself." in instructions


def test_due_beat_request_omits_appended_text_on_other_turn() -> None:
    model = _model()
    run_draft_line(_state(8), "Wait.", model)

    assert not any(
        "After your reply, the game will add this exact text:" in line
        for line in model.requests[0].payload["instructions"]
    )


def test_held_repair_drops_conditional_passage_notes() -> None:
    payload = {
        "instructions": ["The moment list is notes, not sentences."],
        "moment": {
            "if": "IF THE COMMAND gives the card to the officer",
            "notes": ["he leaves, taking the card"],
        },
        "scene": {"people": [{"name": "the officer"}]},
    }

    repaired = repair_payload(
        payload,
        previous_reply="{}",
        refusals=[{"step": 9, "code": "held_story_move", "fields": ["changes.0"]}],
        first_reply={"changes": [{"thing": "memory card"}]},
    )

    assert "moment" not in repaired
    assert all("IF THE COMMAND" not in line for line in repaired["instructions"])
    assert all("he leaves, taking the card" not in line for line in repaired["instructions"])


def test_held_repair_next_attention_uses_listed_person_and_preserves_stopped_thing() -> None:
    repaired = repair_payload(
        {
            "instructions": [],
            "scene": {"people": [{"name": "the officer"}]},
            "opportunities": [{"handle": "o1", "earn_when": "give the card to the officer"}],
        },
        previous_reply="{}",
        refusals=[{"step": 9, "code": "held_story_move", "fields": ["changes.0"]}],
        first_reply={"changes": [{"thing": "memory card"}]},
    )

    text = "\n".join(repaired["instructions"])
    assert "End with the protagonist's attention on the officer, which is still possible here." in text
    assert "Do not move toward handing over or using up memory card." in text
