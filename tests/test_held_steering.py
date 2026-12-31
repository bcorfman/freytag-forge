from pathlib import Path

from storygame.runtime.draft_repair import repair_payload
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
PACKAGE = load_story_package(STORY_ROOT)


def _state(scene_id: str):
    return state_from_snapshot(PACKAGE, load_entry_snapshot(STORY_ROOT, scene_id), STORY_ROOT)


def _held_instructions(state) -> list[str]:
    return repair_payload(
        {"instructions": []},
        previous_reply="{}",
        refusals=[{"step": 9, "code": "held_story_move", "fields": ["changes.0"]}],
        state=state,
    )["instructions"]


def test_held_repair_later_scene_cues_are_not_sent() -> None:
    state = _state("1A")
    instructions = _held_instructions(state)
    authored = [line for line in instructions if line.startswith("Authored steering cue:")]
    later_scene_text = [
        text
        for delivery in PACKAGE.deliveries
        if delivery.scene_id != state.current_scene_id
        for text in (delivery.cue_text, delivery.nudge_text)
        if text
    ]

    assert all(text not in authored for text in later_scene_text)


def test_held_repair_closed_path_skips_unearnable_claims() -> None:
    closed = _state("1B")
    closed.facts.assert_fact(Fact(predicate="officer_along", subject="story", value="true"))
    closed_text = "\n".join(_held_instructions(closed))

    open_path = _state("1B")
    open_path.facts.assert_fact(Fact(predicate="officer_along", subject="story", value="false"))
    open_text = "\n".join(_held_instructions(open_path))

    for text in (
        "The man watching Claire waits near the service path.",
        "The man by the service path hasn't taken his eyes off Claire. She wonders if he knows something.",
        "The stranger goes quiet whenever the missing come up, as if he knows what happened to them.",
    ):
        assert text not in closed_text
        assert text in open_text
