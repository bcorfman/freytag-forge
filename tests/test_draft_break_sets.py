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


def _package(*, breaks: tuple[StoryBreak, ...] = ()):
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    return package.model_copy(update={"world": package.world.model_copy(update={"story_breaks": breaks})})


def _break(*, also_sets: dict[str, bool]) -> StoryBreak:
    return StoryBreak(
        id="watch_handoff",
        scene_id="1A",
        thing="player_watch",
        holder="friend",
        fact="patrol_on_scene",
        warning="Handing over the watch changes what happens next.",
        also_sets=also_sets,
    )


def _state(story_break: StoryBreak) -> RuntimeState:
    state = RuntimeState.bootstrap(_package(breaks=(story_break,)))
    assert world_for(state.package, state.facts).move("friend", "kitchen", by="player").ok
    return state


def _command(state: RuntimeState) -> str:
    world = world_for(state.package, state.facts)
    return f"Give the {world.name('player_watch')} to {world.name('friend')}."


def _model(state: RuntimeState) -> FakeModel:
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


def test_continue_commits_also_sets_and_runs_world_effects() -> None:
    state = _state(_break(also_sets={"patrol_departed": True}))

    result = run_draft_line(state, _command(state), _model(state), repair_used=True)
    assert result.records[0].stop == "warning"

    resolve_draft_warning(state, "continue")

    assert Fact(predicate="patrol_departed", subject="story", value="true") in state.facts.asserted
    assert world_for(state.package, state.facts).area("officer") == "patrol_staging"


def test_go_back_does_not_commit_also_sets() -> None:
    state = _state(_break(also_sets={"patrol_departed": True}))

    run_draft_line(state, _command(state), _model(state), repair_used=True)
    resolve_draft_warning(state, "go_back")

    assert Fact(predicate="patrol_departed", subject="story", value="true") not in state.facts.asserted


def test_loader_names_unknown_also_set_fact_with_break_id() -> None:
    package = _package(breaks=(_break(also_sets={"missing_fact": True}),))

    with pytest.raises(StoryPackageError, match="watch_handoff.*missing_fact"):
        _validate(package)
