"""Validate the placement of a pacing beat within its scene."""

from __future__ import annotations

from collections.abc import Sequence


def beat_position_error(events: Sequence[object], beat_id: str, scene_id: str) -> str | None:
    """Return an error when a beat is not placed before the first later-turn event in its scene."""

    scene_events = [event for event in events if getattr(event, "scene_id", None) == scene_id]
    beat_position = next(
        (position for position, event in enumerate(scene_events) if getattr(event, "id", None) == beat_id), None
    )
    if beat_position is None:
        return f"beat {beat_id} is missing from scene {scene_id}"

    beat = scene_events[beat_position]
    beat_turn = getattr(beat, "at_turn", None)
    later_position = next(
        (
            position
            for position, event in enumerate(scene_events)
            if position != beat_position and getattr(event, "at_turn", None) > beat_turn
        ),
        None,
    )
    expected_position = len(scene_events) - 1 if later_position is None else later_position - 1
    if beat_position == expected_position:
        return None
    if later_position is None:
        return (
            f"beat {beat_id} (turn {beat_turn}) must sit at the end of its scene's events; "
            f"it sits at position {beat_position + 1}"
        )
    later_event = scene_events[later_position]
    return (
        f"beat {beat_id} (turn {beat_turn}) must sit directly before event {getattr(later_event, 'id', None)} "
        f"(turn {getattr(later_event, 'at_turn', None)}), the first later-turn event of its scene; "
        f"it sits at position {beat_position + 1}"
    )
