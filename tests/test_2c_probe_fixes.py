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
        [
            "command corridor",
            sw("$executive.first in person"),
            "guards at both ends",
            sw("offer to $theorist.first"),
            sw("$friend.first's release"),
        ],
        [
            sw("$executive.first's tablet"),
            "purge order",
            "corrupted JANUS records",
            "her own people",
            sw("$antagonist.first's broadcast"),
            sw("$theorist.first's yes"),
        ],
        ["the carts", "cart latches", "data case", "the empty twin", sw("$executive.first's price")],
        [
            "sealed detention sectors",
            "freed captives",
            sw("$theorist.first's guilt"),
            sw("$executive.first's offer"),
            "distrust",
        ],
        [
            "coded message",
            "maintenance network",
            "holding block route",
            "emergency broadcast system",
            sw("$executive.first’s secured office"),
            "combined mission",
        ],
    ]
    assert live != sw_frozen_data([list(beat.details) for beat in _scene(FROZEN).beats.values()])


def test_the_case_route_sentence_is_short_and_complete() -> None:
    entries = _entries()
    expected_lengths = {
        "k_sl_2c_d_r3": len(
            sw(
                '$player.first tightens her arms around the data case. "No." $executive.first\'s mouth thins. '
                "She lifts two fingers, and the guard at the first cart hauls the latch back. The carts roll through "
                "the far doors in a line, loaded and strapped, and somewhere below them the detention sectors seal "
                "with a thud felt through the floor. $executive.first does not watch them go. She watches "
                '$player.first. "Then we are not partners," she says. "Go find $friend.first. I will find you." '
                "A maintenance worker wheeling a mop bucket presses a folded ticket into $player.first's palm and "
                "does not look up. It is in $friend.first's hand: a route into her holding block, down the stairs "
                "behind the notched door at the far end of the corridor. The route leads on to $executive.first's "
                "secured office, where the broadcast can be started by hand and the detention cells opened."
            )
        ),
        "k_sl_2c_d_r4": len(
            sw(
                "$player.first puts the data case into $executive.first's hands. She weighs it, tips her head at "
                'the guard at the first cart, and the guard takes his hand off the latch. "They stay where they are," '
                'she says. "I do not waste what I hold." $theorist.first does not look at $player.first. The guard '
                "cuts the straps. The people strapped into the carts climb down and are walked back toward the lower "
                'blocks. "My office, when you have her," $executive.first says. "$antagonist.first goes on the air '
                'at dawn. So do we." A maintenance worker wheeling a mop bucket presses a folded ticket into '
                "$player.first's palm and does not look up. It is in $friend.first's hand: a route into her holding "
                "block, down the stairs behind the notched door at the far end of the corridor. The route leads on "
                "to $executive.first's secured office, where the broadcast can be started by hand and the detention "
                "cells opened."
            )
        ),
        "k_sl_2c_d_r5": len(
            sw(
                "$player.first turns to $executive.first as if to hand the data case across, and "
                "$theorist.first slides "
                "the empty twin from his strap into $executive.first's hands instead. She takes it without opening it, "
                'tips her head at the guard, and the guard takes his hand off the latch. "I will see it opened in my '
                "office,\" she says. The real data case stays against $player.first's ribs. The guard cuts the straps, "
                "and the people strapped into the carts climb down and are walked back toward the lower blocks. A "
                "maintenance worker wheeling a mop bucket presses a folded ticket into $player.first's palm and does "
                "not look up. It is in $friend.first's hand: a route into her holding block, down the stairs behind "
                "the notched door at the far end of the corridor. The route leads on to $executive.first's secured "
                "office, where the broadcast can be started by hand and the detention cells opened."
            )
        ),
    }
    for entry_id in ("k_sl_2c_d_r3", "k_sl_2c_d_r4", "k_sl_2c_d_r5"):
        entry = entries[entry_id]
        text = _collapse(entry.delivery_text).casefold()
        assert len(_collapse(entry.delivery_text)) == expected_lengths[entry_id]
        assert "folded ticket" in text and "holding block" in text and "secured office" in text, entry_id
        assert "maintenance ticket" not in text and "ticket header" not in text, entry_id


def test_the_corridor_guards_are_a_declared_group_in_2c() -> None:
    groups = {group.id: group for group in PACKAGE.world.groups}
    assert "corridor_guards" in groups
    assert groups["corridor_guards"].name == "guards"
    assert groups["corridor_guards"].scoped_aliases[:1] == ("guard",)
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
    assert "guards" in things
