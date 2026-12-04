from __future__ import annotations

from storygame.runtime.draft_fallback import bearing_thing
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from tests.story_words import sw
from tests.test_draft_turn import reply, state_for


def _bad_json(_request):
    return "not json"


def test_rejected_piece_publishes_goal_and_visible_thing():
    state = state_for()
    result = run_draft_line(state, "Examine the back door.", _bad_json, repair_used=True)

    record = result.records[0]
    assert record.stop == "piece_failure"
    assert record.fallback is True
    assert result.published == record.text
    assert result.published.startswith("That did not work. Goal: ")
    assert " can see " in result.published
    assert state.turn_index == 0


def test_selector_is_two_sided():
    state = state_for()
    visible = "back_door"
    hidden = "park_loudspeaker"
    protagonist = state.package.world.protagonist_id

    assert bearing_thing(state, ("k_sl_1a_a_r1", "k_sl_1b_g_r1")) == visible
    assert bearing_thing(state, ("k_sl_1b_g_r1",), exclude=(visible,)) != hidden
    assert bearing_thing(state, ("k_sl_1a_a_r1",), exclude=(visible,)) != visible
    assert bearing_thing(state, ("k_sl_1a_a_r1",), exclude=(protagonist,)) != protagonist
    later = next(
        dependency
        for transition in state.package.pacing.transitions
        if transition.source_scene_id != state.current_scene_id
        for dependency in transition.required_dependencies
    )
    assert bearing_thing(state, (later,), exclude=(later,)) != later
    assert bearing_thing(state, (later,), exclude=()) != later


def test_free_stops_have_no_fallback():
    state = state_for()
    result = run_draft_line(
        state,
        "Examine the back door.",
        lambda _request: __import__("json").dumps(
            reply(clarify=["drawer", "back door"], attempt={"about": [], "relocates": []})
        ),
    )

    record = result.records[0]
    assert record.stop == "clarification"
    assert record.fallback is False
    assert result.published == record.text


def test_fallback_scorer_terms_are_two_sided():
    record = PieceRecord(
        line_index=1,
        piece_index=1,
        command="look",
        scene="1A",
        freytag_phase="rising",
        objective_id="1A",
        turn_before=0,
        turn_after=0,
        outcome="rejected",
        stop="piece_failure",
        rejected=True,
        text=sw(
            "That did not work. Goal: Find evidence of $friend.first's disappearance. "
            "$player.first can see the back door."
        ),
        fallback=True,
    )
    case = {"expect": {"stops": ["piece_failure"], "turns_counted": 0, "model_calls": 0, "terms": []}}
    fallback_score = score_line(
        case | {"expect": {**case["expect"], "terms": ["fallback"]}},
        records=[record],
        published=record.text,
        calls=[],
    )
    names_score = score_line(
        case | {"expect": {**case["expect"], "terms": ["fallback(names goal and one visible thing)"]}},
        records=[record],
        published=record.text,
        calls=[],
        package=state_for().package,
    )
    unscored_names_score = score_line(
        case | {"expect": {**case["expect"], "terms": ["fallback(names goal and one visible thing)"]}},
        records=[record],
        published=record.text,
        calls=[],
        package=None,
    )
    assert fallback_score.verdict == "pass"
    assert names_score.verdict == "pass"
    assert unscored_names_score.verdict == "incomplete"


def test_lighthouse_keeper_rejected_piece_has_fallback():
    state = state_for("lighthouse-keeper")
    result = run_draft_line(state, "Examine the lantern.", _bad_json, repair_used=True)

    assert result.records[0].fallback is True
    assert result.published == result.records[0].text
