from __future__ import annotations

import re
from pathlib import Path

from storygame.runtime.validation import unconveyed_terms
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw, sw_frozen_data

LIVE_PACKAGE = Path("data/stories/continuity-initiative")
FROZEN_PACKAGE = Path("bench/frozen/continuity-pre-richer-2b")


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _entries(package_path: Path) -> dict[str, object]:
    package = load_story_package(package_path)
    return {entry.id: entry for entry in package.knowledge.knowledge}


def _rename_legacy_ids(value):
    if isinstance(value, str):
        # These are the names as stored in the frozen data, so they are plain literals.
        for old, new in (
            ("claire", "player"),
            ("josephine", "friend"),
            ("daniel", "theorist"),
            ("preston", "antagonist"),
            ("diana", "executive"),
            ("patrol_officer", "officer"),
            ("neighbor_neighbor_last", "neighbor"),
        ):
            if value == old or value.startswith(old + "_"):
                return new + value[len(old) :]
        return value
    if isinstance(value, list):
        return [_rename_legacy_ids(item) for item in value]
    if isinstance(value, dict):
        return {_rename_legacy_ids(key): _rename_legacy_ids(item) for key, item in value.items()}
    return value


def test_the_door_delivery_is_only_the_quote() -> None:
    entry = _entries(LIVE_PACKAGE)["k_sl_1c_f_r1"]

    assert _collapse_whitespace(entry.delivery_text) == _collapse_whitespace(
        story_text("claim:k_sl_1c_f_r1.text", source=True)
    )
    assert [list(group) for group in entry.must_convey] == [[sw("$theorist.first")], ["door"]]


def test_the_door_stance_lives_in_the_scene_details() -> None:
    package = load_story_package(LIVE_PACKAGE)
    scene = next(scene for scene in package.scenes if scene.metadata.scene_id == "1C")
    expected_details = [
        "transfer van at the dock ramp",
        "sedated captives in grey blankets",
        "numbers stenciled a hand high across the upper back, under the fold of the raised hood",
        "a stumbling captive whose blanket is worn down to 118-06, and a hooded woman right behind her",
        "water pallets as cover",
        "service entrance",
        sw("$theorist.first with his back to the ramp, watching the door"),
    ]
    details = [list(beat.details) for beat in scene.beats.values()]

    assert expected_details in details
    assert sw("$theorist.first watching the door") not in {detail for beat in details for detail in beat}


def test_gating_and_conveyance_are_unchanged() -> None:
    live_entries = _entries(LIVE_PACKAGE)
    frozen_entries = _entries(FROZEN_PACKAGE)

    live = live_entries["k_sl_1c_f_r1"].model_dump(mode="json")
    frozen = sw_frozen_data(_rename_legacy_ids(frozen_entries["k_sl_1c_f_r1"].model_dump(mode="json")))
    live.pop("delivery_text")
    frozen.pop("delivery_text")
    for key in ("earn_when", "statement"):
        frozen[key] = live[key]
    assert live == frozen

    for entry_id in ("k_sl_1c_f_r1", "k_sl_2b_e_r1"):
        entry = live_entries[entry_id]
        assert unconveyed_terms(entry.must_convey, entry.delivery_text) == ()

    assert [list(group) for group in live_entries["k_sl_2b_e_r1"].must_convey] == [
        ["reader"],
        ["three"],
        [sw("$theorist.first")],
    ]
