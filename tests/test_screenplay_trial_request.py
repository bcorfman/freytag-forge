from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

import storygame.runtime.draft_request as draft_request
from storygame.runtime.draft_history import append_records, records_from_log
from storygame.runtime.draft_screenplay import (
    BRIEFING_LINES,
    SCREENPLAY_FORM,
    ShownCandidate,
    blocked_terms_for_scene,
    contains_blocked,
    screenplay_form,
    shown_beat_texts,
)
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_cues import _final_reply, _prepare
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")
COMMAND = "Give the hooded woman my watch."


def _request(turns: int, lines: list[str] | None = None):
    group = {
        "id": "t",
        "cue": "nudge_follow",
        "story": "continuity-initiative",
        "scene": "1C",
        "prelude": ["Watch the ramp."] * turns,
        "expect_lines": [],
        "samples": 1,
        "commands": [{"id": "c", "text": COMMAND}],
    }
    failures: list[dict] = []
    state = _prepare(group, failures)
    assert state is not None and not failures
    captured: list[dict] = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, group)

    if lines is None:
        run_draft_line(copy.deepcopy(state), COMMAND, model)
    else:
        with screenplay_form(lines):
            run_draft_line(copy.deepcopy(state), COMMAND, model)
    return captured[-1], render_draft(captured[-1])


def test_switch_off_leaves_the_request_unchanged():
    off, rendered = _request(2)
    reset, reset_rendered = _request(2)
    assert not {"standing_facts", "already_shown", "not_known_yet"} & off.keys()
    assert rendered == reset_rendered and off == reset
    with pytest.raises(RuntimeError), screenplay_form([]):
        raise RuntimeError("test")
    assert SCREENPLAY_FORM.get() is None


def test_screenplay_form_values_are_frozen_and_nested_forms_restore():
    with screenplay_form(["outer"]):
        assert SCREENPLAY_FORM.get().not_known_yet == ("outer",)
        with screenplay_form(["inner"]):
            assert SCREENPLAY_FORM.get().not_known_yet == ("inner",)
            with pytest.raises(FrozenInstanceError):
                SCREENPLAY_FORM.get().not_known_yet = ("changed",)
        assert SCREENPLAY_FORM.get().not_known_yet == ("outer",)
    with pytest.raises(FrozenInstanceError):
        ShownCandidate("shown", None).text = "changed"


def test_screenplay_request_is_todays_request_plus_only_the_new_lines():
    off, (system_a, _user_a) = _request(2)
    on, (system_b, user_b) = _request(2, ["The number under the hooded woman's hood."])
    brief = [
        line
        for key in ("standing_facts", "already_shown", "not_known_yet")
        for line in BRIEFING_LINES[key]
        if key in on
    ]
    assert [line for line in system_b.splitlines() if line not in brief] == system_a.splitlines()
    assert "STANDING FACTS:" in user_b
    assert on["not_known_yet"] == ["The number under the hooded woman's hood."]

    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1C")
    van = story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE)
    assert on["standing_facts"][0] == frame.situation
    assert on["already_shown"] == [van]
    assert user_b.index("STANDING FACTS:") < user_b.index("ALREADY SHOWN:") < user_b.index("NOT KNOWN YET:")


def test_briefing_lines_are_sent_only_with_their_list():
    payload, (system, _user) = _request(0, ["unclear"])
    assert "already_shown" not in payload
    assert all(line in system for line in (*BRIEFING_LINES["standing_facts"], *BRIEFING_LINES["not_known_yet"]))
    empty, (empty_system, _) = _request(0, [])
    assert "not_known_yet" not in empty and not any(line in empty_system for line in BRIEFING_LINES["not_known_yet"])


def test_screenplay_request_fits_the_limit_and_trims_nothing_extra():
    import json

    from storygame.runtime.draft_request import REQUEST_LIMIT_BYTES

    for turns in (0, 2, 4):
        payload, _ = _request(turns, ["The number under the hooded woman's hood."])
        assert len(json.dumps(payload)) <= REQUEST_LIMIT_BYTES


def test_screenplay_lines_never_carry_a_blocked_term():
    blocked = blocked_terms_for_scene(PACKAGE, "1C")
    assert "numbers run in order" in blocked and "c-118-07" in blocked
    assert contains_blocked("Whether the blanket numbers run in order.", blocked) == "numbers run in order"
    assert contains_blocked("The number under the hooded woman's hood.", blocked) is None
    with pytest.raises(ValueError, match="numbers run in order"):
        _request(0, ["Whether the blanket numbers run in order."])
    with pytest.raises(ValueError, match="c-118-07"):
        _request(0, ["The standing sign says C-118-07."])
    assert (
        shown_beat_texts(
            [ShownCandidate("It reads C-118-07.", None)],
            ["She looks. It reads C-118-07."],
            blocked=blocked,
            listed_claim_ids=(),
        )
        == []
    )


def test_already_shown_follows_the_known_line_rest_rule():
    candidates = [
        ShownCandidate("TWO", "k1"),
        ShownCandidate("FIVE", None),
        ShownCandidate("TWO. three", None),
        ShownCandidate("seven", None),
    ]
    assert shown_beat_texts(
        candidates, ["one. TWO. three.", "four FIVE"], blocked=frozenset(), listed_claim_ids={"k1"}
    ) == ["TWO. three", "FIVE"]
    assert shown_beat_texts([ShownCandidate("TWO", "k2")], ["TWO"], blocked=frozenset(), listed_claim_ids={"k1"}) == []
    assert shown_beat_texts([ShownCandidate("TWO", "k1")], ["TWO"], blocked=frozenset(), listed_claim_ids={"k1"}) == [
        "TWO"
    ]
    assert shown_beat_texts(
        [ShownCandidate("same", None), ShownCandidate("same", None)],
        ["same"],
        blocked=frozenset(),
        listed_claim_ids=(),
    ) == ["same"]


def test_render_draft_rejects_non_string_screenplay_items():
    payload, _rendered = _request(0, ["not known"])
    for key in ("standing_facts", "already_shown", "not_known_yet"):
        invalid = copy.deepcopy(payload)
        invalid[key] = "not a list"
        with pytest.raises(ValueError, match=f"{key} must be a list of strings"):
            render_draft(invalid)
        invalid[key] = ["valid", 3]
        with pytest.raises(ValueError, match=f"{key} must be a list of strings"):
            render_draft(invalid)


def test_screenplay_request_carries_no_beat_text_before_it_is_shown():
    events = [
        story_text(f"beat:{event}.say[0].text", package=PACKAGE)
        for event in ("van_arrives_1c", "crossing_signal_1c", "ramp_closing_1c", "transfer_window_1c")
    ]
    for turns in (1, 2, 4):
        _payload, (_system, user) = _request(turns, ["not known"])
        assert all(text not in user for text in events[max(0, turns - 1) :])

    for turns, expected in (
        (1, []),
        (2, [events[0]]),
        (4, [events[0], events[1], events[2]]),
    ):
        payload, (_system, user) = _request(turns, ["not known"])
        assert payload.get("already_shown", []) == expected
        assert events[3] not in user


def test_shown_beats_require_the_current_scene_and_committed_record():
    candidates = [ShownCandidate("shown", None), ShownCandidate("claim", "k1")]
    assert shown_beat_texts(candidates, ["shown"], blocked=frozenset(), listed_claim_ids={"k1"}) == ["shown"]
    assert shown_beat_texts(candidates, ["claim"], blocked=frozenset(), listed_claim_ids={"k1"}) == ["claim"]
    assert shown_beat_texts(candidates, ["shown", "claim"], blocked=frozenset(), listed_claim_ids=()) == ["shown"]


def test_standing_facts_come_from_the_world_turn_by_turn():
    zero, _ = _request(0, ["not known"])
    two, _ = _request(2, ["not known"])
    assert len(zero["standing_facts"]) == 1
    assert two["standing_facts"][1:] == [
        "hooded woman: at the top of the dock ramp, right behind the stumbling captive.",
        "Kristin: crouched behind the water pallets.",
    ]


def test_blocked_line_errors_name_their_kind(monkeypatch):
    with pytest.raises(ValueError) as not_known_error:
        _request(2, ["Whether the blanket numbers run in order."])
    assert str(not_known_error.value) == "not known yet line contains a blocked term: 'numbers run in order'"

    monkeypatch.setattr(draft_request, "blocked_terms_for_scene", lambda _package, _scene: frozenset({"water pallets"}))
    with pytest.raises(ValueError) as standing_error:
        _request(2, [])
    assert str(standing_error.value) == "standing fact contains a blocked term: 'water pallets'"


def test_shown_candidates_are_this_scenes_fired_events_and_listed_claims(monkeypatch):
    group = {
        "id": "t",
        "cue": "nudge_follow",
        "story": "continuity-initiative",
        "scene": "1C",
        "prelude": ["Watch the ramp."] * 2,
        "expect_lines": [],
        "samples": 1,
        "commands": [{"id": "c", "text": COMMAND}],
    }
    failures: list[dict] = []
    state = _prepare(group, failures)
    assert state is not None and not failures
    assert any(
        event.scene_id != "1C" and event.id in state.fired_event_ids and event.realizations
        for event in PACKAGE.pacing.events
    )
    assert any(
        event.scene_id == "1C" and event.id not in state.fired_event_ids and event.realizations
        for event in PACKAGE.pacing.events
    )

    captured: dict = {}
    real_shown_beat_texts = draft_request.shown_beat_texts

    def spy(candidates, record_texts, **kwargs):
        captured["candidates"] = list(candidates)
        captured["record_texts"] = list(record_texts)
        captured["kwargs"] = kwargs
        return real_shown_beat_texts(candidates, record_texts, **kwargs)

    monkeypatch.setattr(draft_request, "shown_beat_texts", spy)

    def model(request):
        return _final_reply(request, group)

    with screenplay_form([]):
        run_draft_line(copy.deepcopy(state), COMMAND, model)

    one_c_events = [event for event in PACKAGE.pacing.events if event.scene_id == "1C"]
    expected_event_texts = [
        realization.text
        for event in one_c_events
        if event.id in state.fired_event_ids
        for realization in event.realizations
    ]
    assert [
        candidate.text for candidate in captured["candidates"] if candidate.claim_id is None
    ] == expected_event_texts
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == "k_sl_1c_b_r1")
    assert ShownCandidate(claim.delivery_text, "k_sl_1c_b_r1") in captured["candidates"]
    listed_claim_ids = set(captured["kwargs"]["listed_claim_ids"])
    assert all(
        candidate.claim_id in listed_claim_ids for candidate in captured["candidates"] if candidate.claim_id is not None
    )


def test_shown_records_are_this_scenes_committed_records(monkeypatch):
    group = {
        "id": "t",
        "cue": "nudge_follow",
        "story": "continuity-initiative",
        "scene": "1C",
        "prelude": ["Watch the ramp."] * 2,
        "expect_lines": [],
        "samples": 1,
        "commands": [{"id": "c", "text": COMMAND}],
    }
    failures: list[dict] = []
    state = _prepare(group, failures)
    assert state is not None and not failures
    last_record = records_from_log(state.draft_log)[-1]
    state.draft_log = append_records(
        state.draft_log,
        [
            last_record.model_copy(update={"scene": "1B", "text": "Other scene text."}),
            last_record.model_copy(
                update={
                    "outcome": "noncommitted",
                    "stop": "clarification",
                    "turn_after": last_record.turn_before,
                    "text": "Not committed text.",
                }
            ),
        ],
    )

    captured: dict = {}
    real_shown_beat_texts = draft_request.shown_beat_texts

    def spy(candidates, record_texts, **kwargs):
        captured["record_texts"] = list(record_texts)
        return real_shown_beat_texts(candidates, record_texts, **kwargs)

    monkeypatch.setattr(draft_request, "shown_beat_texts", spy)

    def model(request):
        return _final_reply(request, group)

    with screenplay_form([]):
        run_draft_line(copy.deepcopy(state), COMMAND, model)

    van = story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE)
    assert "Other scene text." not in captured["record_texts"]
    assert "Not committed text." not in captured["record_texts"]
    assert any(van in text for text in captured["record_texts"])


def test_screenplay_blocks_render_in_place_and_validate():
    payload, _rendered = _request(2, [])
    payload.update({"standing_facts": ["s1"], "already_shown": ["a1"], "not_known_yet": ["n1"]})
    _system, user = render_draft(payload)
    assert user.count("STANDING FACTS:") == 1
    assert user.count("ALREADY SHOWN:") == 1
    assert user.count("NOT KNOWN YET:") == 1
    assert user.index("STANDING FACTS:") < user.index("- Known:")
    assert user.index("ALREADY SHOWN:") > user.rindex("- Known:")
    assert user.split("ALREADY SHOWN:\n", 1)[1].startswith("- a1\nNOT KNOWN YET:\n- n1")

    for key in ("standing_facts", "already_shown", "not_known_yet"):
        invalid = copy.deepcopy(payload)
        invalid[key] = ["x", 3]
        with pytest.raises(ValueError) as error:
            render_draft(invalid)
        assert str(error.value) == f"{key} must be a list of strings"
