from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_remembered import INSTRUCTION
from storygame.runtime.draft_request import build_draft_payload
from storygame.runtime.draft_review import review_payload
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_turn import state_for


def _payload(state, earlier=()):
    return build_draft_payload(
        state,
        command="Wait.",
        projection=KnowledgeProjector().project(state, PLAYER_AUDIENCE, ""),
        earlier=earlier,
    )


def _thread(state, number, kind, thing, target=None, promiser=None, deadline=None, text=None):
    values = {
        "kind": kind,
        "thing": thing,
        "target": target,
        "promiser": promiser,
        "deadline": deadline,
        "status": "open",
        "text": text,
    }
    for predicate, value in values.items():
        if value is not None:
            state.facts.assert_fact(Fact(predicate=f"thread_{predicate}", subject=f"t{number}", value=str(value)))


def test_open_threads_are_sent_in_view_up_to_three():
    state = state_for()
    _thread(state, 1, "lead", "back_door", "goal")
    _thread(state, 2, "obstacle", "back_door_deadbolt", "back_door")
    _thread(state, 3, "promise", "manuscript_pages", "manuscript_pages", "player", 0, "Keep the pages safe.")
    _thread(state, 4, "lead", "back_door_splinters", "goal")
    _thread(state, 5, "plain", "back_door")

    assert _payload(state)["open_threads"] == [
        {"handle": "t1", "kind": "lead", "thing": "the back door", "points_to": "the goal"},
        {
            "handle": "t2",
            "kind": "obstacle",
            "thing": "the back door deadbolt",
            "points_to": "the back door",
        },
        {
            "handle": "t3",
            "kind": "promise",
            "thing": "the manuscript pages",
            "points_to": sw("what $player.first promised"),
            "promise": "Keep the pages safe.",
        },
    ]


def test_plain_things_are_not_listed():
    state = state_for()
    _thread(state, 1, "plain", "back_door")
    assert "open_threads" not in _payload(state)


def test_a_new_scene_brings_back_one_detail_once():
    state = state_for()
    world = world_for(state.package, state.facts)
    created = world.create("brass key", "player", player_turn=True)
    assert created.ok
    assert world.set_description(created.id, "A warm brass key with a nick in its bow.").ok
    state.current_scene_id = "1B"
    state.scene_entered_at_turn = state.turn_index
    fake = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first waits."),
                    "attempt": {"about": [], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": None,
                },
            },
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": sw("$player.first waits again."),
                    "attempt": {"about": [], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [],
                    "commitments": [],
                    "discovery": None,
                },
            },
        ]
    )

    first = run_draft_line(state, "Wait.", fake, line_index=1)
    assert fake.log[0]["payload"]["remembered"] == {
        "thing": "the brass key",
        "description": "A warm brass key with a nick in its bow.",
    }
    assert fake.log[0]["payload"]["instructions"].count(INSTRUCTION) == 1
    assert first.records[0].cues[-1].model_dump() == {
        "kind": "remembered",
        "thread_id": None,
        "entity_id": created.id,
        "opportunity_id": None,
    }
    second = run_draft_line(state, "Wait.", fake, earlier=first.records, line_index=2)
    assert "remembered" not in fake.log[1]["payload"]
    assert INSTRUCTION not in fake.log[1]["payload"]["instructions"]
    assert not any(cue.kind == "remembered" for cue in second.records[0].cues)


def test_the_review_gets_neither_part():
    payload = review_payload(
        command="Wait.",
        draft=sw("$player.first waits."),
        changes=[],
        discovery=None,
        facts=[],
        scene={"protagonist": sw("$player.first"), "place": "the kitchen", "things": [], "people": [], "custody": []},
    )
    assert "open_threads" not in payload
    assert "remembered" not in payload
