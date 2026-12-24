"""A granted find with authored text publishes that text, not the model's retelling of the same action.

Staging, run 3 and the targeted check: the model's prose was published first and contradicted the authored delivery
printed after it (an invented phone message ahead of the real one, the two cases swapped the wrong way, Josephine
explaining the plan before the reunion the authored line plays).
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
REVIEW_YES = {"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []}
REVIEW_NO = {"discovery_met": "no"}
FACTS_2C = ("theorist_identified", "executive_offer_heard", "case_options_seen_2c")
SWAP = "Swap my data case with Daniel's matching case."
PHONE = "Read the unread messages on Josephine's phone."
PHONE_PROSE = (
    "Claire unlocks Josephine's phone with the passcode she's known for years and begins to scroll through the unread "
    "messages. One message catches her eye, a single sentence from a number she doesn't recognize: "
    '"Meet me at the old warehouse at midnight. Come alone."'
)
SWAP_PROSE = (
    "Claire discreetly swaps the Steel data case she holds with the empty twin Daniel has, trying not to draw "
    "attention from the guards. The swap is quick and silent, with Claire now holding the empty twin and Daniel "
    "holding the Steel data case."
)
SWAP_CHANGES = [
    {"op": "place", "thing": "Steel data case", "to": "Daniel", "by": "Claire"},
    {"op": "place", "thing": "empty twin", "to": "Claire", "by": "Claire"},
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
    reply = _reply(PHONE_PROSE, ["Josephine's phone"], discovery="o:k_sl_1a_j_r1")
    result = _run(_phone_state(), PHONE, ("draft", reply), ("review", REVIEW_YES), line_index=2)
    assert result.published.startswith("Claire enters Josephine's passcode")
    assert "old warehouse" not in result.published


def test_the_swap_find_replaces_a_retelling_that_hands_the_cases_the_wrong_way() -> None:
    state = _swap_state()
    reply = _reply(SWAP_PROSE, ["Steel data case", "empty twin", "Daniel"], SWAP_CHANGES, "o:k_sl_2c_d_r5")
    result = _run(state, SWAP, ("draft", reply), ("review", REVIEW_YES), line_index=3)
    world = world_for(PACKAGE, state.facts)
    assert result.published.startswith("Claire turns to Diana")
    assert "Claire now holding the empty twin" not in result.published
    assert world.parent("evidence_case") == "player"
    assert world.parent("decoy_case") == "executive"


def test_the_reunion_find_replaces_josephine_explaining_the_plan_first() -> None:
    state, engine = scene_engine(PACKAGE, "3A", turn_index=0)
    engine._activate_pacing()
    prose = (
        'Claire walks over to Josephine and says, "Josie, what\'s the situation here?" Josephine looks at her with a '
        "determined expression and begins to explain the organization of the captives and the plan to support the "
        "uprising."
    )
    reply = _reply(prose, ["Josephine"], discovery="o:k_sl_3a_a_r1")
    result = _run(state, "Talk to Josephine.", ("draft", reply), ("review", REVIEW_YES))
    assert result.published.startswith("Claire joins Josephine beside the captives")
    assert "begins to explain" not in result.published


def test_a_refused_swap_find_still_publishes_the_repair_prose() -> None:
    state = _swap_state()
    first = _reply(SWAP_PROSE, ["Steel data case", "empty twin", "Daniel"], SWAP_CHANGES, "o:k_sl_2c_d_r5")
    repair = _reply(
        "Claire weighs the twin case on Daniel's strap and keeps the real one against her ribs.", ["Steel data case"]
    )
    result = _run(state, SWAP, ("draft", first), ("review", REVIEW_NO), ("draft", repair), line_index=3)
    assert "keeps the real one against her ribs" in result.published


def test_a_change_the_find_does_not_own_keeps_the_models_own_narration() -> None:
    watch = {"op": "place", "thing": "Claire's watch", "to": "Claire", "by": "Claire"}
    reply = _reply("Claire pockets her watch and reads the phone.", ["Josephine's phone"], [watch], "o:k_sl_1a_j_r1")
    result = _run(_phone_state(), PHONE, ("draft", reply), ("review", REVIEW_YES), line_index=2)
    assert result.published.startswith("Claire pockets her watch")
    assert "4:07am" in result.published
