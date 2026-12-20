from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_bench_item_facts import PACKAGE, _seeded_provider


def _seated_provider():
    provider = _seeded_provider()
    assert provider._world().move("player", "workstation_chair").ok
    return provider


def _assert_seated_reply(place):
    provider = _seated_provider()

    _, issues = provider.apply_item_facts({sw("$player.first"): {"place": place}}, player_input="Examine the drawer.")

    assert world_for(PACKAGE, provider.state.facts).parent("player") == "workstation_chair"
    assert issues == []


def test_seated_reply_to_kitchen_stays_in_chair():
    _assert_seated_reply("Josephine's kitchen")


def test_seated_reply_to_the_kitchen_stays_in_chair():
    _assert_seated_reply("the kitchen")


def test_seated_reply_to_furniture_stays_in_chair():
    _assert_seated_reply("Josephine's workstation")


def test_seated_reply_to_chair_stays_in_chair():
    _assert_seated_reply("wooden chair")


def test_seated_reply_to_back_hall_moves_there():
    provider = _seated_provider()

    _, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "back hall"}}, player_input="Go to the back hall."
    )

    assert world_for(PACKAGE, provider.state.facts).parent("player") == "back_hall"
    assert issues == []


def test_seated_reply_keeps_stay_seated_prompt_rule():
    provider = _seated_provider()

    _, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "Josephine's kitchen"}}, player_input="Examine the drawer."
    )

    assert world_for(PACKAGE, provider.state.facts).parent("player") == "workstation_chair"
    assert issues == []
    assert sw("$player.first stays sitting in the wooden chair.") in provider._system_prompt(opening=False)


def test_unseated_reply_keeps_existing_behavior():
    provider = _seeded_provider()

    _, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "Josephine's workstation"}}, player_input="Go to the workstation."
    )

    assert world_for(PACKAGE, provider.state.facts).parent("player") == "kitchen"
    assert issues == []

    _, issues = provider.apply_item_facts(
        {sw("$player.first"): {"place": "back hall"}}, player_input="Go to the back hall."
    )

    assert world_for(PACKAGE, provider.state.facts).parent("player") == "back_hall"
    assert issues == []
