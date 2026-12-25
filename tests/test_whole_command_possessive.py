"""A player's own possessive ("my data case") does not stop an exact whole-command match."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff

KEEP = SimpleNamespace(
    id="keep_it",
    action_evidence=(("keep", "hold on to"), ("case", "data case")),
    delivery_text="She holds on.",
    repeatable=False,
)


def _forced(command: str) -> bool:
    handoff = uniquely_matched_authored_handoff(command, (KEEP,), whole_command_ids=frozenset({"keep_it"}))
    return handoff is not None


@pytest.mark.parametrize(
    "command", ["Keep the case.", "Keep my case.", "Keep my data case.", "Hold on to my data case."]
)
def test_the_players_own_things_still_match_the_whole_command(command: str) -> None:
    assert _forced(command)


@pytest.mark.parametrize("command", ["Keep his case.", "Keep her data case.", "Keep my case safe."])
def test_other_possessives_and_extra_words_still_do_not_match(command: str) -> None:
    assert not _forced(command)


def test_an_authored_phrase_with_my_still_matches_the_same_command() -> None:
    reach = SimpleNamespace(
        id="reach",
        action_evidence=(("reach my hand",), ("under bench",)),
        delivery_text="Her fingers close on paper.",
        repeatable=False,
    )

    handoff = uniquely_matched_authored_handoff(
        "Reach my hand under the bench.", (reach,), whole_command_ids=frozenset({"reach"})
    )

    assert handoff is not None
