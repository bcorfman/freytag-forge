"""Acceptance: the main thread does not repeat or undo what an optional storyline told."""

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path(__file__).resolve().parents[1] / "data" / "stories" / "continuity-initiative")
HANDED_OVER = ("key_evidence_recovered", "card_handed_over", "card_away", "patrol_departed")
BROTHER = "That's my brother"


def _published(state, command, discovery=None):
    def model(request):
        if request.kind == "review":
            return json.dumps(
                {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}
            )
        handle = next((h for h, claim in (request.handles or {}).items() if claim == discovery), None)
        return json.dumps(
            {
                "prose": sw("$player.first waits."),
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": handle,
            }
        )

    return run_draft_line(state, command, model).published


def _run(state, turns):
    texts = []
    for _ in range(turns):
        if state.story_complete:
            break
        texts.append(_published(state, "Wait."))
    return " ".join(texts)


@pytest.mark.parametrize("already_read", [(), ("card_read_1a", "friend_lead_actionable")])
def test_a_handed_over_card_comes_back_once_and_names_the_brother_once(already_read):
    state, _ = scene_engine(PACKAGE, "1A", true_facts=HANDED_OVER + already_read, turn_index=12)
    text = _run(state, 5)
    assert "turning back" not in text
    assert "holds out" in text
    assert text.count(BROTHER) == 1


def test_the_patrol_still_returns_when_the_card_was_not_handed_over():
    state, _ = scene_engine(PACKAGE, "1A", true_facts=("patrol_departed",), turn_index=12)
    assert "turning back" in _run(state, 5)


@pytest.mark.parametrize(
    ("facts", "described", "closing"),
    [
        (("player_marked_by_patrol", "theorist_identified"), 0, 0),
        (("player_marked_by_patrol",), 0, 1),
        (("theorist_identified",), 0, 0),
        ((), 0, 1),
    ],
)
def test_the_pursuit_is_announced_only_when_it_is_news(facts, described, closing):
    state, _ = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=3)
    state.fired_event_ids.update({"statement_at_park_1b", "statement_fades_1b"})
    text = _run(state, 3)
    assert text.count("already have a description") == described
    assert text.count("closing in through the park") == closing


@pytest.mark.parametrize(
    ("command", "claim"),
    [
        ("Power the pumps and hold the barrier.", "k_sl_3c_c_r1"),
        ("Seal off the lower levels.", "k_sl_3c_c_r2"),
    ],
)
def test_saving_everyone_on_the_last_turn_gets_no_surge(command, claim):
    state, _ = scene_engine(PACKAGE, "3C", true_facts=("broadcast_started",))
    _run(state, 5)
    assert "The surge is on them" not in _published(state, command, claim)


def test_an_idle_player_still_gets_the_surge_and_an_ending():
    state, _ = scene_engine(PACKAGE, "3C", true_facts=("broadcast_started",))
    assert "The surge is on them" in _run(state, 8)
    assert state.story_complete


def test_reading_the_files_after_the_card_comes_back_names_the_brother():
    state, _ = scene_engine(
        PACKAGE, "1A", true_facts=("key_evidence_recovered", "friend_warning_known", "card_returned_1a"), turn_index=13
    )
    world = world_for(state.package, state.facts)
    assert world.reveal("key_evidence").ok
    assert world.move("key_evidence", "player", by="player").ok
    assert world.move("player", "truck_driver_seat", by="player").ok
    assert world.move("player_laptop", "player", by="player").ok

    assert _published(state, "Read the rest of the files.", "k_sl_1a_d_r1").count(BROTHER) == 1
