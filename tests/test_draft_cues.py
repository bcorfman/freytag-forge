from __future__ import annotations

from storygame.runtime.draft_cues import CUE_LINES, PHASE_BOUNDS, choose_cue, cue_lines
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pressure import pressure_moment_for, with_pressure_moment
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_turn import run_draft_line
from tests.test_draft_turn import reply, state_for


def rec(**changes) -> PieceRecord:
    value = {
        "line_index": 1,
        "piece_index": 1,
        "command": "Search the room.",
        "scene": "S1",
        "freytag_phase": "exposition",
        "objective_id": "S1",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    value.update(changes)
    return PieceRecord(**value)


def test_first_pressure_cue_and_timer():
    bound = PHASE_BOUNDS["exposition"]
    assert choose_cue([], scene="S1", phase="exposition", turn_in_scene=bound.first, stall_count=0) == {
        "kind": "pressure",
        "entity_id": None,
    }
    sent = rec(cues=[{"kind": "pressure", "entity_id": None}], pressure_moment_sent=True)
    assert choose_cue([sent], scene="S1", phase="exposition", turn_in_scene=bound.first, stall_count=0) is None
    quiet_records = [sent, *(rec(line_index=index) for index in range(2, bound.quiet + 1))]
    assert choose_cue(
        quiet_records,
        scene="S1",
        phase="exposition",
        turn_in_scene=bound.first + bound.quiet - 1,
        stall_count=0,
    ) == {"kind": "pressure", "entity_id": None}


def test_goal_cue_spacing():
    bound = PHASE_BOUNDS["exposition"]
    gap = bound.stall - 2
    sent = rec(cues=[{"kind": "goal", "entity_id": "lantern"}], stall_count=gap)
    assert choose_cue(
        [sent],
        scene="S1",
        phase="exposition",
        turn_in_scene=0,
        stall_count=sent.stall_count + gap,
        goal_pick=lambda exclude: "key" if "lantern" in exclude else "lantern",
    ) == {"kind": "goal", "entity_id": "key"}


def test_one_cue_priority():
    bound = PHASE_BOUNDS["exposition"]
    assert choose_cue(
        [],
        scene="S1",
        phase="exposition",
        turn_in_scene=bound.first,
        stall_count=bound.stall - 2,
        goal_pick=lambda _exclude: "key",
        closing={"thread_id": "thread", "entity_id": "door"},
    ) == {"kind": "closing", "thread_id": "thread", "entity_id": "door"}
    assert (
        choose_cue(
            [],
            scene="S1",
            phase="exposition",
            turn_in_scene=bound.first,
            stall_count=bound.stall - 2,
            goal_pick=lambda _exclude: "key",
            beat_now=True,
        )
        is None
    )


def test_tentpole_room():
    from storygame.runtime.draft_cue_wiring import tentpole_for

    assert tentpole_for(None, []) is None


def test_cue_reaches_request_and_record():
    cue = {"kind": "pressure", "entity_id": None}
    assert cue_lines(cue) == []


def test_every_cue_line_has_a_trigger():
    assert CUE_LINES
    assert all(trigger and template for trigger, template in CUE_LINES)
    assert len({template for _trigger, template in CUE_LINES}) == len(CUE_LINES)


def test_denied_again_publishes_without_hint_cue():
    state = state_for()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": reply(discovery="o:k_sl_1a_b_r0")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {
                    "answers_command": "yes",
                    "changes_match": "yes",
                    "discovery_met": "no",
                    "conflicts": [],
                },
            },
            {"kind": "draft", "piece": 1, "reply": reply(discovery="o:k_sl_1a_b_r0")},
        ]
    )
    result = run_draft_line(state, "Run my fingers slowly along the underside of the drawer.", fake)
    assert result.records[0].refusals[-1].code == "discovery_denied"
    assert not result.published.startswith("That did not work.")
    assert result.records[0].cues == []


def test_pressure_cue_sends_no_line_to_the_model():
    record = rec(scene="2B", cues=[{"kind": "pressure", "entity_id": "theorist"}])
    old_lines = (
        "Make one person or the clock act now.",
        "This time use {name}.",
        "This time use the clock.",
        "What {name} wants: ...",
        "What presses now: ...",
    )
    assert record.cues[0].kind == "pressure"
    assert record.cues[0].entity_id == "theorist"
    assert cue_lines(record.cues[0].model_dump()) == []
    assert all(line not in cue_lines(record.cues[0].model_dump()) for line in old_lines)


def test_pressure_moment_is_appended_once_and_in_order():
    from tests.test_draft_turn import state_for

    state = state_for()
    first = with_pressure_moment(
        state,
        rec(scene="2B", text="Model prose.", cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}]),
        (),
    )
    second = with_pressure_moment(
        state,
        rec(scene="2B", text="Model prose.", cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}]),
        (first,),
    )
    clock = with_pressure_moment(
        state,
        rec(scene="2B", text="Model prose.", cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}]),
        (first, second),
    )
    assert first.text == (
        "Model prose.\n\nTwo aisles over, the shift supervisor reads a badge number aloud and waits. "
        "Nobody answers. He marks his clipboard and turns into the next row, toward them."
    )
    assert second.text.endswith(
        "The shift supervisor stops at the end of the aisle and runs the handheld reader along the shelving. "
        "It chirps at nothing. He frowns and starts over."
    )
    assert clock.text == (
        "Model prose.\n\nSomewhere behind the stacks a door bangs shut. The sweep has reached the next row."
    )


def test_pressure_moment_falls_back_to_the_clock_list():
    from tests.test_draft_turn import state_for

    state = state_for()
    first = with_pressure_moment(
        state,
        rec(scene="2B", text="Model prose.", cues=[{"kind": "pressure", "entity_id": "friend"}]),
        (),
    )
    exhausted = rec(
        scene="2B",
        cues=[{"kind": "pressure", "entity_id": "friend"}],
        pressure_moment_sent=True,
        pressure_moment_source="clock",
    )
    assert first.text.endswith("Somewhere behind the stacks a door bangs shut. The sweep has reached the next row.")
    assert pressure_moment_for(state, exhausted, (first,)) is None


def test_pressure_moment_is_held_on_a_reveal_turn():
    from tests.test_draft_turn import state_for

    state = state_for()
    held = rec(
        scene="2B",
        text="Model prose.",
        cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}],
        discovery={"requested": "o1", "verdict": "yes", "granted": True},
    )
    quiet = rec(scene="2B", text="Model prose.", cues=[{"kind": "pressure", "entity_id": "shift_supervisor"}])
    assert with_pressure_moment(state, held, ()).text == "Model prose."
    assert with_pressure_moment(state, quiet, ()).text.endswith("toward them.")
    assert not held.pressure_moment_sent


def test_pressure_timer_resets_when_a_moment_is_shown():
    bound = PHASE_BOUNDS["exposition"]
    sent = rec(cues=[{"kind": "pressure", "entity_id": None}], pressure_moment_sent=True)
    quiet = [sent, *(rec(line_index=index) for index in range(2, bound.quiet))]
    assert choose_cue(quiet, scene="S1", phase="exposition", turn_in_scene=bound.first + 1, stall_count=0) is None
    assert choose_cue(
        [*quiet, rec(line_index=bound.quiet)],
        scene="S1",
        phase="exposition",
        turn_in_scene=bound.first + bound.quiet,
        stall_count=0,
    ) == {"kind": "pressure", "entity_id": None}
