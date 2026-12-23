"""Scene 1A has one officer. The story never narrates a second officer the world does not hold."""

from __future__ import annotations

import re
from pathlib import Path

from storygame.story_source.yamlio import load_document

SCENES = Path("data/stories/continuity-initiative/source/scenes")
SCENE = load_document(SCENES / "1A.yaml")
MATCH = (SCENES / "1A.match.yaml").read_text()


def _beat_text(beat_id: str) -> str:
    beat = next(beat for beat in SCENE["beats"] if beat["id"] == beat_id)
    return " ".join(entry["text"] for entry in beat["say"])


def _storylet_variants() -> list[dict]:
    return [variant for storylet in SCENE["reveals"] for variant in storylet.get("variants", {}).values()]


def test_the_patrol_arrives_with_one_officer() -> None:
    """The arrival line shows one officer getting out and walking to the door."""
    text = _beat_text("patrol_arrives_1a")
    assert "federal emergency patrol" in text
    assert "An officer gets out" in text
    assert "Two officers" not in text
    assert "The other" not in text


def test_no_authored_narration_in_1a_speaks_of_several_officers() -> None:
    """Beats and storylet variants never use the plural 'officers'."""
    texts = [entry["text"] for beat in SCENE["beats"] for entry in beat.get("say", ())]
    texts += [variant.get("text", "") for variant in _storylet_variants()]
    for text in texts:
        assert not re.search(r"\bofficers\b", text, re.IGNORECASE), text


def test_the_questioning_storylet_has_one_officer_asking() -> None:
    """The first SL-1A-C variant has the officer ask and keeps the research and patrol words."""
    variant = next(v for v in _storylet_variants() if v.get("realization_id") == "SL-1A-C-R1")
    assert "The officer asks about" in variant["text"]
    assert "research" in variant["text"]
    assert variant["earn_when"].startswith("watches or listens while the officer asks about")


def test_the_gate_tape_is_the_patrols_mark() -> None:
    """The reflective-tape variant says the patrol marked the house, not 'the officers'."""
    variant = next(v for v in _storylet_variants() if v.get("realization_id") == "SL-1A-C-R2")
    assert "The patrol marked the house." in variant["text"]


def test_the_not_yet_known_line_asks_about_the_patrol() -> None:
    """The unspoken-knowledge line no longer counts officers."""
    assert "Whether the patrol means to come back." in MATCH
    assert "Whether the officers mean to come back." not in MATCH
