"""1C: $theorist.first gives exactly three escalating hints about the hooded woman and never names the watch."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import ActionEvidenceCandidate, uniquely_matched_candidate
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.story_words import sw

STORY = Path("data/stories/continuity-initiative")
SCENE = load_document(STORY / "source/scenes/1C.yaml")
PACKAGE = load_story_package(STORY)
FORBIDDEN_IN_HINTS = ("watch", "hand", "pallet", "cross", "engraving", "put it in")


def _beat_text(beat_id: str) -> str:
    beat = next(item for item in SCENE["beats"] if item["id"] == beat_id)
    return " ".join(str(part.get("text", "")) for part in beat["say"])


def _speech(text: str) -> str:
    return " ".join(re.findall(r'"([^"]*)"', text))


def _hints() -> dict[str, str]:
    lines = SCENE["lines"]
    return {
        "first": _speech(lines["warning_1c"]),
        "second": _speech(lines["crossing_open_1c"]),
        "third": _speech(_beat_text("ramp_closing_1c")),
    }


def test_the_three_hints_come_in_order_on_three_turns() -> None:
    hints = _hints()

    assert "No faces. No names. No clipboard" in hints["first"]
    assert "Here's a long shot" in hints["second"]
    assert "give one of them something that names you" in hints["third"]
    turns = {beat["id"]: beat["at_turn"] for beat in SCENE["beats"]}
    assert turns["van_arrives_1c"] < turns["crossing_signal_1c"] < turns["ramp_closing_1c"]


@pytest.mark.parametrize("which", ["first", "second", "third"])
def test_no_hint_names_the_watch_the_hand_or_the_crossing(which: str) -> None:
    speech = _hints()[which].casefold()

    assert not [word for word in FORBIDDEN_IN_HINTS if word in speech]


def test_the_blanket_shows_only_the_last_two_digits_and_a_dash_group() -> None:
    text = (STORY / "source/scenes/1C.yaml").read_text()

    assert "C-118-06" not in text
    assert "$designation_group-06" not in text
    assert "118-06" in SCENE["lines"]["van_unload_1c"] or "$stumbler_number_legible" in SCENE["lines"]["van_unload_1c"]


def test_the_crossing_beat_never_reads_the_friends_number_aloud() -> None:
    beat = _beat_text("crossing_signal_1c")

    assert "$friend_designation" not in beat
    assert "C-118-07" not in beat
    assert "engraving" not in beat


def test_nothing_in_the_beat_text_before_the_last_hint_names_the_watch_plan() -> None:
    van = SCENE["lines"]["van_unload_1c"]

    assert "checks her watch" not in van
    assert not re.search(r"\bwatch\b", SCENE["lines"]["warning_1c"].casefold())


@pytest.mark.parametrize(
    "command",
    ["Pass my watch to the hooded woman.", "Show my watch to the hooded woman.", sw("Give my watch to $friend.first.")],
)
def test_a_player_who_works_it_out_can_still_act(command: str) -> None:
    item = PACKAGE.knowledge_indexes.by_id["k_sl_1c_c_reach_her"]
    candidate = ActionEvidenceCandidate(id=item.id, required_groups=item.action_evidence)

    assert uniquely_matched_candidate(command, (candidate,)) is candidate


def test_giving_the_watch_to_the_stumbling_captive_is_not_reaching_her() -> None:
    item = PACKAGE.knowledge_indexes.by_id["k_sl_1c_c_reach_her"]
    candidate = ActionEvidenceCandidate(id=item.id, required_groups=item.action_evidence)

    assert uniquely_matched_candidate("Give my watch to the stumbling captive.", (candidate,)) is None
