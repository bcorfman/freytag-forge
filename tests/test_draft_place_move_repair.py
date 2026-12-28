from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from tests.story_words import sw
from tests.test_1a_five_run_fixes import _parent, _state
from tests.test_draft_missing_move import _reply


def _walk_in_without_moving():
    state = _state(9, "side_yard")
    first = _reply(sw("$player.first walks into $friend.first's kitchen and looks under the table."))
    first["attempt"]["about"] = [sw("$friend.first's kitchen")]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first} for _ in range(2)])
    run_draft_line(state, "Look under the kitchen table.", fake)
    return fake


def test_the_repair_for_an_unmoved_place_asks_to_move_the_player_or_keep_her_put():
    fake = _walk_in_without_moving()

    assert fake.log[1]["payload"]["repair"]["problems"] == [
        {
            "field": "attempt.about.0",
            "problem": (
                sw(
                    "Your reply is about $friend.first's kitchen, but no change moves $player.first t"
                    "here. If your story text has "
                    "$player.first go there, add the place change. If she stays where she is, rewrite"
                    " the story text so she "
                    "stays."
                )
            ),
        }
    ]


def test_the_reply_format_tells_the_model_to_list_places_the_player_is_taken_into():
    fake = _walk_in_without_moving()

    assert fake.log[0]["payload"]["reply_format"]["attempt"]["about"] == (
        sw(
            "Names of the things and people the command is about, and any place your story te"
            "xt takes $player.first into."
        )
    )


def _reply_adding_a_thing_to(parent, *, changes=()):
    reply = _reply(
        sw("$player.first goes into the kitchen and looks under the table. A scrap of tape is stuck to the leg.")
    )
    reply["attempt"]["about"] = ["kitchen table"]
    reply["additions"] = [
        {"ref": "new1", "name": "scrap of tape", "kind": "thing", "parent": parent, "description": "stuck to the leg"}
    ]
    reply["changes"] = list(changes)
    return reply


def test_a_new_thing_placed_in_another_room_asks_for_the_player_move():
    state = _state(9, "side_yard")
    first = _reply_adding_a_thing_to("kitchen")
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first} for _ in range(2)])

    run_draft_line(state, "Look under the kitchen table.", fake)

    assert len(fake.log) == 2
    assert fake.log[1]["payload"]["repair"]["problems"] == [
        {
            "field": "additions.0.parent",
            "problem": (
                sw(
                    "Your reply is about $friend.first's kitchen, but no change moves $player.first t"
                    "here. If your story text has "
                    "$player.first go there, add the place change. If she stays where she is, rewrite"
                    " the story text so she "
                    "stays."
                )
            ),
        }
    ]


def test_the_repair_that_moves_the_player_lands_her_in_the_room():
    state = _state(9, "side_yard")
    first = _reply_adding_a_thing_to("kitchen")
    moved = _reply_adding_a_thing_to(
        "kitchen",
        changes=(
            {
                "op": "place",
                "thing": sw("$player.first"),
                "to": sw("$friend.first's kitchen"),
                "by": sw("$player.first"),
            },
        ),
    )
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}, {"kind": "draft", "piece": 1, "reply": moved}])

    run_draft_line(state, "Look under the kitchen table.", fake)

    assert _parent(state) == "kitchen"


def test_a_new_thing_placed_where_the_player_already_is_needs_no_repair():
    state = _state(9, "side_yard")
    first = _reply_adding_a_thing_to("side yard")
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": first}])

    run_draft_line(state, "Look under the kitchen table.", fake)

    assert len(fake.log) == 1
