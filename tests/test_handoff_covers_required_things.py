from __future__ import annotations

from types import SimpleNamespace

from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.observation import ObservationRequest
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from tests.test_observation_prompt import PACKAGE


def _provider(*, delivery_text: str | None) -> ItemFactsProvider:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = ItemFactsProvider(
        worker_url="",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    provider.observation_request = ObservationRequest("Open the drawer.", "open", "friend_drawer")
    if delivery_text is not None:
        provider.authored_handoff = SimpleNamespace(delivery_text=delivery_text)
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("friend_drawer", "open").ok
    return provider


def test_things_named_in_the_handoff_text_are_not_demanded_of_the_narrator() -> None:
    provider = _provider(delivery_text="The drawer reveals the pens and the stapler.")

    prompt = provider._section_user_prompt({})

    assert "- Show these in your reply: binder clips, spare batteries." in prompt
    assert "pens" not in prompt.split("Show these in your reply:", 1)[1].split("\n", 1)[0]
    assert "stapler" not in prompt.split("Show these in your reply:", 1)[1].split("\n", 1)[0]


def test_things_the_handoff_text_does_not_name_are_still_demanded() -> None:
    provider = _provider(delivery_text="The drawer reveals the pens and the stapler.")

    prompt = provider._section_user_prompt({})

    assert "binder clips" in prompt
    assert "spare batteries" in prompt


def test_the_whole_line_is_dropped_when_nothing_remains() -> None:
    provider = _provider(delivery_text="The drawer reveals pens, binder clips, spare batteries, and a stapler.")

    prompt = provider._section_user_prompt({})

    assert "Show these in your reply:" not in prompt


def test_a_turn_with_no_handoff_keeps_the_list_unchanged() -> None:
    provider = _provider(delivery_text=None)

    prompt = provider._section_user_prompt({})

    assert "- Show these in your reply: binder clips, pens, spare batteries, stapler." in prompt
