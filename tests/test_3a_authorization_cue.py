from __future__ import annotations

from pathlib import Path

from storygame.story_source.yamlio import load_document

SCENE_3A = Path(__file__).parents[1] / "data" / "stories" / "continuity-initiative" / "source" / "scenes" / "3A.yaml"


def test_friend_points_to_the_official_behind_the_treatment_wing_window() -> None:
    """The authorization is now held by the official in the room, behind the treatment-wing door."""
    lines = load_document(SCENE_3A)["lines"]
    assert "medical_point_3a" not in lines
    text = lines["friend_points_3a"]
    assert "authorization" in text
    assert "treatment-wing door" in text
    assert "behind that window" in text
    assert "runner" not in text
