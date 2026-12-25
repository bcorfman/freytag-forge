from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from storygame.fast_yaml import load as load_yaml
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
SCENE_IDS = ("2A", "2B", "2C", "3A")


def _scene(scene_id: str):
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id)


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = ROOT / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from _strings(child)


def test_2a_entry_does_not_recite_the_steps() -> None:
    """The 2A entry keeps the fault challenge without reciting the inspection steps."""
    entry = _scene("2A").metadata.entry_text

    assert "If there is a fault, show me" in entry
    assert all(phrase not in entry for phrase in ("Put your hands on the lines", "read the gauge", "trace the vent"))


def test_2b_theorist_pressure_has_no_empty_hurry_lines() -> None:
    """Theorist pressure in 2B stays present without empty two-minute or next-minute urgency."""
    pressure = _scene("2B").metadata.pressure_moments["theorist"]

    assert pressure
    assert any(line.startswith(sw("$theorist") + " has stopped whispering") for line in pressure)
    assert all("two minutes" not in line.casefold() and "next minute" not in line.casefold() for line in pressure)


def test_2c_theorist_does_not_list_both_options() -> None:
    """The 2C theorist choice names neither both destinations nor a pick-one instruction."""
    text = _source_scene("2C")["lines"]["theorist_choice_2c"]
    lowered = text.casefold()

    assert text
    assert text.startswith("$theorist")
    assert not ("uplink" in lowered and "carts" in lowered)
    assert "pick one" not in lowered


def test_3a_override_deadline_is_committed_with_each_authorization_path() -> None:
    """The removed deadline beat is replaced by J's three authorization paths, each carrying the expiry fact."""
    reveal = next(item for item in _source_scene("3A")["reveals"] if item.get("storylet_id") == "SL-3A-J")
    variants = reveal.get("variants", {})

    assert set(variants) == {"r1", "r2", "r3"}
    assert all(variant.get("commits", {}).get("override_codes_deadline_known") is True for variant in variants.values())


def test_no_story_text_in_the_span_says_two_minutes() -> None:
    """No entry, pressure moment, or named line in the 2A–3A span says two minutes."""
    for scene_id in SCENE_IDS:
        source = _source_scene(scene_id)
        for section in ("pressure_moments", "lines", "entry"):
            assert all("two minutes" not in text.casefold() for text in _strings(source.get(section)))
