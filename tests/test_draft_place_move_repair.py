from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.test_1a_five_run_fixes import _state
from tests.test_draft_missing_move import _reply


def _walk_in_without_moving():
    state = _state(9, "side_yard")
    first = _reply("Kristin walks into Michelle's kitchen and looks under the table.")
    first["attempt"]["about"] = ["Michelle's kitchen"]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first} for _ in range(2)])
    run_draft_line(state, "Look under the kitchen table.", fake)
    return fake


def test_the_repair_for_an_unmoved_place_asks_to_move_the_player_or_keep_her_put():
    fake = _walk_in_without_moving()

    assert fake.log[1]["payload"]["repair"]["problems"] == [
        {
            "field": "attempt.about.0",
            "problem": (
                "Your reply is about Michelle's kitchen, but no change moves Kristin there. If your story text has "
                "Kristin go there, add the place change. If she stays where she is, rewrite the story text so she "
                "stays."
            ),
        }
    ]


def test_the_reply_format_tells_the_model_to_list_places_the_player_is_taken_into():
    fake = _walk_in_without_moving()

    assert fake.log[0]["payload"]["reply_format"]["attempt"]["about"] == (
        "Names of the things and people the command is about, and any place your story text takes Kristin into."
    )
