from __future__ import annotations

from pathlib import Path

from storygame.story_source.yamlio import load_document

SCENE_3A = Path(__file__).parents[1] / "data" / "stories" / "continuity-initiative" / "source" / "scenes" / "3A.yaml"


def test_friend_tells_the_player_a_runner_is_already_fetching_the_authorization() -> None:
    """The treatment wing is not a place the player can enter, so the friend must say who is fetching the code."""
    lines = load_document(SCENE_3A)["lines"]
    for line_id in ("medical_point_3a", "friend_points_3a"):
        text = lines[line_id]
        assert "runner" in text, line_id
        assert "treatment wing tonight" not in text, line_id
