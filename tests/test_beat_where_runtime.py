from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactPredicate, PacingEvent, PacingRealization

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
EFFECT = Fact(predicate="where_pressure", subject="story", value="true")


def _package(*, realizations=None, where="kitchen"):
    if realizations is None:
        realizations = (PacingRealization(text="The kitchen pressure arrives.", verbatim=True),)
    event = PacingEvent(
        id="where_pressure",
        scene_id="1A",
        at_turn=1,
        effects=(FactPredicate(fact_id="where_pressure", equals=True),),
        where=where,
        realizations=realizations,
    )
    pacing = PACKAGE.pacing.model_copy(update={"events": (event,)})
    return PACKAGE.model_copy(update={"pacing": pacing})


def _reply(*, changes=(), prose="Kristin studies the kitchen.") -> str:
    return json.dumps(
        {
            "prose": prose,
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": list(changes),
            "commitments": [],
            "discovery": None,
        }
    )


def _draft(state: RuntimeState, *, changes=()):
    return run_draft_line(state, "Walk there.", lambda _request: _reply(changes=changes))


def test_where_beat_waits_and_fires_once() -> None:
    state = RuntimeState.bootstrap(_package())
    first = _draft(
        state,
        changes=({"op": "move", "thing": "Kristin", "to": "outside the house", "by": "Kristin"},),
    )

    assert first.records[0].stop is None
    assert world_for(state.package, state.facts).area("kristin") == "outside_house"
    assert "where_pressure" not in state.fired_event_ids
    assert EFFECT not in state.facts.asserted
    assert state.last_turn_delivery.complication_text is None

    _draft(state, changes=({"op": "move", "thing": "Kristin", "to": "kitchen", "by": "Kristin"},))
    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."

    _draft(state)
    assert list(state.fired_event_ids).count("where_pressure") == 1
    assert list(state.facts.asserted).count(EFFECT) == 1


def test_where_beat_is_judged_after_the_move() -> None:
    state = RuntimeState.bootstrap(_package())
    result = _draft(
        state,
        changes=({"op": "move", "thing": "Kristin", "to": "outside the house", "by": "Kristin"},),
    )

    assert result.records[0].changes[0].thing == "kristin"
    assert "where_pressure" not in state.fired_event_ids
    assert EFFECT not in state.facts.asserted
    assert state.last_turn_delivery.complication_text is None


def test_beat_realization_effect_guard_is_consistent_with_where() -> None:
    realizations = (
        PacingRealization(
            text="The guarded pressure arrives.",
            when=(FactPredicate(fact_id="where_pressure", equals=True),),
            verbatim=True,
        ),
        PacingRealization(text="The fallback pressure arrives.", verbatim=True),
    )

    for where in (None, "kitchen"):
        state = RuntimeState.bootstrap(_package(where=where, realizations=realizations))
        RuntimeEngine(
            state, lambda _command: {"segments": [{"kind": "narration", "text": "The house is quiet."}]}
        ).turn("Search the kitchen.")

        assert state.last_turn_delivery.complication_text == "The guarded pressure arrives."


def test_where_beat_shows_elsewhere() -> None:
    package = _package(
        realizations=(
            PacingRealization(
                text="The kitchen pressure arrives.",
                elsewhere="Somewhere else, the kitchen pressure goes unnoticed.",
                verbatim=True,
            ),
        )
    )
    state = RuntimeState.bootstrap(package)
    assert world_for(package, state.facts).move("kristin", "outside_house").ok

    RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The yard is quiet."}]}).turn(
        "Search the yard."
    )

    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "Somewhere else, the kitchen pressure goes unnoticed."


def test_where_beat_counts_a_sub_area_as_inside() -> None:
    package = _package(where="mcgehee_home")
    state = RuntimeState.bootstrap(package)

    RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The kitchen is warm."}]}).turn(
        "Search the kitchen."
    )

    assert "where_pressure" in state.fired_event_ids
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."


def test_where_beat_works_in_todays_game() -> None:
    state = RuntimeState.bootstrap(_package())
    engine = RuntimeEngine(state, lambda _command: {"segments": [{"kind": "narration", "text": "The house is quiet."}]})

    proposal = engine.turn("Search the kitchen.")

    assert "where_pressure" in state.fired_event_ids
    assert EFFECT in state.facts.asserted
    assert state.last_turn_delivery.complication_text == "The kitchen pressure arrives."
    assert proposal.segments[-1].text == "The kitchen pressure arrives."
