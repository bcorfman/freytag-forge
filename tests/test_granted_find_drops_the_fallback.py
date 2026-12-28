"""A granted find with authored text publishes that text alone, not a "comes up emp\
ty" line in front of it.\n\nRun 3, 1A command 3: "Read the unread messages on $f\
riend.first\'s phone." The model invented "$neighbor.first\'s message" (refused)\
 and\nasked for the phone find. The find was granted, but the player read "$play\
er.first looks for the message and comes up empty.\n$player.first can see the dr\
awer." and then the authored text opening the phone.\n\
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
INVENTED = [
    {
        "ref": "new1",
        "name": sw("$neighbor.first's message"),
        "kind": "thing",
        "parent": sw("$friend.first's phone"),
        "description": sw("a text from $neighbor.first"),
    }
]
PROSE = sw("$player.first unlocks the phone and finds one unread message from $neighbor.first.")
REVIEW_NO = {"answers_command": "yes", "changes_match": "yes", "discovery_met": "no", "conflicts": []}
REVIEW_OK = {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []}


def _run(command: str, review: dict):
    state, _engine = scene_engine(PACKAGE, "1A", turn_index=2)
    draft = reply(
        PROSE, attempt={"about": [sw("$friend.first's phone")], "relocates": []}, additions=INVENTED, discovery="o7"
    )
    pair = [{"kind": "draft", "piece": 1, "reply": draft}, {"kind": "review", "piece": 1, "reply": review}]
    model = FakeModel(pair * 3)
    return run_draft_line(state, command, model, earlier=[], line_index=1)


def test_a_granted_phone_find_publishes_its_authored_text_alone() -> None:
    result = _run(sw("Read the unread messages on $friend.first's phone."), REVIEW_OK)
    assert "4:07am" in result.published
    assert "comes up empty" not in result.published
    assert sw("$neighbor.first") not in result.published


def test_a_refused_find_keeps_the_failed_search_line() -> None:
    result = _run(sw("Find the unread message on $friend.first's phone."), REVIEW_NO)
    assert "4:07am" not in result.published
    assert sw("$neighbor.first") not in result.published
    assert result.published.startswith(sw("$player.first looks for the message and comes up empty."))
