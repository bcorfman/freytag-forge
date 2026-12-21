from __future__ import annotations

import json
from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_threads import (
    _new_thread,
    apply_thread_effects,
    pending_closing_cue,
    with_closing_line,
)
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.world_model import world_for
from tests.story_words import sw, sw_data
from tests.test_draft_turn import state_for

ROOT = Path(__file__).parents[1]
CASES = sw_data(json.loads((ROOT / "tests/fixtures/draft_turn/cases.json").read_text()))
T02 = next(case for case in CASES if case["id"] == "T02")
T08 = next(case for case in CASES if case["id"] == "T08")
T02["calls"][0]["reply"]["attempt"]["makes"] = ["paper boat"]
DEFAULT_REPLY = sw("$player.first examines the paper boat.")


def _quiet_choose(monkeypatch):
    import storygame.runtime.draft_cue_wiring as wiring

    original = wiring.choose_cue

    def choose(records, **kwargs):
        kwargs.update(beat_now=False, beat_next=False, nudge_now=False)
        return original(records, **kwargs)

    monkeypatch.setattr(wiring, "choose_cue", choose)


def _reply(text=DEFAULT_REPLY):
    return {
        "prose": text,
        "attempt": {"about": ["paper boat"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def _open_and_pursue(state, monkeypatch, pursuits=2):
    _quiet_choose(monkeypatch)
    first_model = FakeModel(T02["calls"])
    first = run_draft_line(state, T02["line"], first_model, line_index=1)
    earlier = first.records
    for line_index in range(2, pursuits + 2):
        model = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])
        result = run_draft_line(
            state,
            "Examine the paper boat.",
            model,
            earlier=earlier,
            line_index=line_index,
        )
        earlier = (*earlier, *result.records)
    return earlier


def _open_promise(state, monkeypatch):
    _quiet_choose(monkeypatch)
    fake = FakeModel(T08["calls"])
    result = run_draft_line(state, T08["line"], fake, line_index=1)
    event = next(event for event in result.records[0].thread_events if event.promiser)
    return result.records, event.deadline_turn


def test_a_promise_about_a_plain_thing_starts_one_thread(monkeypatch):
    state = state_for()
    _quiet_choose(monkeypatch)
    first = run_draft_line(state, T02["line"], FakeModel(T02["calls"]), line_index=1)
    paper_boat = next(addition.id for addition in first.records[0].additions if addition.role == "scenery")
    record = first.records[0].model_validate(
        {
            **first.records[0].model_dump(mode="python"),
            "line_index": 2,
            "command": "Promise to keep the paper boat safe.",
            "turn_before": 1,
            "turn_after": 2,
            "about_ids": [paper_boat],
            "commitments": [{"kind": "promise", "by": "player", "to": "player", "about": [paper_boat]}],
            "thread_events": [],
        }
    )
    result = apply_thread_effects(state, record)

    assert [event.event for event in result.thread_events] == ["opened"]


def _closing_cued(result):
    return any(cue.kind == "closing" for record in result.records for cue in record.cues)


def _settle_sentence_sent(fake, index=-1):
    return any("settle it now" in line for line in fake.log[index]["payload"]["instructions"])


def test_closing_cue_is_not_sent_to_the_model(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first sets the paper boat down."))}])

    result = run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert not _settle_sentence_sent(fake)
    assert result.records[-1].cues[-1].model_dump() == {
        "kind": "closing",
        "thread_id": "t1",
        "entity_id": "n_paper_boat_1",
        "opportunity_id": None,
    }


def test_an_expired_promise_is_cued(monkeypatch):
    state = state_for()
    earlier, deadline = _open_promise(state, monkeypatch)
    promise = next(event for record in earlier for event in record.thread_events if event.promiser)
    for fact in state.facts.matching("thread_thing", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_thing", subject=promise.thread_id, value="manuscript_pages"))
    for fact in state.facts.matching("thread_target", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_target", subject=promise.thread_id, value="manuscript_pages"))
    assert world_for(state.package, state.facts).move(promise.promiser, "kitchen", by="player").ok
    state.turn_index = deadline - 2
    before = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    before_result = run_draft_line(state, "Wait.", before, earlier=earlier, line_index=2)
    assert not _closing_cued(before_result)

    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits again."))}])

    deadline_result = run_draft_line(state, "Wait.", fake, earlier=(*earlier, *before_result.records), line_index=3)

    assert not _settle_sentence_sent(fake)
    assert deadline_result.records[-1].cues[-1].model_dump() == {
        "kind": "closing",
        "thread_id": promise.thread_id,
        "entity_id": "manuscript_pages",
        "opportunity_id": None,
    }


def test_out_of_view_sends_no_cue(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    thing = earlier[-1].thread_events[-1].thing
    world = world_for(state.package, state.facts)
    assert world.move(thing, "outside_house", by="player").ok
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    result = run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert not _closing_cued(result)


def test_the_least_recently_sent_goes_first(monkeypatch):
    state = state_for()
    state.fired_event_ids.update(event.id for event in state.package.pacing.events if event.scene_id == "1A")
    earlier = _open_and_pursue(state, monkeypatch)
    first = earlier[-1].model_validate(
        {
            **earlier[-1].model_dump(mode="python"),
            "cues": [{"kind": "closing", "thread_id": "t1", "entity_id": "n_paper_boat_1"}],
        }
    )
    earlier = (*earlier, first)
    for line_index in range(5, 8):
        quiet = run_draft_line(
            state,
            "Wait.",
            FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}]),
            earlier=earlier,
            line_index=line_index,
        )
        earlier = (*earlier, *quiet.records)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    result = run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=8)

    assert _closing_cued(result)


def test_only_the_last_piece_carries_it(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first examines the paper boat."))},
            {"kind": "draft", "piece": 2, "reply": _reply(sw("$player.first examines the paper boat."))},
        ]
    )

    result = run_draft_line(
        state, "Examine the paper boat and examine the paper boat.", fake, earlier=earlier, line_index=4
    )

    assert [any(cue.kind == "closing" for cue in record.cues) for record in result.records] == [False, True]


def test_off_route_drops_goal_cues(monkeypatch):
    state = state_for()
    earlier, deadline = _open_promise(state, monkeypatch)
    promise = next(event for record in earlier for event in record.thread_events if event.promiser)
    for fact in state.facts.matching("thread_thing", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_thing", subject=promise.thread_id, value="manuscript_pages"))
    for fact in state.facts.matching("thread_target", promise.thread_id):
        state.facts.retract_fact(fact)
    state.facts.assert_fact(Fact(predicate="thread_target", subject=promise.thread_id, value="manuscript_pages"))
    assert world_for(state.package, state.facts).move(promise.promiser, "kitchen", by="player").ok
    state.turn_index = deadline - 1
    state.facts.assert_fact(Fact(predicate="off_route", subject="story", value="true"))
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first waits."))}])

    result = run_draft_line(state, "Wait.", fake, earlier=earlier, line_index=4)

    assert _closing_cued(result)


def test_closing_is_held_when_the_turn_can_earn_a_reveal_about_the_thing(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    thing = earlier[-1].thread_events[-1].thing

    assert pending_closing_cue(state, earlier)["entity_id"] == thing
    assert pending_closing_cue(state, earlier, revealable={thing}) is None
    assert pending_closing_cue(state, earlier, revealable={"some_other_thing"})["entity_id"] == thing


def test_promise_thread_remembers_who_it_was_made_to(monkeypatch):
    state = state_for()
    earlier, _deadline = _open_promise(state, monkeypatch)
    promise = next(event for record in earlier for event in record.thread_events if event.promiser)

    assert state.facts.matching("thread_promisee", promise.thread_id)[0].value == "player"


def _closed_empty(state, record, thread):
    event = {"thread_id": thread["id"], "event": "closed_empty", "thing": thread["thing"]}
    return record.model_validate(
        {**record.model_dump(mode="python"), "thread_events": [event], "text": "The page is blank."}
    )


def _promise_to(state, promisee):
    return _new_thread(
        state, "promise", "manuscript_pages", "manuscript_pages", "friend", 9, "I will keep it.", promisee
    )


def test_empty_promise_thread_ends_with_the_promisees_line(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    thread = _promise_to(state, "theorist")
    assert world_for(state.package, state.facts).move("theorist", "kitchen", by="player").ok

    record = with_closing_line(state, _closed_empty(state, earlier[-1], thread))

    assert record.text == "The page is blank.\n\n" + sw(
        '$theorist looks at what $player is holding. "Looking at it again will not change it. '
        'Keep it the way you said you would."'
    )


def test_empty_thread_ends_with_the_narrator_line(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    plain = _new_thread(state, "lead", "manuscript_pages", "goal", None, None)
    absent = _promise_to(state, "theorist")

    assert with_closing_line(state, _closed_empty(state, earlier[-1], plain)).text == (
        "The page is blank.\n\nLooking again turns up nothing new."
    )
    assert with_closing_line(state, _closed_empty(state, earlier[-1], absent)).text == (
        "The page is blank.\n\nLooking again turns up nothing new. The promise still stands."
    )


def test_paid_off_thread_appends_no_closing_line(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    thread = _promise_to(state, "theorist")
    paid = _closed_empty(state, earlier[-1], thread)
    paid = paid.model_validate(
        {
            **paid.model_dump(mode="python"),
            "thread_events": [{"thread_id": thread["id"], "event": "paid_off", "thing": thread["thing"]}],
        }
    )

    assert with_closing_line(state, paid).text == "The page is blank."


def test_kept_promise_lines_are_authored_for_the_theorist_and_friend():
    npcs = {npc.id: npc for npc in state_for().package.world.npcs}

    assert npcs["theorist"].kept_promise_line == sw(
        '$theorist looks at what $player is holding. "Looking at it again will not change it. '
        'Keep it the way you said you would."'
    )
    assert npcs["friend"].kept_promise_line == sw(
        "$friend puts a hand on $player's arm. \"There is nothing more to find in it. "
        'You told me what you would do with it."'
    )
    assert npcs["player"].kept_promise_line is None


def test_a_pursued_thread_is_closed_with_a_written_line_in_a_full_turn(monkeypatch):
    state = state_for()
    earlier = _open_and_pursue(state, monkeypatch)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(sw("$player.first sets the paper boat down."))}])

    result = run_draft_line(state, "Examine the paper boat.", fake, earlier=earlier, line_index=4)

    assert [event.event for event in result.records[-1].thread_events] == ["closing_cue_sent", "closed_empty"]
    assert result.published.endswith("\n\nLooking again turns up nothing new.")
    assert result.records[-1].text == result.published
