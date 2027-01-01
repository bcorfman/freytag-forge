"""Once the gate escape has happened, 1B stops saying the pursuit is still on."""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _turn_four_text(facts: tuple[str, ...]) -> str:
    state, engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=3)
    state.fired_event_ids.update({"statement_at_park_1b", "statement_fades_1b", "stranger_glances_1b"})
    result = engine.turn("Wait.")
    return " ".join(segment.text for segment in result.segments)


def test_the_pursuit_line_prints_while_the_pursuit_is_on() -> None:
    assert "The pursuit is not over." in _turn_four_text(())


def test_the_pursuit_line_stays_quiet_after_the_gate_escape() -> None:
    assert "pursuit is not over" not in _turn_four_text(("park_pursuit_resolved",))


# --- The gate holds until the bench is searched, then the escape ends the scene on its own turn. ---

from storygame.runtime.draft_fake_model import FakeModel  # noqa: E402
from storygame.runtime.draft_turn import run_draft_line  # noqa: E402
from storygame.runtime.facts import Fact  # noqa: E402
from tests.test_draft_turn import reply  # noqa: E402

EARLIER_BEATS = {
    "statement_at_park_1b": 1,
    "statement_fades_1b": 2,
    "stranger_glances_1b": 3,
    "pursuit_1b": 4,
    "stranger_mouths_hint_1b": 5,
    "stranger_takes_over_1b": 7,
}
LATER_ONLY: set[str] = set()
IGNORED = reply(sw("$player.first glances around and moves on."), attempt={"about": [], "relocates": []})
NAMED = ("theorist_identified", "missing_may_be_alive")
GATE_CODE = sw("Ask $theorist.first for the gate code.")
FOLLOW = sw("Follow $theorist.first.")


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _play(command: str, facts: tuple[str, ...], turn: int, storylet: str):
    state, engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=turn)
    state.active_event_ids.add(storylet)
    if "gate_held_for_bench_1b" in facts:
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_1b_i_r1", value="true"))
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    return state, engine, result


def _wait_text(facts: tuple[str, ...], turn: int) -> str:
    state, engine = scene_engine(PACKAGE, "1B", true_facts=facts, turn_index=turn)
    state.fired_event_ids.update(
        event for event, at_turn in EARLIER_BEATS.items() if at_turn <= turn and event not in LATER_ONLY
    )
    result = engine.turn("Wait.")
    return " ".join(segment.text for segment in result.segments)


def test_the_gate_holds_until_the_bench_is_searched() -> None:
    state, _engine, result = _play(GATE_CODE, NAMED, 5, "SL-1B-I")

    assert "Not yet." in result.published
    assert _has(state, "gate_held_for_bench_1b")
    assert not _has(state, "park_pursuit_resolved")
    assert not _has(state, "bench_clues_recovered")


def test_following_him_to_the_gate_is_held_the_same_way() -> None:
    state, _engine, result = _play(FOLLOW, NAMED, 5, "SL-1B-I")

    assert "Not yet." in result.published
    assert not _has(state, "park_pursuit_resolved")


def test_the_bench_find_after_the_hold_ends_on_going() -> None:
    state, _engine, result = _play("Search under the bench.", (*NAMED, "gate_held_for_bench_1b"), 6, "SL-1B-D")

    assert _has(state, "bench_clues_recovered")
    assert "Now we go," in result.published


def test_the_bench_find_without_a_hold_does_not_say_go() -> None:
    _state, _engine, result = _play("Search under the bench.", NAMED, 6, "SL-1B-D")

    assert "Now we go" not in result.published


@pytest.mark.parametrize("command", [GATE_CODE, FOLLOW])
def test_after_the_bench_the_gate_opens_and_the_scene_ends_that_turn(command: str) -> None:
    state, _engine, result = _play(command, (*NAMED, "bench_clues_recovered", "gate_held_for_bench_1b"), 6, "SL-1B-C")

    assert "Not yet." not in result.published
    assert _has(state, "park_pursuit_resolved")
    assert state.current_scene_id == "1C"


def test_a_player_who_waits_after_the_hold_is_hurried_not_scolded() -> None:
    text = _wait_text((*NAMED, "gate_held_for_bench_1b"), 6)

    assert "When I say not yet, I mean hurry." in text
    assert "You walked right past it" not in text


def test_the_unprompted_takeover_stays_as_it_was() -> None:
    text = _wait_text((), 6)

    assert "You walked right past it" in text or "Boots pound up the service path" in text
    assert "only way out of the park" not in text


def test_the_lockdown_line_stays_quiet_after_the_escape() -> None:
    assert "only way out of the park" not in _wait_text(("park_pursuit_resolved",), 7)
    assert "only way out of the park" in _wait_text((), 7)


def test_a_player_who_never_held_the_gate_also_leaves_on_the_gate_turn() -> None:
    state, _engine, _result = _play(GATE_CODE, (*NAMED, "bench_clues_recovered"), 2, "SL-1B-C")

    assert state.current_scene_id == "1C"


def test_the_gate_hold_does_not_spend_the_storylet_that_opens_the_gate() -> None:
    from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE, explain_reveal

    state, _engine = scene_engine(PACKAGE, "1B", true_facts=(*NAMED, "bench_clues_recovered"), turn_index=7)
    index = PACKAGE.knowledge_indexes.by_id
    hold_claim = "k_sl_1b_i_r1" if "k_sl_1b_i_r1" in index else "k_sl_1b_c_r3"
    hold_storylet = index[hold_claim].source.storylet_id
    state.fired_event_ids.add(hold_storylet)
    state.active_event_ids.update({"SL-1B-C", hold_storylet})

    for claim in ("k_sl_1b_c_r1", "k_sl_1b_c_r2"):
        assert explain_reveal(state, PLAYER_AUDIENCE, index[claim]).eligible, claim
