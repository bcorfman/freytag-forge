from pathlib import Path

from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import (
    apply_scene_placements,
    apply_world_effects,
    world_for,
)
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _scene_1b_state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "1B"
    apply_scene_placements(PACKAGE, state.facts, "1B")
    return state


def test_scene_1b_places_the_drop_and_truck() -> None:
    state = _scene_1b_state()
    world = world_for(PACKAGE, state.facts)

    for item_id in ("route_clue", "coded_clue", "friend_photograph"):
        assert world.parent(item_id) == "park_bench"
        assert world.relation(item_id) == "under"
        assert world.is_hidden(item_id)

    state.facts.assert_fact(Fact(predicate="bench_clues_recovered", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)
    for item_id in ("route_clue", "coded_clue", "friend_photograph"):
        assert world.parent(item_id) == "player"
        assert not world.is_hidden(item_id)

    assert world.parent("player_truck") == "los_angeles_park"
    assert "los_angeles_park" in world.chain("player_laptop")


def test_identified_theorist_accompanies_player_into_the_truck() -> None:
    state = _scene_1b_state()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("theorist") == "los_angeles_park"
    state.facts.assert_fact(Fact(predicate="theorist_identified", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)

    assert world.move("player", "player_truck").ok
    assert world.parent("theorist") == "truck_passenger_seat"


def test_unidentified_theorist_stays_in_the_park() -> None:
    state = _scene_1b_state()
    world = world_for(PACKAGE, state.facts)

    assert world.parent("theorist") == "los_angeles_park"
    assert world.move("player", "player_truck").ok
    assert world.parent("theorist") == "los_angeles_park"


def test_identified_theorist_is_alongside_player_at_the_park_bench() -> None:
    state = _scene_1b_state()
    world = world_for(PACKAGE, state.facts)
    state.facts.assert_fact(Fact(predicate="theorist_identified", subject="story", value="true"))
    apply_world_effects(PACKAGE, state.facts)

    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
    )
    assert world.move("player", "park_bench").ok
    provider._selected_names = [sw("$player.first")]
    assert sw("With $player.first: $theorist.first.") in provider._things_block(narration=True)
    assert world.move("player", "player_truck").ok
    assert world.parent("theorist") == "truck_passenger_seat"
