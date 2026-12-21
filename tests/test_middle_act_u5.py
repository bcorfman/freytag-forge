from __future__ import annotations

from pathlib import Path
from typing import Any

from storygame.fast_yaml import load as load_yaml
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)


def _scene_source(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _beat(scene_id: str, beat_id: str) -> dict[str, Any]:
    return next(beat for beat in _scene_source(scene_id)["beats"] if beat["id"] == beat_id)


def test_u5_2b_declares_tech_found_fact() -> None:
    """2B carries the fact raised when security finds the pump tech."""
    assert "tech_found" in _scene_source("2B")["facts"]


def test_u5_2b_open_tech_beat_sets_tech_found_at_turn_one() -> None:
    """An exposed tech is found at the first archive turn with verbatim radio text."""
    beat = _beat("2B", "tech_found_open_2b")

    assert beat["at_turn"] == 1
    assert beat["when"] == {"tech_left_in_open": True}
    assert beat["sets"] == {"tech_found": True}
    assert len(beat["say"]) == 1
    assert beat["say"][0]["verbatim"] is True
    assert beat["say"][0]["text"] == (
        'A radio at the far end of the stacks crackles. "Pump tech down at the side gate, out cold. '
        'Badge missing. Check every badge in the building."'
    )


def test_u5_2b_hidden_tech_beat_sets_tech_found_at_turn_three() -> None:
    """A hidden tech is found at the third archive turn with verbatim radio text."""
    beat = _beat("2B", "tech_found_hidden_2b")

    assert beat["at_turn"] == 3
    assert beat["when"] == {"tech_hidden": True}
    assert beat["sets"] == {"tech_found": True}
    assert len(beat["say"]) == 1
    assert beat["say"][0]["verbatim"] is True
    assert beat["say"][0]["text"] == (
        'The radio at the far end crackles again. "We found the pump tech in his own shed. '
        'Out cold, badge missing. Check every badge in the building."'
    )


def test_u5_2c_entry_addition_reports_the_side_gate_after_tech_found() -> None:
    """2C acknowledges the side-gate badge route when the tech has been found."""
    additions = _scene_source("2C")["entry_additions"]
    addition = next(item for item in additions if item["when"] == ["tech_found"])

    assert "side gate" in addition["text"].casefold()
