from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import authored_handoff, scene_engine

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
SOURCE = STORY / "source"
PACKAGE = load_story_package(STORY)


def _beat(scene: dict, beat_id: str) -> dict:
    return next(beat for beat in scene["beats"] if beat["id"] == beat_id)


def test_the_binder_cart_can_be_moved_and_the_clerks_radio_is_a_thing() -> None:
    catalog = load_document(SOURCE / "catalog.yaml")["items"]
    assert not catalog["binder_cart"].get("fixed", False)
    assert {"radio", "her radio", "clerk's radio"} <= set(catalog["audit_radio"]["scoped_aliases"])
    scene = load_document(SOURCE / "scenes" / "2B.yaml")
    assert "audit_radio" in scene["items"]
    assert scene["placements"]["audit_radio"]["parent"] == "audit_desk"


def test_the_cart_is_described_as_something_one_shove_would_spill() -> None:
    scene = load_document(SOURCE / "scenes" / "2B.yaml")
    assert "crooked" not in scene["placements"]["binder_cart"]["text"]
    assert "one shove" in _beat(scene, "decision_case_2b")["say"][0]["text"]


def test_no_cart_wording_gives_the_narrator_a_reason_to_say_it_will_not_move() -> None:
    """Staging replays: the model kept answering a shove with 'it doesn't budge' because of the wheel."""
    scene = load_document(SOURCE / "scenes" / "2B.yaml")
    texts = [scene["placements"]["binder_cart"]["text"]]
    texts += [line["text"] for line in _beat(scene, "decision_case_2b")["say"]]
    for reveal in scene["reveals"]:
        for variant in reveal["variants"].values():
            texts.append(variant.get("text", ""))
            texts += [item["text"] for item in variant.get("text_when", [])]
    assert not [text for text in texts if "wheel" in text.casefold()]


def test_the_story_says_when_the_window_has_closed_and_the_recovery_hinges_on_a_failed_try() -> None:
    scene = load_document(SOURCE / "scenes" / "2B.yaml")
    assert "nobody is getting near the case while she stands there" in _beat(scene, "audit_window_2b")["say"][0]["text"]
    for line in _beat(scene, "audit_recovery_2b")["say"]:
        assert line["text"].startswith(
            "Before $player can make another move, the shift supervisor turns into their aisle"
        )


@pytest.mark.parametrize(
    ("command", "claim"),
    [
        ("Distract the clerk.", "k_sl_2b_a_r1"),
        ("Trigger the clerk's radio.", "k_sl_2b_a_r1"),
        ("Jostle the binder cart.", "k_sl_2b_a_r2"),
        ("Push the cart of binders into the aisle.", "k_sl_2b_a_r2"),
        ("Knock over the binder cart.", "k_sl_2b_a_r2"),
    ],
)
def test_the_tricks_the_scene_advertises_work_on_the_first_try(command: str, claim: str) -> None:
    state, engine = scene_engine(PACKAGE, "2B")
    handoff = authored_handoff(engine, state, command)
    assert handoff is not None, command
    assert handoff.candidate.id == claim, command
