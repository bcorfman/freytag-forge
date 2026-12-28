"""Staging replay 7: the cart tipped twice, and $executive.first's technician line read as a stray aside.

The player shoves the cart and the model narrates it going over; the authored beat then had $theorist.first tip it
again. And $executive.first's closing line about the county technician never said why she raised it.
"""

from __future__ import annotations

from pathlib import Path

from storygame.fast_yaml import load

ROOT = Path("data/stories/continuity-initiative/source/scenes")


def _cart_variants() -> list[str]:
    scene = load((ROOT / "2B.yaml").read_text())
    texts = []
    for storylet in scene["reveals"]:
        for variant in (storylet.get("variants") or {}).values():
            text = variant.get("text") or ""
            if "binder cart" in text and "nothing is left standing" in text:
                texts.append(text)
    return texts


def test_the_cart_beat_finishes_the_job_instead_of_tipping_it_again() -> None:
    texts = _cart_variants()
    assert texts
    for text in texts:
        assert "puts his shoulder to it and tips it" not in text.replace("$theorist", "he")
        assert "tips it" not in text
        assert "Rocking or upright" in text
        assert "Binders skid" not in text


def test_executives_technician_line_is_leverage_not_an_aside() -> None:
    scene = load((ROOT / "2C.yaml").read_text())
    added = [a["text"] for a in scene["entry_additions"] if "tech_found" in (a.get("when") or [])]
    assert len(added) == 1
    text = added[0]
    assert "I have the number" not in text
    assert "Let us not make this a conversation" not in text
    assert "reading that badge number aloud" in text
    assert "I have not told them whose hands it is in" in text
