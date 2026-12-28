"""$theorist.first's walk to the relay reads true whether or not $player.first told him to go.

Full-run review (3B commands 9 and 10): the player told him to authenticate the relay, he answered "heading to the
relay chamber now", and the next beat said "He does not wait to be told."
"""

from __future__ import annotations

from pathlib import Path

from storygame.story_source.yamlio import load_document

PACKAGE_ROOT = Path("data/stories/continuity-initiative/source/scenes")


def test_the_relay_beat_does_not_claim_he_was_never_told() -> None:
    source = (PACKAGE_ROOT / "3B.yaml").read_text()
    assert "does not wait to be told" not in source


def test_the_relay_beat_fires_only_while_his_call_is_unanswered() -> None:
    scene = load_document(PACKAGE_ROOT / "3B.yaml")
    beat = next(item for item in scene["beats"] if item["id"] == "theorist_goes_3b")
    assert dict(beat["when"]) == {"relay_call_pending_3b": True}
    assert all("doesn't wait for an answer" in str(item["text"]) for item in beat["say"])
