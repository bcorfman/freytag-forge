"""A reply that names a thing with the wrong owner in front of it does not bind to someone else's thing."""

from __future__ import annotations

import pytest

from storygame.runtime.draft_names import bind_name
from tests.test_1a_five_run_fixes import _state


@pytest.mark.parametrize(
    ("name", "entity_id"),
    [
        ("Josephine's reading glasses", "friend_reading_glasses"),
        ("Claire's truck", "player_truck"),
        ("Josephine's phone", "friend_phone"),
        ("Claire's phone", "player_phone"),
    ],
)
def test_the_right_owner_still_binds(name: str, entity_id: str) -> None:
    state = _state(3, "kitchen")

    binding = bind_name(state, name)

    assert binding.status == "bound"
    assert binding.entity_id == entity_id


@pytest.mark.parametrize("name", ["Josephine's truck", "Frank's phone"])
def test_the_wrong_owner_is_unavailable(name: str) -> None:
    state = _state(3, "kitchen")

    assert bind_name(state, name).status == "unavailable"
