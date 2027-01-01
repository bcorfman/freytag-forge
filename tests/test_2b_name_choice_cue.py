"""In 2B the name choice is put to the player inside the heist, kept alive by the sweep, and still closed by it."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.fast_yaml import load as load_yaml
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

STORY = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(STORY)


def _source_scene(scene_id: str) -> dict:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _beat(scene: dict, beat_id: str) -> dict:
    return next(beat for beat in scene["beats"] if beat["id"] == beat_id)


CHOICE = "Leave my name, or let me scrape it off"


def _says(beat_id: str) -> list[dict]:
    return _beat(_source_scene("2B"), beat_id)["say"]


def _delivery(claim_id: str) -> str:
    return PACKAGE.knowledge_indexes.by_id[claim_id].delivery_text


@pytest.mark.parametrize("claim_id", ["k_sl_2b_a_r1", "k_sl_2b_a_r2", "k_sl_2b_a_r3"])
def test_every_heist_text_ends_on_the_plate_choice(claim_id: str) -> None:
    text = _delivery(claim_id)
    assert "brass plate" in text
    assert CHOICE in text


def test_the_cart_text_reads_right_whether_or_not_the_cart_already_fell() -> None:
    text = _delivery("k_sl_2b_a_r2")
    assert "nothing is left standing" in text
    assert "Rocking or upright" in text
    assert "nods" not in text


def test_the_cart_heist_delivers_the_choice_live() -> None:
    state, _engine = scene_engine(PACKAGE, "2B")
    model_reply = reply(sw("$player.first makes her move."), attempt={"about": [], "relocates": []})
    result = run_draft_line(
        state,
        "Shove the binder cart.",
        FakeModel([{"kind": "draft", "piece": 1, "reply": model_reply}] * 3),
        earlier=[],
        line_index=1,
    )
    assert CHOICE in result.published
    assert "That did not work" not in result.published


@pytest.mark.parametrize(
    "command, claim_id",
    [
        ("Leave his name.", "k_sl_2b_b_r4"),
        ("Leave your name on the plate.", "k_sl_2b_b_r4"),
        (sw("Tell $theorist.first to keep his name."), "k_sl_2b_b_r4"),
        ("Walk out with the case.", "k_sl_2b_b_r4"),
        ("Let him scrape it off.", "k_sl_2b_b_r5"),
        ("Scrape it off.", "k_sl_2b_b_r5"),
        (sw("Let $theorist.first scrape his name off the plate."), "k_sl_2b_b_r5"),
    ],
)
def test_the_choice_replies_route_to_the_right_outcome(command: str, claim_id: str) -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=3)
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None
    assert handoff.candidate.id == claim_id


def test_hiding_the_case_is_not_the_name_choice() -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=3)
    handoff = authored_handoff(engine, state, "Hide the case under the binders.")
    assert handoff is None or handoff.candidate.id not in {"k_sl_2b_b_r4", "k_sl_2b_b_r5"}


def _complication_at(turn: int, facts: tuple[str, ...]) -> str:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=facts, turn_index=turn - 1)
    engine._activate_pacing()
    engine.turn("Wait.")
    return state.last_turn_delivery.complication_text or ""


def test_turn_five_after_the_heist_asks_for_the_answer() -> None:
    text = _complication_at(5, ("case_taken",))
    assert "still waiting for her answer" in text
    assert "nobody is getting near the case" not in text


def test_turn_five_before_the_heist_still_guards_the_case() -> None:
    assert "nobody is getting near the case" in _complication_at(5, ())


def test_turn_five_after_the_choice_shows_the_empty_chain() -> None:
    text = _complication_at(5, ("case_taken", "theorist_name_kept"))
    assert "empty chain" in text
    assert "nobody is getting near the case" not in text


def test_turn_six_after_the_heist_keeps_the_question_alive() -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=4)
    engine.turn("Wait.")
    engine.turn("Wait.")
    assert "thumbnail has not left the edge of the plate" not in (state.last_turn_delivery.complication_text or "")
    assert "Every word has to stay a whisper" in (state.last_turn_delivery.complication_text or "")


def test_unanswered_choice_still_closes_at_turn_eight_with_the_name_kept() -> None:
    state, engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=6)
    for _ in range(3):
        engine.turn("Wait.")
    assert Fact(predicate="theorist_name_kept", subject="story", value="true") in state.facts.asserted
