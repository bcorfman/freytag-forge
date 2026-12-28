"""A reply that asks for no find cannot hand over a thing a listed find owns.\n\nRe\
check on staging: the model narrated the 2C case swap with no discovery, the swa\
p committed, and the later\nhandoff find moved the real case out of $theorist.fi\
rst's hands straight to $executive.first, so both cases ended up with her.\n\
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
COMMAND = sw("Swap my data case with $theorist.first's matching case.")
FIND = "o:k_sl_2c_d_r5"
PROSE = sw(
    "$player.first discreetly swaps the Steel data case she holds with the empty twin"
    " $theorist.first has, trying not to draw "
    "attention from the guards or the corridor camera."
)
ABOUT = ["Steel data case", "empty twin", sw("$theorist.first")]
SWAP = [
    {"op": "place", "thing": "Steel data case", "to": sw("$theorist.first"), "by": sw("$player.first")},
    {"op": "place", "thing": "empty twin", "to": sw("$player.first"), "by": sw("$player.first")},
]


def _reply(changes=(), discovery: str | None = None, prose: str = PROSE, about=ABOUT) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": list(about), "relocates": [], "makes": []},
        "clarify": [],
        "additions": [],
        "changes": list(changes),
        "commitments": [],
        "discovery": discovery,
    }


def _play(*calls: tuple[str, dict], command: str = COMMAND):
    state, engine = scene_engine(PACKAGE, "2C", true_facts=("theorist_identified",), turn_index=1)
    engine._activate_pacing()
    model = FakeModel([{"kind": kind, "piece": 1, "reply": reply} for kind, reply in calls])
    result = run_draft_line(state, command, model, earlier=[], line_index=2)
    return state, model, result


def _codes(result) -> list[str]:
    return [getattr(item, "code", None) for record in result.records for item in record.refusals]


def _parents(state) -> tuple[str, str]:
    world = world_for(PACKAGE, state.facts)
    return world.parent("evidence_case"), world.parent("decoy_case")


def test_unclaimed_find_refuses_custody_transfer() -> None:
    state, _, result = _play(
        ("draft", _reply(SWAP)),
        ("draft", _reply(SWAP, FIND)),
        ("review", REVIEW_YES),
    )
    assert "find_owns_custody" in _codes(result)
    assert sw("$theorist.first slides the empty twin from his strap") in result.published
    assert _parents(state) == ("player", "executive")


def test_custody_repair_names_the_handle() -> None:
    _, model, _ = _play(
        ("draft", _reply(SWAP)),
        ("draft", _reply(SWAP, FIND)),
        ("review", REVIEW_YES),
    )
    assert len(model.requests) > 1
    problems = model.requests[1].payload["repair"]["problems"]
    assert any("discovery field" in str(problem) for problem in problems)


def test_custody_repair_without_claim_keeps_the_world() -> None:
    repair = _reply(
        prose=sw("$player.first eyes the twin case on $theorist.first's strap and keeps the real one against her ribs.")
    )
    state, _, _ = _play(("draft", _reply(SWAP)), ("draft", repair))
    assert _parents(state) == ("player", "theorist")


def test_a_claimed_find_may_move_its_own_things() -> None:
    state, _, result = _play(
        ("draft", _reply([SWAP[1] | {"to": sw("$executive.first")}], FIND)),
        ("review", REVIEW_YES),
    )
    assert "find_owns_custody" not in _codes(result)
    assert _parents(state)[1] == "executive"


def test_setting_an_owned_thing_down_is_allowed() -> None:
    down = [{"op": "place", "thing": "Steel data case", "to": "command levels", "by": sw("$player.first")}]
    _, _, result = _play(
        ("draft", _reply(down, prose=sw("$player.first sets the data case down."), about=["Steel data case"]))
    )
    assert "find_owns_custody" not in _codes(result)
