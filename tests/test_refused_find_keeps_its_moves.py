"""A find the judge refuses cannot move the things that find owns.\n\nRun 3, 2C com\
mand 3: the swap command. The reply claimed the swap find, the judge refused it,\
 and the reply's own\nplace changes still handed the real data case to $theorist\
.first. The next turn's authored delivery then contradicted where\nthe cases wer\
e.\n\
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
COMMAND = sw("Swap my data case with $theorist.first\u2019s decoy case.")
SWAP_FIND = "o:k_sl_2c_d_r5"
FACTS = ("theorist_identified", "executive_offer_heard", "case_options_seen_2c")
RUN_REPLY = {
    "prose": (
        sw(
            "$player.first quickly swaps the Steel data case with $theorist.first's empty twi"
            "n, trying not to draw attention to the "
            "exchange. $executive.first's eyes, still fixed on the data case, narrow slightly as she senses the swap."
        )
    ),
    "attempt": {
        "about": ["Steel data case", "empty twin", sw("$theorist.first"), sw("$executive.first")],
        "relocates": ["Steel data case", "empty twin"],
        "makes": [],
    },
    "clarify": [],
    "additions": [],
    "changes": [
        {"op": "place", "thing": "Steel data case", "to": sw("$theorist.first"), "by": sw("$player.first")},
        {"op": "place", "thing": "empty twin", "to": sw("$player.first"), "by": sw("$player.first")},
    ],
    "commitments": [],
    "discovery": SWAP_FIND,
}
REPAIRED = dict(
    RUN_REPLY,
    prose=(
        sw(
            "$player.first glances at $theorist.first's twin case, then back at $executive.fi"
            "rst, and keeps the real one tight against her ribs."
        )
    ),
    attempt={"about": ["Steel data case", "empty twin"], "relocates": [], "makes": []},
    changes=[],
    discovery=None,
)
REVIEW_NO = {"discovery_met": "no"}
REVIEW_YES = {"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []}


def _run(review: dict, *replies: dict, first: dict = RUN_REPLY):
    state, engine = scene_engine(PACKAGE, "2C", true_facts=FACTS, turn_index=2)
    engine._activate_pacing()
    calls = [{"kind": "draft", "piece": 1, "reply": first}, {"kind": "review", "piece": 1, "reply": review}]
    calls += [{"kind": "draft", "piece": 1, "reply": reply} for reply in replies]
    result = run_draft_line(state, COMMAND, FakeModel(calls), earlier=[], line_index=3)
    world = world_for(PACKAGE, state.facts)
    return result, world.parent("evidence_case"), world.parent("decoy_case")


def _codes(result) -> list[str]:
    return [getattr(item, "code", None) or item["code"] for item in result.records[0].refusals]


def test_a_refused_swap_find_does_not_hand_over_the_real_case() -> None:
    result, evidence_parent, decoy_parent = _run(REVIEW_NO, REPAIRED)
    assert evidence_parent == "player"
    assert decoy_parent == "theorist"
    assert "find_owns_move" in _codes(result)
    assert "keeps the real one" in result.published
    assert "swaps the Steel data case" not in result.published


def test_a_granted_swap_find_still_moves_both_cases() -> None:
    result, evidence_parent, decoy_parent = _run(REVIEW_YES)
    assert evidence_parent == "player"
    assert decoy_parent == "executive"
    assert "find_owns_move" not in _codes(result)


def test_a_refused_find_with_no_owned_moves_is_refused_as_before() -> None:
    quiet = dict(RUN_REPLY, changes=[], attempt=dict(RUN_REPLY["attempt"], relocates=[]))
    result, evidence_parent, decoy_parent = _run(REVIEW_NO, first=quiet)
    assert evidence_parent == "player"
    assert decoy_parent == "theorist"
    assert _codes(result) == ["discovery_denied"]
