"""Runtime Jev question builders share the bench payloads and fail closed."""

from __future__ import annotations

import json

from bench.jev_use import ask_moves_thing, ask_needs_to_stand, ask_same_or_part, ask_uses_thing
from storygame.runtime.jev import JevClient
from storygame.runtime.jev_questions import (
    boards_vehicle,
    moves_thing,
    needs_to_stand,
    opens_container,
    same_or_part,
    searches_underneath,
    thing_command_kind,
    uses_thing,
)
from tests.story_words import sw


class _Response:
    def __init__(self, body: object) -> None:
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def test_runtime_questions_post_same_input_through_jev_client() -> None:
    environment = {"CLOUDFLARE_ACCOUNT_ID": "account", "CLOUDFLARE_AI_TOKEN": "token"}
    calls = [
        (
            ask_uses_thing,
            uses_thing,
            ("Read the files on my laptop.", sw("$player.first's laptop")),
            "uses_thing",
        ),
        (
            ask_moves_thing,
            moves_thing,
            (sw("Put $friend.first's photograph in my pocket."), sw("$friend.first's photograph")),
            "moves_thing",
        ),
        (
            ask_needs_to_stand,
            needs_to_stand,
            ("Go out to the truck.", "wooden chair", ("workstation", sw("$player.first's laptop"))),
            "needs_to_stand",
        ),
        (
            ask_same_or_part,
            same_or_part,
            (
                "Search the guard's desk.",
                "The guard points to the desk.",
                "Are the desk and the console the same thing?",
                "the desk and the console are the same thing",
                {"name": sw("$player.first")},
                {"name": "console"},
            ),
            "same_or_part",
        ),
    ]

    for bench_function, runtime_function, arguments, key in calls:
        bench_body = {}

        def bench_opener(request, timeout, *, body=bench_body, answer_key=key):
            body["body"] = json.loads(request.data)
            return _Response(
                {
                    "success": True,
                    "result": {"state": "Completed", "result": {"answers": {answer_key: {"noul": 0.8}}}},
                }
            )

        assert bench_function(*arguments, environment=environment, opener=bench_opener) is True

        runtime_body = {}

        def runtime_opener(request, timeout, *, body=runtime_body, answer_key=key):
            body["body"] = json.loads(request.data)
            return _Response({"answers": {answer_key: {"type": "noul", "noul": 0.8}}})

        client = JevClient("https://worker.example", "token", opener=runtime_opener)
        assert runtime_function(client.ask, *arguments) is True
        assert runtime_body["body"]["input"] == bench_body["body"]["input"]


def test_runtime_questions_fail_closed() -> None:
    functions = (
        (uses_thing, ("Read the files on my laptop.", sw("$player.first's laptop")), "uses_thing"),
        (moves_thing, ("Put the photograph in my pocket.", "photograph"), "moves_thing"),
        (needs_to_stand, ("Go out to the truck.", "chair", ()), "needs_to_stand"),
        (same_or_part, ("Search the desk.", "", "Are they the same?", "they are the same", {}, {}), "same_or_part"),
    )
    for function, arguments, key in functions:
        assert function(lambda *_args: None, *arguments) is None
        assert function(lambda *_args: (_ for _ in ()).throw(RuntimeError("offline")), *arguments) is None
        assert function(lambda *_args: {}, *arguments) is None
        assert function(lambda *_args, answer_key=key: {answer_key: {"noul": "yes"}}, *arguments) is None


def test_thing_command_kind_batches_both_questions_and_parses_pair() -> None:
    captured = {}

    def ask(_state, questions):
        captured.update(questions)
        return {"moves_thing": {"noul": 0.2}, "picks_up_thing": {"noul": 0.9}}

    assert thing_command_kind(ask, "Pick up the phone.", "phone") == (False, True)
    assert set(captured) == {"moves_thing", "picks_up_thing"}


def test_thing_command_kind_reuses_moves_thing_question() -> None:
    moves_questions = {}
    kind_questions = {}

    def capture_for(target):
        def ask(_state, questions):
            target.update(questions)
            return {key: {"noul": 0.0} for key in questions}

        return ask

    moves_thing(capture_for(moves_questions), "Put down the phone.", "phone")
    thing_command_kind(capture_for(kind_questions), "Put down the phone.", "phone")

    assert kind_questions["moves_thing"] == moves_questions["moves_thing"]


def test_thing_command_kind_failure_is_memberwise_none() -> None:
    assert thing_command_kind(lambda *_: {"moves_thing": {"noul": 0.9}}, "Pick up phone", "phone") == (True, None)


def test_boards_vehicle_question_uses_boarding_wording() -> None:
    captured = {}

    def ask(_state, questions):
        captured.update(questions)
        return {"boards_vehicle": {"noul": 0.0}}

    assert boards_vehicle(ask, "Walk over to the vehicle.", "vehicle") is False

    question = captured["boards_vehicle"]
    assert question["type"] == "noul"
    instructions = question["instructions"].lower()
    true_criterion = question["criteria"]["true"].lower()
    false_criterion = question["criteria"]["false"].lower()

    for text in ("go to the vehicle to use it", "get into it", "sit in it", "drive it"):
        assert text in instructions
        assert text in true_criterion
    for text in (
        "walks over to",
        "walks up to",
        "approaches",
        "looks at",
        "touches",
        "talks about",
        "leaves",
        "not boarding",
    ):
        assert text in false_criterion


def test_opens_container_question_uses_opening_wording() -> None:
    captured = {}

    def ask(_state, questions):
        captured.update(questions)
        return {"opens_container": {"noul": 1.0}}

    assert opens_container(ask, "Open the box.", "box") is True

    question = captured["opens_container"]
    assert question["type"] == "noul"
    assert question["instructions"] == (
        "Decide whether the command has the player open the container. "
        "Opening it, pulling it open or out, searching it, or going inside, in, into, or through it counts. "
        "Checking, inspecting, examining, or looking at it does not."
    )
    assert question["criteria"]["true"] == (
        "The command opens the container, pulls it open, pulls it out, searches it, or says inside, in, into, "
        "or through the container. The player looks, feels, or reaches there."
    )
    assert question["criteria"]["false"] == (
        "The command does not open the container, does not search it, and does not say inside, in, into, or through. "
        "A command that only checks, inspects, examines, looks at, closes, locks, touches, moves, carries, or talks "
        "about the container, or goes behind or on top of it, is false."
    )


def test_opens_container_preserves_payload_and_noul_results() -> None:
    payload = {}

    def ask_high(state, questions):
        payload["state"] = state
        payload["questions"] = questions
        return {"opens_container": {"noul": 0.51}}

    assert opens_container(ask_high, "Look inside the drawer.", "drawer") is True
    assert payload["state"] == {"command": "Look inside the drawer.", "container": "drawer"}

    def ask_low(_state, _questions):
        return {"opens_container": {"noul": 0.5}}

    assert opens_container(ask_low, "Inspect the drawer.", "drawer") is False
    assert opens_container(lambda _state, _questions: {}, "Inspect the drawer.", "drawer") is None


def test_searches_underneath_question_uses_under_surface_wording() -> None:
    captured = {}

    def ask(_state, questions):
        captured.update(questions)
        return {"searches_underneath": {"noul": 1.0}}

    assert searches_underneath(ask, "Feel beneath the tray.", "tray") is True

    question = captured["searches_underneath"]
    assert question["type"] == "noul"
    assert (
        question["instructions"] == "Decide whether the command tells the player to go under the thing. "
        "The command must say under, underneath, beneath, below, or the underside of the thing."
    )
    assert (
        question["criteria"]["true"]
        == "The command says under, underneath, beneath, below, or the underside of the thing. "
        "The player searches, feels, reaches, or looks there."
    )
    assert (
        question["criteria"]["false"]
        == "The command does not say under, underneath, beneath, below, or the underside. "
        "A command that only searches, checks, examines, inspects, opens, touches, moves, carries, "
        "or looks inside, behind, or on top of the thing is false."
    )


def test_searches_underneath_preserves_payload_and_noul_results() -> None:
    payload = {}

    def ask_high(_state, questions):
        payload["state"] = _state
        payload["questions"] = questions
        return {"searches_underneath": {"noul": 0.51}}

    assert searches_underneath(ask_high, "Search under the cot.", "cot") is True
    assert payload["state"] == {"command": "Search under the cot.", "thing": "cot"}

    def ask_low(_state, _questions):
        return {"searches_underneath": {"noul": 0.5}}

    assert searches_underneath(ask_low, "Search under the cot.", "cot") is False
    assert searches_underneath(lambda _state, _questions: {}, "Search under the cot.", "cot") is None
