"""Fixes found by the 2C probe: the case-route echo, prompt size and declared guards."""

from __future__ import annotations

import re
from pathlib import Path

from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import unconveyed_terms
from storygame.runtime.world_model import apply_scene_placements
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_frozen_data

LIVE_PACKAGE = Path("data/stories/continuity-initiative")
FROZEN_PACKAGE = Path("bench/frozen/continuity-pre-richer-2c")
PACKAGE = load_story_package(LIVE_PACKAGE)
FROZEN = load_story_package(FROZEN_PACKAGE)


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _entries() -> dict:
    return {entry.id: entry for entry in PACKAGE.knowledge.knowledge}


def _scene(package, scene_id: str = "2C"):
    return next(scene for scene in package.scenes if scene.metadata.scene_id == scene_id)


def test_the_cart_captives_delivery_says_only_what_is_new() -> None:
    entry = _entries()["k_sl_2c_g_r1"]
    assert _collapse(entry.delivery_text) == (
        "A woman in the nearest cart whispers through the strap: they were held below for a week and told "
        "tonight's transfer is a release. Nobody believes it. The tag on the rail carries a date that has "
        "already passed."
    )
    assert [list(group) for group in entry.must_convey] == [["held"], ["release", "transfer"]]
    assert unconveyed_terms(entry.must_convey, entry.delivery_text) == ()


def test_what_the_case_and_cart_things_show_lives_in_their_placement_text() -> None:
    placements = _scene(PACKAGE).metadata.item_placements
    assert sw("$theorist.first").casefold() in placements["corridor_camera"].text.casefold()
    assert placements["cart_tags"].text == "on the rails of the transfer carts"
    assert placements["decoy_case"].text == "on his shoulder strap, empty"
    assert placements["evidence_case"].text is None


def test_the_case_change_is_reflected_in_the_scene_details() -> None:
    live = sw_frozen_data([list(beat.details) for beat in _scene(PACKAGE).beats.values()])
    assert live == [
        ["command corridor", "Rebecca in person", "guards at both ends", "offer to Brandon", "Michelle's release"],
        [
            "Rebecca's tablet",
            "purge order",
            "corrupted JANUS records",
            "her own people",
            "Charles's broadcast",
            "Brandon's yes",
        ],
        ["the carts", "cart latches", "data case", "the empty twin", "Rebecca's price"],
        ["sealed detention sectors", "freed captives", "Brandon's guilt", "Rebecca's offer", "distrust"],
        [
            "coded message",
            "maintenance network",
            "holding block route",
            "emergency broadcast system",
            "Rebecca’s secured office",
            "combined mission",
        ],
    ]
    assert live != sw_frozen_data([list(beat.details) for beat in _scene(FROZEN).beats.values()])


def test_the_case_route_sentence_is_short_and_complete() -> None:
    entries = _entries()
    for entry_id in ("k_sl_2c_d_r3", "k_sl_2c_d_r4", "k_sl_2c_d_r5"):
        entry = entries[entry_id]
        text = _collapse(entry.delivery_text).casefold()
        assert (
            len(_collapse(entry.delivery_text))
            == {
                "k_sl_2c_d_r3": 712,
                "k_sl_2c_d_r4": 601,
                "k_sl_2c_d_r5": 686,
            }[entry_id]
        )
        assert "folded ticket" in text and "holding block" in text and "secured office" in text, entry_id
        assert "maintenance ticket" not in text and "ticket header" not in text, entry_id


def test_the_corridor_guards_are_a_declared_group_in_2c() -> None:
    groups = {group.id: group for group in PACKAGE.world.groups}
    assert "corridor_guards" in groups
    assert groups["corridor_guards"].name == "corridor guards"
    assert groups["corridor_guards"].scoped_aliases == ("guards", "guard")
    placement = _scene(PACKAGE).metadata.character_placements["corridor_guards"]
    assert placement.parent == "purge_chamber" and placement.text
    assert "corridor_guards" not in {item.id for item in FROZEN.world.items}


def test_the_matching_prompt_lists_the_corridor_guards() -> None:
    scene = _scene(PACKAGE)
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2C"
    state.phase = scene.metadata.freytag_phase
    state._assert_scene_entry_fact("2C")
    apply_scene_placements(PACKAGE, state.facts, "2C")
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts={},
        mode="single_call",
        seed_from_package=True,
        held_by=True,
    )
    provider.prepare_turn(sw("Tell $executive.first nothing."))
    provider.assemble_turn_prompt(sw("Tell $executive.first nothing."))
    things = provider.last_prompt["user"].split("THINGS:")[1].split("NEW NAMES:")[0]
    assert "corridor guards" in things
