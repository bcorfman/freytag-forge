from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.step4_proofs import _reply, _review_reply
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw
from tests.test_continuity_1c_incident import _facts, _state

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _provider(command: str) -> dict[str, object]:
    return {"segments": [{"kind": "narration", "text": f"The action is noted: {command}"}]}


def _claim_provider(knowledge_id: str, command: str) -> dict[str, object]:
    return {
        "segments": [{"kind": "narration", "text": story_text(f"claim:{knowledge_id}.text", package=PACKAGE)}],
        "selected_knowledge_ids": [knowledge_id],
    }


def _arrival_text() -> str:
    return sw(story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE))


def _play(
    state,
    line: str,
    line_index: int,
    *,
    earn_when: str | None = None,
    changes: list[dict[str, str]] | None = None,
    about: list[str] | None = None,
    relocates: list[str] | None = None,
    prose: str = "Kristin waits.",
):
    def model(request):
        if request.kind == "review":
            return _review_reply(discovery=earn_when is not None)
        discovery = None
        if earn_when is not None:
            opportunities = request.payload.get("OPPORTUNITIES") or request.payload.get("opportunities") or []
            discovery = next(
                opportunity["handle"]
                for opportunity in opportunities
                if earn_when in opportunity.get("earn_when", "").casefold()
            )
        return _reply(
            prose=prose,
            about=about or [],
            relocates=relocates or [],
            changes=changes or [],
            discovery=discovery,
        )

    return run_draft_line(state, line, model, line_index=line_index)


def _watch(state, line_index: int):
    return _play(state, "Watch the ramp.", line_index)


def test_waiting_player_gets_the_full_1c_clock() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)
    turns = [engine.turn("Watch the loading docks.") for _ in range(8)]
    by_turn = {index: [segment.text for segment in result.segments] for index, result in enumerate(turns, 1)}

    assert _arrival_text() in by_turn[2]
    assert story_text("beat:ramp_closing_1c.say[0].text", package=PACKAGE) in by_turn[4]
    assert "That chance is gone." in " ".join(by_turn[5])
    assert "A siren sounds somewhere below." in " ".join(by_turn[6])
    assert "The sweep reaches the loading docks." in " ".join(by_turn[8])
    assert state.current_scene_id == "2A"


def test_waiting_player_sees_one_timed_line_per_turn() -> None:
    state = _state()
    results = [_watch(state, line_index) for line_index in range(1, 9)]
    timed_lines = {
        2: story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE),
        3: story_text("beat:crossing_signal_1c.say[0].text", package=PACKAGE),
        4: story_text("beat:ramp_closing_1c.say[0].text", package=PACKAGE),
        5: story_text("beat:transfer_window_1c.say[0].text", package=PACKAGE),
        6: story_text("beat:transfer_nudge_1c.say[0].text", package=PACKAGE),
        8: story_text("beat:transfer_withdrawal_1c.say[0].text", package=PACKAGE),
    }

    for turn, result in enumerate(results, 1):
        found = [marker for marker in timed_lines.values() if marker in result.published]
        assert found == ([timed_lines[turn]] if turn in timed_lines else [])


def test_go_signal_skipped_after_an_early_handoff() -> None:
    state = _state()
    _watch(state, 1)
    _watch(state, 2)

    result = _play(
        state,
        "Give the hooded woman my watch.",
        3,
        earn_when="crosses to the hooded woman",
        about=["hooded woman", "Kristin's watch"],
        prose="Kristin presses her watch into the hooded woman's hand.",
    )

    assert "The van's back doors bang shut" not in result.published
    assert state.current_scene_id == "2A"


def test_handoff_at_turn_five_shows_no_door_text() -> None:
    state = _state()
    for line_index in range(1, 5):
        _watch(state, line_index)

    result = _play(
        state,
        "Give the hooded woman my watch.",
        5,
        earn_when="crosses to the hooded woman",
        about=["hooded woman", "Kristin's watch"],
        prose="Kristin presses her watch into the hooded woman's hand.",
    )

    assert "That chance is gone." not in result.published
    assert state.current_scene_id == "2A"


def test_calling_out_closes_the_window_early() -> None:
    state = _state()
    _watch(state, 1)
    _watch(state, 2)

    heard = _play(
        state,
        "Call to the hooded woman.",
        3,
        earn_when="calls or shouts out loud",
        about=["hooded woman"],
        prose=story_text("claim:k_sl_1c_i_r1.text", package=PACKAGE),
    )

    assert heard.records[-1].refusals == []
    assert heard.records[-1].deliveries == ["k_sl_1c_i_r1"]
    assert "crossing_heard" in _facts(state)
    world = world_for(state.package, state.facts)
    assert world.parent("hooded_woman") == "holding_block"
    assert world.parent("captives") == "holding_block"

    turn_four = _watch(state, 4)
    assert "The van's back doors bang shut" not in turn_four.published
    assert "The van's driver starts the engine" not in turn_four.published
    assert "transfer_window_missed" in _facts(state)

    late_handoff = _play(
        state,
        "Give the hooded woman my watch.",
        4,
        changes=[{"op": "place", "thing": "Kristin's watch", "to": "hooded woman", "by": "Kristin"}],
        about=["hooded woman", "Kristin's watch"],
        relocates=["Kristin's watch"],
        prose="Kristin presses her watch toward the hooded woman.",
    )
    assert any(refusal.code == "out_of_reach" for refusal in late_handoff.records[-1].refusals)
    assert "The van's back doors bang shut" not in late_handoff.published
    assert "The van's driver starts the engine" not in late_handoff.published
    assert world.parent("player_watch") == "player"

    turn_five = _watch(state, 5)
    assert "That chance is gone." not in turn_five.published

    turn_six = _watch(state, 6)
    assert "A siren sounds somewhere below." in turn_six.published

    route = _play(
        state,
        "Follow Brandon through the service entrance.",
        6,
        earn_when="follows brandon through the service entrance",
        about=["Brandon", "service entrance"],
        prose="Brandon leads Kristin through the service entrance.",
    )
    assert route.records[-1].refusals == []
    assert state.current_scene_id == "2A"


def test_call_is_not_offered_as_the_reach() -> None:
    earn_when = story_text("claim:k_sl_1c_c_reach_her.earn_when", package=PACKAGE)
    assert "call" not in earn_when.casefold()


def test_clean_handoff_text_at_turns_three_and_four() -> None:
    for handoff_turn in (3, 4):
        state = _state()
        for line_index in range(1, handoff_turn):
            _watch(state, line_index)
        result = _play(
            state,
            "Give the hooded woman my watch.",
            handoff_turn,
            earn_when="crosses to the hooded woman",
            about=["hooded woman", "Kristin's watch"],
            prose="Kristin presses her watch into the hooded woman's hand.",
        )

        assert "engraved on the back" in result.published
        assert "slams his palm" not in result.published
        assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"
        assert state.current_scene_id == "2A"


def test_near_miss_handoff_text_at_turn_five() -> None:
    state = _state()
    for line_index in range(1, 5):
        _watch(state, line_index)

    result = _play(
        state,
        "Give the hooded woman my watch.",
        5,
        earn_when="crosses to the hooded woman",
        about=["hooded woman", "Kristin's watch"],
        prose="Kristin presses her watch into the hooded woman's hand.",
    )

    assert "slams his palm" in result.published
    assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"
    assert state.current_scene_id == "2A"


def test_handoff_texts_show_no_recognition() -> None:
    texts = (
        story_text("claim:k_sl_1c_c_reach_her.text", package=PACKAGE),
        story_text("claim:k_sl_1c_c_reach_her.text_when[0].text", package=PACKAGE),
        story_text("claim:k_sl_1c_i_r1.text", package=PACKAGE),
    )
    forbidden = ("tips toward", "knows someone", "squeeze", "hood turns toward", "sees $player")
    for text in texts:
        assert not any(phrase in text.casefold() for phrase in forbidden)


def test_number_check_then_handoff_still_works() -> None:
    state = _state()
    _watch(state, 1)
    _watch(state, 2)
    world = world_for(state.package, state.facts)
    assert world.reveal("coded_clue").ok
    assert world.place("coded_clue", "player").ok
    _play(
        state,
        "Compare the number on the blanket with the last line of Michelle's sequence.",
        3,
        earn_when="compares the number",
        about=["blanket stencils", "coded clue"],
        prose="Kristin compares the blanket number with the last line of Michelle's sequence.",
    )
    result = _play(
        state,
        "Give the hooded woman my watch.",
        4,
        earn_when="crosses to the hooded woman",
        about=["hooded woman", "Kristin's watch"],
        prose="Kristin presses her watch into the hooded woman's hand.",
    )

    assert result.records[-1].refusals == []
    assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"
    assert state.current_scene_id == "2A"


def test_brandon_lines_never_name_the_friend() -> None:
    texts = (
        _arrival_text(),
        story_text("beat:crossing_signal_1c.say[0].text", package=PACKAGE),
        story_text("beat:ramp_closing_1c.say[0].text", package=PACKAGE),
        story_text("claim:k_sl_1c_c_reach_her.text", package=PACKAGE),
        story_text("claim:k_sl_1c_c_reach_her.text_when[0].text", package=PACKAGE),
        story_text("claim:k_sl_1c_i_r1.text", package=PACKAGE),
    )
    for text in texts:
        assert "Michelle" not in text
        assert "$friend" not in text


def test_watching_the_ramp_twice_still_gets_the_turn_two_arrival() -> None:
    state = _state()
    engine = RuntimeEngine(state, _provider)

    engine.turn("Watch the ramp.")
    result = engine.turn("Watch the ramp.")

    assert _arrival_text() in {segment.text for segment in result.segments}


def test_loading_docks_inspection_prevents_the_automatic_arrival() -> None:
    state = _state()
    calls = 0

    def provider(command: str) -> dict[str, object]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return _claim_provider("k_sl_1c_a_r1", command)
        if calls == 2:
            return _claim_provider("k_sl_1c_b_r1", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    engine.turn("Inspect signs of activity at the loading docks.")
    result = engine.turn("Watch the loading docks.")

    assert "facility_proof" in _facts(state)
    assert _arrival_text() not in {segment.text for segment in result.segments}


def test_inspection_then_waiting_sees_arrival_on_turn_two() -> None:
    state = _state()

    def provider(command: str) -> dict[str, object]:
        if command == "Inspect signs of activity at the loading docks.":
            return _claim_provider("k_sl_1c_a_r1", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    engine.turn("Inspect signs of activity at the loading docks.")
    turn_two = engine.turn("Watch the loading docks.")

    assert _arrival_text() in {segment.text for segment in turn_two.segments}


def test_reaching_at_turn_five_beats_the_door_and_reaching_after_door_is_rejected() -> None:
    state = _state()

    def provider(command: str) -> dict[str, object]:
        if "hooded woman" in command.casefold():
            return _claim_provider("k_sl_1c_c_reach_her", command)
        return _provider(command)

    engine = RuntimeEngine(state, provider)
    for _ in range(4):
        engine.turn("Watch the ramp.")
    reached = engine.turn("Reach the hooded woman and give her my watch.")

    reached_text = " ".join(segment.text for segment in reached.segments)
    assert "That chance is gone." not in reached_text
    assert state.current_scene_id == "2A"

    state = _state()
    engine = RuntimeEngine(state, _provider)
    for _ in range(5):
        engine.turn("Watch the ramp.")

    with pytest.raises(Exception, match="not eligible"):
        RuntimeEngine(state, lambda command: _claim_provider("k_sl_1c_c_reach_her", command)).turn(
            "Reach the hooded woman and give her my watch."
        )


def test_hooded_woman_reach_is_accepted_from_a_real_model_reply() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)

    def play(line: str, line_index: int):
        def model(request):
            if request.kind == "review":
                return _review_reply(discovery=True)
            if line_index == 3:
                opportunities = request.payload.get("OPPORTUNITIES") or request.payload.get("opportunities") or []
                discovery = next(
                    opportunity["handle"]
                    for opportunity in opportunities
                    if "hooded woman" in opportunity.get("earn_when", "").casefold()
                )
                return _reply(
                    prose="Kristin crosses to the hooded woman and presses her watch into the woman's hand.",
                    about=["hooded woman", "Kristin's watch"],
                    relocates=["Kristin's watch"],
                    changes=[{"op": "place", "thing": "Kristin's watch", "to": "hooded woman", "by": "Kristin"}],
                    discovery=discovery,
                )
            return _reply(prose="Kristin waits.")

        return run_draft_line(state, line, model, line_index=line_index)

    play("Watch the ramp.", 1)
    play("Watch the ramp.", 2)
    result = play("Give the hooded woman my watch.", 3)

    record = result.records[-1]
    assert record.refusals == []
    assert record.stop is None
    assert state.current_scene_id == "2A"
    assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"


def test_van_sighting_puts_player_and_brandon_behind_the_pallets() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)

    _watch(state, 1)
    _watch(state, 2)

    world = world_for(state.package, state.facts)
    assert world.parent("player") == "loading_docks"
    assert world.parent("theorist") == "loading_docks"
    assert world.can_reach("player", "hooded_woman").ok


def test_watch_handoff_lands_when_the_reply_omits_the_change() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)

    _watch(state, 1)
    _watch(state, 2)
    result = _play(
        state,
        "Give the hooded woman my watch.",
        3,
        earn_when="hooded woman",
        about=["hooded woman", "Kristin's watch"],
        prose="Kristin reaches the hooded woman and presses her watch into the woman's hand.",
    )

    assert result.records[-1].refusals == []
    assert world_for(state.package, state.facts).parent("player_watch") == "hooded_woman"
    assert state.current_scene_id == "2A"


def test_late_handoff_is_out_of_reach() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)

    for line_index in range(1, 6):
        _watch(state, line_index)
    changes = [{"op": "place", "thing": "Kristin's watch", "to": "dock ramp", "by": "Kristin"}]
    result = _play(
        state,
        "Give the hooded woman my watch.",
        6,
        changes=changes,
        about=["hooded woman", "Kristin's watch"],
        relocates=["Kristin's watch"],
        prose="Kristin presses her watch toward the hooded woman.",
    )

    assert any(refusal.code == "out_of_reach" for refusal in result.records[-1].refusals)
    world = world_for(state.package, state.facts)
    assert world.parent("hooded_woman") == "holding_block"
    assert not world.can_reach("player", "hooded_woman").ok
    assert world.parent("player_watch") == "player"
    assert state.current_scene_id == "1C"

    _play(
        state,
        "Go down the ramp.",
        7,
        changes=[{"op": "place", "thing": "Kristin", "to": "service level", "by": "Kristin"}],
        about=["Kristin", "service level"],
        relocates=["Kristin"],
        prose="Kristin goes down the ramp to the service level.",
    )
    result = _play(
        state,
        "Give the hooded woman my watch.",
        8,
        changes=changes,
        about=["hooded woman", "Kristin's watch"],
        relocates=["Kristin's watch"],
        prose="Kristin presses her watch toward the hooded woman.",
    )

    assert any(refusal.code == "out_of_reach" for refusal in result.records[-1].refusals)
    assert world_for(state.package, state.facts).parent("player_watch") == "player"
    assert state.current_scene_id == "1C"


def test_hooded_woman_is_absent_before_the_van() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)
    result = _play(
        state,
        "Give the hooded woman my watch.",
        1,
        changes=[{"op": "place", "thing": "Kristin's watch", "to": "hooded woman", "by": "Kristin"}],
        about=["hooded woman", "Kristin's watch"],
        relocates=["Kristin's watch"],
        prose="Kristin reaches for the hooded woman.",
    )

    assert any(refusal.code == "name_not_available" for refusal in result.records[-1].refusals)
    assert world_for(state.package, state.facts).parent("player_watch") == "player"
    assert state.current_scene_id == "1C"


def test_route_from_the_pallets_is_not_refused() -> None:
    root = Path("data/stories/continuity-initiative")
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(root, "1C"), root)
    _watch(state, 1)
    _watch(state, 2)
    result = _play(
        state,
        "Ask Brandon about the transfer route.",
        3,
        earn_when="transfer route",
        changes=[{"op": "place", "thing": "transit token", "to": "service entrance", "by": "Brandon"}],
        about=["Brandon", "service entrance", "transit token"],
        relocates=["transit token"],
        prose="Brandon opens the service entrance with the transit token.",
    )

    assert result.records[-1].refusals == []
    assert state.current_scene_id == "2A"
