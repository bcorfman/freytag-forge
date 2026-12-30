from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import StoryPackageError, _validate, load_story_package
from storygame.story_package.models import StoryBreak

ROOT = Path(__file__).parents[1]
BREAK_FACT = "watch_handed_to_friend"


def _package(*, scene_id: str = "1A", breaks: tuple[StoryBreak, ...] = ()):
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    return package.model_copy(update={"world": package.world.model_copy(update={"story_breaks": breaks})})


def _state(*, scene_id: str = "1A", breaks: tuple[StoryBreak, ...] = ()) -> RuntimeState:
    state = RuntimeState.bootstrap(_package(scene_id=scene_id, breaks=breaks))
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    return state


def _break(*, scene_id: str = "1A", thing: str = "player_watch") -> StoryBreak:
    return StoryBreak(
        id="watch_handoff",
        scene_id=scene_id,
        thing=thing,
        holder="friend",
        fact=BREAK_FACT,
        warning="Handing over the watch changes what happens next.",
    )


def _handover_model(state: RuntimeState) -> FakeModel:
    world = world_for(state.package, state.facts)
    return FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": {
                    "prose": f"{world.name('player')} gives the watch to {world.name('friend')}.",
                    "attempt": {"about": [], "relocates": []},
                    "clarify": [],
                    "additions": [],
                    "changes": [
                        {
                            "op": "place",
                            "thing": world.name("player_watch"),
                            "to": world.name("friend"),
                            "by": world.name("player"),
                        }
                    ],
                    "commitments": [],
                    "discovery": None,
                },
            }
        ]
    )


def _command(state: RuntimeState) -> str:
    world = world_for(state.package, state.facts)
    return f"Give the {world.name('player_watch')} to {world.name('friend')}."


def test_story_break_holds_the_handover_and_sets_its_fact_on_continue() -> None:
    state = _state(breaks=(_break(),))
    result = run_draft_line(state, _command(state), _handover_model(state), repair_used=True)

    assert result.records[0].stop == "warning"
    assert result.records[0].warning.sources == ["story_break"]
    assert result.records[0].warning.threatened_ids == ["player_watch"]
    assert "Handing over the watch changes what happens next. Continue, or go back?" in result.published
    assert world_for(state.package, state.facts).holder("player_watch") == "player"
    assert Fact(predicate=BREAK_FACT, subject="story", value="true") not in state.facts.asserted

    resolve_draft_warning(state, "continue")

    assert world_for(state.package, state.facts).holder("player_watch") == "friend"
    assert Fact(predicate=BREAK_FACT, subject="story", value="true") in state.facts.asserted


def test_story_break_go_back_restores_the_handover_and_fact() -> None:
    state = _state(breaks=(_break(),))
    run_draft_line(state, _command(state), _handover_model(state), repair_used=True)

    resolve_draft_warning(state, "go_back")

    assert world_for(state.package, state.facts).holder("player_watch") == "player"
    assert Fact(predicate=BREAK_FACT, subject="story", value="true") not in state.facts.asserted


def test_story_break_only_applies_in_its_declared_scene_and_empty_packages_are_unchanged() -> None:
    other_scene = _state(breaks=(_break(scene_id="1B"),))
    result = run_draft_line(other_scene, _command(other_scene), _handover_model(other_scene), repair_used=True)
    assert result.records[0].stop is None
    assert world_for(other_scene.package, other_scene.facts).holder("player_watch") == "friend"
    assert Fact(predicate=BREAK_FACT, subject="story", value="true") not in other_scene.facts.asserted

    ordinary = _state()
    result = run_draft_line(ordinary, _command(ordinary), _handover_model(ordinary), repair_used=True)
    assert result.records[0].stop is None
    assert world_for(ordinary.package, ordinary.facts).holder("player_watch") == "friend"


def test_loader_rejects_a_story_break_with_an_unknown_thing() -> None:
    package = _package(breaks=(_break(thing="missing_item"),))

    with pytest.raises(StoryPackageError, match="watch_handoff"):
        _validate(package)
