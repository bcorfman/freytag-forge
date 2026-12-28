"""A granted find with authored text publishes that text, not the model's retelling of the same action.

Staging, run 3 and the targeted check: the model's prose was published first and contradicted the authored delivery
printed after it (an invented phone message ahead of the real one, the two cases swapped the wrong way, $friend.first
explaining the plan before the reunion the authored line plays).
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW_YES = {"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []}
REVIEW_NO = {"discovery_met": "no"}
FACTS_2C = ("theorist_identified", "executive_offer_heard", "case_options_seen_2c")
SWAP = sw("Swap my data case with $theorist.first's matching case.")
PHONE = sw("Read the unread messages on $friend.first's phone.")
PHONE_PROSE = sw(
    "$player.first unlocks $friend.first's phone with the passcode she's known for ye"
    "ars and begins to scroll through the unread "
    "messages. One message catches her eye, a single sentence from a number she doesn't recognize: "
    '"Meet me at the old warehouse at midnight. Come alone."'
)
SWAP_PROSE = sw(
    "$player.first discreetly swaps the Steel data case she holds with the empty twin"
    " $theorist.first has, trying not to draw "
    "attention from the guards. The swap is quick and silent, with $player.first now "
    "holding the empty twin and $theorist.first "
    "holding the Steel data case."
)
SWAP_CHANGES = [
    {"op": "place", "thing": "Steel data case", "to": sw("$theorist.first"), "by": sw("$player.first")},
    {"op": "place", "thing": "empty twin", "to": sw("$player.first"), "by": sw("$player.first")},
]


def _reply(prose: str, about: list[str], changes=(), discovery: str | None = None) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": about, "relocates": [], "makes": []},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def _run(state, command: str, *calls: dict, line_index: int = 1):
    model = FakeModel([{"kind": kind, "piece": 1, "reply": reply} for kind, reply in calls])
    return run_draft_line(state, command, model, earlier=[], line_index=line_index)


def _phone_state():
    state, engine = scene_engine(PACKAGE, "1A", turn_index=1)
    engine._activate_pacing()
    return state


def _swap_state():
    state, engine = scene_engine(PACKAGE, "2C", true_facts=FACTS_2C, turn_index=2)
    engine._activate_pacing()
    return state


def test_the_phone_find_replaces_an_invented_message() -> None:
    reply = _reply(PHONE_PROSE, [sw("$friend.first's phone")], discovery="o:k_sl_1a_j_r1")
    result = _run(_phone_state(), PHONE, ("draft", reply), ("review", REVIEW_YES), line_index=2)
    assert result.published.startswith(sw("$player.first enters $friend.first's passcode"))
    assert "old warehouse" not in result.published


def test_the_swap_find_replaces_a_retelling_that_hands_the_cases_the_wrong_way() -> None:
    state = _swap_state()
    reply = _reply(SWAP_PROSE, ["Steel data case", "empty twin", sw("$theorist.first")], SWAP_CHANGES, "o:k_sl_2c_d_r5")
    result = _run(state, SWAP, ("draft", reply), ("review", REVIEW_YES), line_index=3)
    world = world_for(PACKAGE, state.facts)
    assert result.published.startswith(sw("$player.first turns to $executive.first"))
    assert sw("$player.first now holding the empty twin") not in result.published
    assert world.parent("evidence_case") == "player"
    assert world.parent("decoy_case") == "executive"


def test_the_reunion_find_replaces_friend_explaining_the_plan_first() -> None:
    state, engine = scene_engine(PACKAGE, "3A", turn_index=0)
    engine._activate_pacing()
    prose = sw(
        "$player.first walks over to $friend.first and says, \"$friend.nickname, what's th"
        'e situation here?" $friend.first looks at her with a '
        "determined expression and begins to explain the organization of the captives and the plan to support the "
        "uprising."
    )
    reply = _reply(prose, [sw("$friend.first")], discovery="o:k_sl_3a_a_r1")
    result = _run(state, sw("Talk to $friend.first."), ("draft", reply), ("review", REVIEW_YES))
    assert result.published.startswith(sw("$player.first joins $friend.first beside the captives"))
    assert "begins to explain" not in result.published


def test_a_refused_swap_find_still_publishes_the_repair_prose() -> None:
    state = _swap_state()
    first = _reply(SWAP_PROSE, ["Steel data case", "empty twin", sw("$theorist.first")], SWAP_CHANGES, "o:k_sl_2c_d_r5")
    repair = _reply(
        sw("$player.first weighs the twin case on $theorist.first's strap and keeps the real one against her ribs."),
        ["Steel data case"],
    )
    result = _run(state, SWAP, ("draft", first), ("review", REVIEW_NO), ("draft", repair), line_index=3)
    assert "keeps the real one against her ribs" in result.published


def test_a_change_the_find_does_not_own_keeps_the_models_own_narration() -> None:
    watch = {"op": "place", "thing": sw("$player.first's watch"), "to": sw("$player.first"), "by": sw("$player.first")}
    reply = _reply(
        sw("$player.first pockets her watch and reads the phone."),
        [sw("$friend.first's phone")],
        [watch],
        "o:k_sl_1a_j_r1",
    )
    result = _run(_phone_state(), PHONE, ("draft", reply), ("review", REVIEW_YES), line_index=2)
    assert result.published.startswith(sw("$player.first pockets her watch"))
    assert "4:07am" in result.published
