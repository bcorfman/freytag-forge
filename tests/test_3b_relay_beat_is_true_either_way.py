"""Brandon's walk to the relay reads true whether or not Kristin told him to go.

Full-run review (3B commands 9 and 10): the player told him to authenticate the relay, he answered "heading to the
relay chamber now", and the next beat said "He does not wait to be told."
"""

from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path("data/stories/continuity-initiative/source/scenes")


def test_the_relay_beat_does_not_claim_he_was_never_told() -> None:
    source = (PACKAGE_ROOT / "3B.yaml").read_text()
    assert "does not wait to be told" not in source


def test_the_relay_beat_keeps_him_acting_on_his_own_decision() -> None:
    source = (PACKAGE_ROOT / "3B.yaml").read_text()
    assert source.count("He has already decided.") == 2
