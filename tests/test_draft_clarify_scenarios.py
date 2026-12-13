from __future__ import annotations

from dataclasses import dataclass, replace

import pytest

from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_turn import _add_shared, _clarify_result, payload, state_for


@dataclass(frozen=True)
class Scenario:
    name: str
    shared: tuple[tuple[str, str, str], ...] = ()
    shared_alias: str | None = None
    opening_first: bool = False
    clarify: tuple[str, ...] = ()
    attempt: dict | None = None
    changes: tuple[dict, ...] = ()
    published: str | None = None
    refusals: list[dict] | None = None
    stop: str | None = None
    turn_unchanged: bool = False
    changes_empty: bool = False


SCENARIOS = (
    Scenario(
        "clarify_publishes_the_engine_question",
        clarify=("drawer", "back door"),
        published="Do you mean the drawer or the back door?",
        stop="clarification",
        turn_unchanged=True,
    ),
    Scenario(
        "clarify_question_uses_engine_names_not_reply_strings",
        clarify=("tea mug", "deadbolt"),
        published="Do you mean the mug of tea or the back door deadbolt?",
        stop="clarification",
        turn_unchanged=True,
    ),
    Scenario(
        "clarify_with_an_unknown_name_goes_to_repair",
        clarify=("drawer", "not a thing"),
        refusals=[{"step": 5, "code": "name_not_available", "fields": ["clarify.1"]}],
    ),
    Scenario(
        "clarify_naming_one_thing_twice_goes_to_repair",
        clarify=("mug of tea", "tea mug"),
        refusals=[{"step": 5, "code": "clarify_invalid", "fields": ["clarify"]}],
    ),
    Scenario(
        "clarify_stops_before_the_rest_of_the_draft",
        clarify=("drawer", "back door"),
        changes=({"op": "state", "thing": "drawer", "value": "open", "by": sw("$player.first")},),
        published="Do you mean the drawer or the back door?",
        stop="clarification",
        turn_unchanged=True,
        changes_empty=True,
    ),
    Scenario(
        "a_shared_thing_name_asks_which_one",
        shared=(("created_z", "zebra", "thing"), ("created_a", "apple", "thing")),
        shared_alias="same thing",
        changes=({"op": "place", "thing": "same thing", "to": sw("$player.first"), "by": sw("$player.first")},),
        published="Do you mean the apple or the zebra?",
        stop="clarification",
        turn_unchanged=True,
    ),
    Scenario(
        "a_shared_thing_name_after_an_opening_discards_it",
        shared=(("created_z", "zebra", "thing"), ("created_a", "apple", "thing")),
        shared_alias="same thing",
        opening_first=True,
        changes=(
            {"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": sw("$player.first")},
            {"op": "place", "thing": "same thing", "to": sw("$player.first"), "by": sw("$player.first")},
        ),
        published="Do you mean the apple or the zebra?",
        stop="clarification",
        turn_unchanged=True,
        changes_empty=True,
    ),
    Scenario(
        "things_with_the_same_shown_name_go_to_repair",
        shared=(("created_a", "same thing", "thing"), ("created_b", "same thing", "thing")),
        changes=({"op": "place", "thing": "same thing", "to": sw("$player.first"), "by": sw("$player.first")},),
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.thing"]}],
    ),
    Scenario(
        "a_shared_destination_asks_when_the_attempt_is_about_it",
        shared=(("bowl_a", "alpha bowl", "container"), ("bowl_z", "zeta bowl", "container")),
        shared_alias="bowl",
        attempt={"about": ["bowl"], "relocates": []},
        changes=({"op": "place", "thing": sw("$friend.first's phone"), "to": "bowl", "by": sw("$player.first")},),
        published="Do you mean the alpha bowl or the zeta bowl?",
        stop="clarification",
        turn_unchanged=True,
    ),
    Scenario(
        "a_shared_destination_asks_when_the_attempt_relocates_it",
        shared=(("bowl_a", "alpha bowl", "container"), ("bowl_z", "zeta bowl", "container")),
        shared_alias="bowl",
        attempt={"about": [], "relocates": ["bowl"]},
        changes=({"op": "place", "thing": sw("$friend.first's phone"), "to": "bowl", "by": sw("$player.first")},),
        published="Do you mean the alpha bowl or the zeta bowl?",
        stop="clarification",
        turn_unchanged=True,
    ),
    Scenario(
        "a_shared_destination_the_attempt_does_not_name_goes_to_repair",
        shared=(("bowl_a", "alpha bowl", "container"), ("bowl_z", "zeta bowl", "container")),
        shared_alias="bowl",
        changes=({"op": "place", "thing": sw("$friend.first's phone"), "to": "bowl", "by": sw("$player.first")},),
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.to"]}],
    ),
    Scenario(
        "a_shared_actor_goes_to_repair",
        shared=(("actor_a", "alpha actor", "character"), ("actor_z", "zeta actor", "character")),
        shared_alias="actor",
        changes=({"op": "place", "thing": sw("$friend.first's phone"), "to": sw("$player.first"), "by": "actor"},),
        refusals=[{"step": 7, "code": "name_not_available", "fields": ["changes.0.by"]}],
    ),
)


def check_scenario(scenario: Scenario):
    state = state_for()
    if scenario.opening_first:
        assert world_for(state.package, state.facts).place("friend_phone", "friend_drawer")
    if scenario.shared:
        _add_shared(state, scenario.shared, shared=scenario.shared_alias)
    before, result = _clarify_result(state, scenario.clarify, attempt=scenario.attempt, changes=scenario.changes)
    record = result.records[0]
    if scenario.published is not None:
        assert result.published == scenario.published
    elif scenario.refusals is not None:
        assert result.published == record.text
    if scenario.refusals is not None:
        assert [item.model_dump(mode="json") for item in record.refusals] == scenario.refusals
    if scenario.stop is not None:
        assert record.stop == scenario.stop
    if scenario.turn_unchanged:
        assert record.turn_after == record.turn_before
    if scenario.changes_empty:
        assert record.changes == []
    assert payload(state) == before


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[row.name for row in SCENARIOS])
def test_clarify_scenario(scenario):
    check_scenario(scenario)


def test_the_runner_fails_when_the_expected_published_text_is_wrong():
    with pytest.raises(AssertionError):
        check_scenario(replace(SCENARIOS[0], published="wrong"))


def test_the_runner_fails_when_the_expected_refusals_are_wrong():
    with pytest.raises(AssertionError):
        check_scenario(replace(SCENARIOS[2], refusals=[]))


def test_scenario_names_are_unique_and_match_the_old_test_names():
    names = [scenario.name for scenario in SCENARIOS]
    assert len(names) == len(set(names))
    assert set(names) == {
        "clarify_publishes_the_engine_question",
        "clarify_question_uses_engine_names_not_reply_strings",
        "clarify_with_an_unknown_name_goes_to_repair",
        "clarify_naming_one_thing_twice_goes_to_repair",
        "clarify_stops_before_the_rest_of_the_draft",
        "a_shared_thing_name_asks_which_one",
        "a_shared_thing_name_after_an_opening_discards_it",
        "things_with_the_same_shown_name_go_to_repair",
        "a_shared_destination_asks_when_the_attempt_is_about_it",
        "a_shared_destination_asks_when_the_attempt_relocates_it",
        "a_shared_destination_the_attempt_does_not_name_goes_to_repair",
        "a_shared_actor_goes_to_repair",
    }
