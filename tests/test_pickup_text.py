from pathlib import Path

import pytest

from storygame.runtime.capture import WorldCapture
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.taking import take_before_put
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw
from tests.test_taking import Item, make_world, package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
DRAWER_LINE = (
    "Whoever came for her tablet never bothered with this drawer. "
    "It comes out of its place without disturbing anything else."
)


def _provider(state: RuntimeState, *responses: object) -> ItemFactsProvider:
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    provider._test_responses = list(responses)
    return provider


def _stub_request(monkeypatch: pytest.MonkeyPatch) -> None:
    def request(provider: ItemFactsProvider, _payload: object) -> object:
        return provider._test_responses.pop(0)

    monkeypatch.setattr("storygame.runtime.cloudflare.CloudflareTurnProvider._request", request)


def _engine(monkeypatch: pytest.MonkeyPatch, command: str, *, held: bool) -> tuple[RuntimeEngine, WorldCapture]:
    _stub_request(monkeypatch)
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("friend_drawer", "open").ok
    name = command.removeprefix("Take the ").removesuffix(".")
    response = {
        "segments": [{"kind": "narration", "text": "The player takes the item."}],
        "item_facts": {name: {"held_by": sw("$player.first")}} if held else {},
    }
    provider = _provider(state, {"refers": [name], "same_as": {}}, response)

    def ask(_state: object, questions: object) -> dict[str, object]:
        if set(questions) == {"moves_thing", "picks_up_thing"}:
            return {"moves_thing": {"noul": 0.1}, "picks_up_thing": {"noul": 0.9}}
        return {question: True for question in questions}

    capture = WorldCapture(provider, ask)
    return RuntimeEngine(state, provider, capture=capture), capture


@pytest.mark.parametrize("item_name", ("pens", "binder clips", "stapler", "spare batteries"))
def test_plain_take_of_any_drawer_item_delivers_the_drawer_line(
    monkeypatch: pytest.MonkeyPatch, item_name: str
) -> None:
    engine, capture = _engine(monkeypatch, f"Take the {item_name}.", held=True)

    result = engine.turn(f"Take the {item_name}.")
    texts = [segment.text for segment in result.segments]

    assert texts[-1] == DRAWER_LINE
    assert texts.count(DRAWER_LINE) == 1
    assert capture.last_after["pickup_texts"] == [DRAWER_LINE]


def test_taking_two_items_delivers_the_line_once(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_request(monkeypatch)
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("friend_drawer", "open").ok
    provider = _provider(
        state,
        {"refers": ["pens", "stapler"], "same_as": {}},
        {
            "segments": [{"kind": "narration", "text": "The player takes both items."}],
            "item_facts": {
                "pens": {"held_by": sw("$player.first")},
                "stapler": {"held_by": sw("$player.first")},
            },
        },
    )

    def ask(_state: object, questions: object) -> dict[str, object]:
        if set(questions) == {"moves_thing", "picks_up_thing"}:
            return {"moves_thing": {"noul": 0.1}, "picks_up_thing": {"noul": 0.9}}
        return {question: True for question in questions}

    capture = WorldCapture(provider, ask)

    result = RuntimeEngine(state, provider, capture=capture).turn("Take the pens and the stapler.")
    texts = [segment.text for segment in result.segments]

    assert texts[-1] == DRAWER_LINE
    assert texts.count(DRAWER_LINE) == 1


def test_a_take_that_does_not_land_shows_no_line(monkeypatch: pytest.MonkeyPatch) -> None:
    engine, capture = _engine(monkeypatch, "Take the stapler.", held=False)

    result = engine.turn("Take the stapler.")

    assert DRAWER_LINE not in [segment.text for segment in result.segments]
    assert capture.last_after["pickup_texts"] == []


def test_an_item_outside_a_container_or_with_its_own_take_text_is_unchanged() -> None:
    drawer = Item("drawer", "drawer", fixed=True, contents_take_text=DRAWER_LINE, kind="container")
    own_text = Item("own", "widget", take_text=sw("$player.first picked up the widget."))
    outside = Item("outside", "token")
    world = make_world([drawer, own_text, outside], {"drawer": "park_bench", "own": "drawer", "outside": "park"})

    own_result = take_before_put(world, package([drawer, own_text, outside]), "Take the widget.", lambda *_: True)
    outside_result = take_before_put(world, package([drawer, own_text, outside]), "Take the token.", lambda *_: True)

    assert own_result.pickup_texts == ()
    assert outside_result.pickup_texts == ()
