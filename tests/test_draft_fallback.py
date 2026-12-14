from __future__ import annotations

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_fallback import bearing_thing
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.draft_scorer import score_line
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine_text import protagonist_name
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
    assert result.published.startswith("That did not work.")
    assert " can see " in result.published
    assert state.turn_index == 0


def test_fallback_line_does_not_name_the_goal():
    state = state_for()
    result = run_draft_line(state, "Examine the back door.", _bad_json, repair_used=True)

    assert result.published == "That did not work. Kristin can see the drawer."
    assert "Goal" not in result.published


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
        text=sw("That did not work. $player.first can see the back door."),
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
        case | {"expect": {**case["expect"], "terms": ["fallback(names one visible thing)"]}},
        records=[record],
        published=record.text,
        calls=[],
        package=state_for().package,
    )
    unscored_names_score = score_line(
        case | {"expect": {**case["expect"], "terms": ["fallback(names one visible thing)"]}},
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


def _glass_reply():
    return reply(
        additions=[
            {
                "ref": "new1",
                "name": "glass",
                "kind": "thing",
                "parent": "kitchen",
                "description": "A glass.",
                "role": "scenery",
            }
        ]
    )


def test_failed_search_names_the_missing_thing():
    state = state_for()
    result = run_draft_line(
        state,
        "Pour a glass of water at the sink.",
        FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _glass_reply()},
                {"kind": "draft", "piece": 1, "reply": _glass_reply()},
            ]
        ),
    )

    assert any(
        result.published.startswith(prefix)
        for prefix in (
            f"{protagonist_name(state.package)} finds no glass here.",
            f"There is no glass anywhere {protagonist_name(state.package)} looks.",
            f"{protagonist_name(state.package)} looks for the glass and comes up empty.",
        )
    )
    assert "Goal: " not in result.published and " can see " in result.published


def test_failed_search_sentence_varies_by_turn():
    prefixes = []
    for turn_index in range(3):
        state = state_for()
        state.turn_index = turn_index
        result = run_draft_line(
            state,
            "Pour a glass of water at the sink.",
            FakeModel(
                [
                    {
                        "kind": "draft",
                        "piece": 1,
                        "reply": _glass_reply(),
                    },
                    {
                        "kind": "draft",
                        "piece": 1,
                        "reply": _glass_reply(),
                    },
                ]
            ),
        )
        prefixes.append(result.published.split(" Kristin can see", 1)[0])

    name = protagonist_name(state.package)
    assert prefixes == [
        f"{name} finds no glass here.",
        f"There is no glass anywhere {name} looks.",
        f"{name} looks for the glass and comes up empty.",
    ]


def test_other_failures_keep_the_old_line():
    state = state_for()
    result = run_draft_line(state, "Examine the back door.", _bad_json, repair_used=True)

    assert result.published.startswith("That did not work.")
