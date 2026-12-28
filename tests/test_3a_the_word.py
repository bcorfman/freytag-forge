"""3A "The Word": reunion, the gate paper, an optional free-him trade, and $friend.first's word, with a six-turn clock."""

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
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3A"), STORY)
    for predicate in facts:
        state.facts.assert_fact(Fact(predicate=predicate, subject="story", value="true"))
    return state


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _say(state, command: str) -> str:
    return run_draft_line(state, command, _model).published or ""


SCENE = load_document(STORY / "source" / "scenes" / "3A.yaml")
SCENE_3B = load_document(STORY / "source" / "scenes" / "3B.yaml")
SCENE_3C = load_document(STORY / "source" / "scenes" / "3C.yaml")

GONE_FACTS = (
    "theorist_eyes_reader",
    "runner_report_shown",
    "trust_or_door_shown",
    "radio_offer_shown",
    "signal_window_missed",
    "signal_last_call_given",
    "reunion_deferred",
    "wrist_tags_read",
    "radio_loop_known",
    "checkpoint_opened",
    "conditioned_release_plan_known",
)
GONE_BEATS = (
    "runner_report_3a",
    "trust_or_door_3a",
    "theorist_eyes_reader_3a",
    "radio_offer_3a",
    "signal_window_3a",
    "signal_nudge_3a",
    "reunion_under_fire_3a",
    "uprising_moves_3a",
    "cameras_dark_3a",
    "official_window_3a",
    "lockdown_called_3a",
)


def test_the_scene_is_short_and_leaves_as_soon_as_it_is_ready() -> None:
    window = next(item for item in PACKAGE.pacing.scenes if item.scene_id == "3A")
    assert (window.min_turns, window.nudge_after_turns, window.handoff_after_turns) == (6, 7, 8)
    assert SCENE["exit"]["leaves_when_ready"] is True


def test_the_entry_puts_friend_the_radio_and_the_count_on_screen() -> None:
    entry = str(SCENE["entry"])
    assert "$friend" in entry and "radio" in entry
    assert "Lockdown of the lower blocks begins at the next count." in entry
    assert "Roll call" in entry
    assert "$secret_channel.plural" not in entry


def test_cart_captives_show_downstairs_when_the_case_changed_hands() -> None:
    by_fact = {tuple(item["when"]): str(item["text"]) for item in SCENE["entry_additions"]}
    for fact in ("case_handed_over", "case_swapped"):
        assert "captives from the corridor carts" in by_fact[(fact,)]


def test_the_cut_beats_facts_items_and_storylets_are_gone() -> None:
    beat_ids = {beat["id"] for beat in SCENE["beats"]}
    assert not beat_ids & set(GONE_BEATS)
    assert not set(GONE_FACTS) & set(SCENE["facts"])
    for item in ("records_transfer_slip", "checkpoint_reader"):
        assert item not in SCENE["items"] and item not in SCENE["placements"]
    assert "messenger_3a" not in SCENE["placements"]
    storylets = {reveal["storylet_id"] for reveal in SCENE["reveals"]}
    assert not storylets & {"SL-3A-B", "SL-3A-F", "SL-3A-G", "SL-3A-I", "SL-3A-K", "SL-3A-L"}


def test_the_best_path_is_reunion_then_the_paper_then_the_word() -> None:
    state = _start()
    reunion = _say(state, sw("Go to $friend.first."))
    assert "Six weeks I've had them ready, and six weeks of nowhere to go." in reunion
    assert "Get us that paper, and I'll get them moving." in reunion
    assert _has(state, "friend_reached")
    paper = _say(state, "Ask the official for the gate authorization.")
    assert "folded paper" in paper
    assert "Six weeks I couldn't get that paper out of him. You did it in a minute." in paper
    assert _has(state, "military_override_codes_available") and _has(state, "official_believes")
    word = _say(state, "Give the signal.")
    assert "Still three" in word
    assert "So I can find you" in word
    assert "Behind the wired window the official lifts one hand." in word
    assert _has(state, "detention_uprising_started") and _has(state, "official_left_behind")
    assert not _has(state, "blocks_sealed_late")
    assert state.current_scene_id == "3B"


def test_freeing_the_official_costs_daniels_login_and_not_a_single_block() -> None:
    state = _start()
    _say(state, sw("Go to $friend.first."))
    paper = _say(state, "Ask the official for the gate authorization.")
    assert "I built the system that's holding him." in paper
    assert "I only get to use that once." in paper
    freed = _say(state, sw("Tell $theorist.first to open the treatment-wing door."))
    assert "Easy is how they find you." in freed
    assert "learned my name" in freed
    assert _has(state, "official_freed_3a") and _has(state, "antagonist_framed_officials_known")
    assert _has(state, "theorist_flagged_3a")
    assert not _has(state, "blocks_sealed_late")
    word = _say(state, sw("Tell $friend.first to give the word."))
    assert sw("The official falls in beside $friend.first.") in word
    assert state.current_scene_id == "3B"


def test_the_word_waits_for_the_paper_and_before_the_reunion_points_back_to_friend() -> None:
    state = _start()
    before = _say(state, "Give the signal.")
    assert "Here first" in before
    assert not _has(state, "detention_uprising_started")
    _say(state, sw("Go to $friend.first."))
    unpaid = _say(state, "Give the signal.")
    assert "Not into a sealed building" in unpaid
    assert "Get me his paper" in unpaid
    assert not _has(state, "detention_uprising_started")


def test_the_gate_paper_cannot_be_spent_on_a_door() -> None:
    state = _start("friend_reached", "military_override_codes_available", "official_believes")
    text = _say(state, "Use the authorization on the treatment-wing reader.")
    assert "Last one out, remember. The word first." in text
    assert not _has(state, "detention_uprising_started")


def test_an_idle_player_gets_one_line_a_turn_and_friend_gives_the_word_herself_on_turn_six() -> None:
    state = _start()
    texts = [_say(state, "Wait.") for _ in range(6)]
    assert "staring" in texts[0]
    assert "Six weeks I've had them ready" in texts[1]
    assert "somewhere to go" in texts[2]
    assert "Do not start being late now." in texts[3]
    assert "boom shut" in texts[4] and "Now. Before they take another." in texts[4]
    assert _has(state, "military_override_codes_available") and _has(state, "official_left_behind")
    assert sw("$friend.first does not look at $player.first") not in texts[4]
    assert "keys the radio herself" in texts[5]
    assert "So I can find you" in texts[5]
    assert _has(state, "blocks_sealed_late") and _has(state, "detention_uprising_started")
    assert state.current_scene_id == "3B"


def test_the_word_still_works_after_the_count_and_keeps_the_two_block_cost() -> None:
    state = _start()
    for _ in range(5):
        _say(state, "Wait.")
    assert _has(state, "blocks_sealed_late") and not _has(state, "detention_uprising_started")
    word = _say(state, "Give the signal.")
    assert "blocks stay shut" in word
    assert _has(state, "detention_uprising_started")
    assert state.current_scene_id == "3B"


def test_daniels_flagged_login_leaves_only_josephines_runners_in_3b_and_3c_counts_them() -> None:
    additions = {tuple(item["when"]): str(item["text"]) for item in SCENE_3B["entry_additions"]}
    assert "I spent it on his door" in additions[("theorist_flagged_3a",)]
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(STORY, "3B"), STORY)
    beat = next(item for item in SCENE_3B["beats"] if item["id"] == "login_spent_3b_known")
    assert beat["at_turn"] == 0 and dict(beat["when"]) == {"theorist_flagged_3a": True}
    state.facts.assert_fact(Fact(predicate="login_spent_3b", subject="story", value="true"))
    text = _say(state, sw("Ask $theorist.first to use his old login."))
    assert "It already knows my name" in text
    assert not _has(state, "human_security_control")
    runners = {tuple(item["when"]): str(item["text"]) for item in SCENE_3C["entry_additions"]}
    assert "Two are missing." in runners[("radio_feint_used",)]
