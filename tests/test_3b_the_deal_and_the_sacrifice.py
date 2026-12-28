"""3B "Somewhere Else to Wait": two clear options, $executive.first\'s deal, and $t\
heorist.first\'s send-off in four turns.\
"""

from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.story_words import sw

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)
IDLE = json.dumps(
    {
        "prose": sw("$player.first waits and listens."),
        "attempt": {"about": [], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
)


def _model(_request: object) -> str:
    return IDLE


def _start(*facts: str):
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3B"), STORY)
    if "executive_expects_decoy" not in facts:
        state.facts.assert_fact(Fact(predicate="executive_expects_decoy", subject="story", value="false"))
    if "theorist_name_kept" in facts:
        state.facts.assert_fact(Fact(predicate="theorist_name_erased", subject="story", value="false"))
    for predicate in facts:
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    return state


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _say(state, command: str) -> str:
    return run_draft_line(state, command, _model).published or ""


SCENE = load_document(STORY / "source" / "scenes" / "3B.yaml")


def test_the_scene_is_short_and_leaves_as_soon_as_it_is_ready() -> None:
    window = next(item for item in PACKAGE.pacing.scenes if item.scene_id == "3B")
    assert (window.min_turns, window.nudge_after_turns, window.handoff_after_turns) == (5, 6, 8)
    assert SCENE["exit"]["leaves_when_ready"] is True


def test_the_entry_offers_two_ways_to_give_the_system_something_else_to_chase() -> None:
    entry = str(SCENE["entry"])
    assert "login it trusts" in entry
    assert "noise in the wrong wing" in entry
    assert "diagnostics" not in entry
    assert "valve wheels" not in entry


def test_the_diagnostics_box_is_gone_from_the_scene() -> None:
    assert "corridor_diagnostics_box" not in SCENE["items"]
    assert "corridor_diagnostics_box" not in SCENE["placements"]


def test_the_best_path_is_four_turns_and_theorist_goes_when_told() -> None:
    state = _start("case_handed_over", "theorist_name_kept")
    text = [
        _say(state, sw("Ask $theorist.first to use his old login.")),
        _say(state, "Go into the office."),
        _say(state, "Accept her terms."),
        _say(state, sw("Tell $theorist.first to go.")),
    ]
    assert "Leave my name out of your broadcast" in text[1]
    assert _has(state, "executive_name_withheld_3b") and _has(state, "detention_locations_secured")
    assert "Tell me to go." in text[2]
    assert "Thank you for not arguing" in text[3]
    assert "She was right not to let me hide" in text[3]
    assert _has(state, "relay_open") and _has(state, "theorist_confession_available")
    assert state.current_scene_id == "3C"


def test_trying_to_stop_him_still_sends_him_with_his_own_words() -> None:
    state = _start("case_handed_over", "theorist_name_erased")
    for command in ("Use the radio to send her people to the wrong wing.", "Go into the office.", "Accept her terms."):
        _say(state, command)
    text = _say(state, sw("Stop $theorist.first."))
    assert "Somebody ought to have to stand in it" in text
    assert "I'm putting it back" in text
    assert _has(state, "relay_open") and state.current_scene_id == "3C"


def test_the_feint_shows_friends_people_drawing_fire_for_the_door() -> None:
    state = _start()
    text = _say(state, "Use the radio to send her people to the wrong wing.")
    assert "Make it count." in text
    assert _has(state, "radio_feint_used")


def test_refusing_executives_terms_shreds_her_list_and_costs_the_fast_way() -> None:
    state = _start("case_kept")
    _say(state, sw("Ask $theorist.first to use his old login."))
    office = _say(state, "Go into the office.")
    assert "You let thirty people roll out those doors" in office
    _say(state, "Refuse her terms.")
    assert _has(state, "executive_list_shredded_3b") and _has(state, "evidence_gap_marked_site_list")
    assert _has(state, "detention_locations_secured") and not _has(state, "executive_name_withheld_3b")


def test_a_swapped_case_gets_no_deal_and_loses_the_site_list() -> None:
    state = _start("executive_expects_decoy")
    _say(state, sw("Ask $theorist.first to use his old login."))
    office = _say(state, "Go into the office.")
    assert "You gave me an empty box" in office
    assert "Leave my name out" not in office
    _say(state, "Wait.")
    assert _has(state, "evidence_gap_marked_site_list") and _has(state, "detention_locations_secured")


def test_an_idle_player_leaves_after_five_turns_and_theorist_does_not_wait_for_an_answer() -> None:
    state = _start("case_handed_over")
    texts = [_say(state, "Wait.") for _ in range(5)]
    assert state.current_scene_id == "3C"
    assert "Don't argue. I'm already gone." in texts[-1]
    assert "Tell me to go." in " ".join(texts)
    assert "Somebody ought to have to stand in it" not in " ".join(texts)


def test_idle_antagonist_beat_has_executive_hand_over_her_list_so_the_scene_never_dead_ends() -> None:
    state = _start("case_kept")
    for _ in range(4):
        _say(state, "Wait.")
    assert _has(state, "detention_locations_secured")
    assert _has(state, "relay_call_given_3b")


def test_the_ending_credits_the_deal_and_the_shredder() -> None:
    ending = load_document(STORY / "source" / "scenes" / "3C.yaml")["ending"]["additions"]
    by_fact = {tuple(item["when"]): str(item["text"]) for item in ending}
    assert "Her name was never in the broadcast" in by_fact[("executive_name_withheld_3b",)]
    assert "shredder" in by_fact[("executive_list_shredded_3b",)]
