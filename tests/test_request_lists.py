from __future__ import annotations

import copy
from pathlib import Path

import pytest

import storygame.runtime.draft_request as draft_request
from storygame.runtime.draft_history import append_records, records_from_log
from storygame.runtime.draft_screenplay import (
    BRIEFING_LINES,
    ShownCandidate,
    blocked_terms_for_scene,
    contains_blocked,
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


def test_every_briefing_line_has_a_job():
    assert all(
        isinstance(line, str) and line and "\n" not in line for lines in BRIEFING_LINES.values() for line in lines
    )
    assert len(BRIEFING_LINES["not_known_yet_opportunity"]) == 1
    assert "discovery field" in BRIEFING_LINES["not_known_yet_opportunity"][0]
    assert len(BRIEFING_LINES["not_known_yet"]) == 2
    assert all("discovery field" not in line for line in BRIEFING_LINES["not_known_yet"])


def _request(turns: int, lines: list[str] | None = None, after_prepare=None):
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
    if after_prepare is not None:
        after_prepare(state)
    captured: list[dict] = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, group)

    run_draft_line(copy.deepcopy(state), COMMAND, model)
    return captured[-1], render_draft(captured[-1])


def test_a_scene_with_nothing_to_list_sends_neither_list(monkeypatch):
    monkeypatch.setattr(draft_request, "_just_shown", lambda *_args: [])
    payload, (system, _user) = _request(0)
    assert "already_shown" not in payload
    assert not any(line in system for line in BRIEFING_LINES["already_shown"])


def test_request_carries_standing_facts_and_already_shown():
    off, (system_a, _user_a) = _request(2)
    on, (system_b, user_b) = _request(2, ["The number under the hooded woman's hood."])
    assert off == on
    assert system_a == system_b
    assert "STANDING FACTS:" in user_b

    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1C")
    van = story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE)
    assert on["standing_facts"][0] == frame.situation
    assert on["already_shown"] == [van]
    assert user_b.index("STANDING FACTS:") < user_b.index("ALREADY SHOWN:")


def test_briefing_lines_are_sent_only_with_their_list():
    payload, (system, _user) = _request(2)
    assert "standing_facts" in payload
    assert "already_shown" in payload
    assert all(line in system for line in BRIEFING_LINES["standing_facts"])
    assert all(line in system for line in BRIEFING_LINES["already_shown"])
    empty, (empty_system, _) = _request(0)
    assert "already_shown" not in empty
    assert "standing_facts" in empty
    assert all(line in empty_system for line in BRIEFING_LINES["standing_facts"])
    assert not any(line in empty_system for line in BRIEFING_LINES["already_shown"])


def test_request_fits_the_limit_and_trims_nothing_extra():
    import json

    from storygame.runtime.draft_request import REQUEST_LIMIT_BYTES

    for turns in (0, 2, 4):
        payload, _ = _request(turns, ["The number under the hooded woman's hood."])
        assert len(json.dumps(payload)) <= REQUEST_LIMIT_BYTES


def test_request_lists_never_carry_a_blocked_term(monkeypatch):
    blocked = blocked_terms_for_scene(PACKAGE, "1C")
    assert "numbers run in order" in blocked and "c-118-07" in blocked
    assert contains_blocked("Whether the blanket numbers run in order.", blocked) == "numbers run in order"
    assert contains_blocked("The number under the hooded woman's hood.", blocked) is None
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


def test_render_draft_rejects_non_string_list_items():
    payload, _rendered = _request(0)
    for key in ("standing_facts", "already_shown"):
        invalid = copy.deepcopy(payload)
        invalid[key] = "not a list"
        with pytest.raises(ValueError, match=f"{key} must be a list of strings"):
            render_draft(invalid)
        invalid[key] = ["valid", 3]
        with pytest.raises(ValueError, match=f"{key} must be a list of strings"):
            render_draft(invalid)


def test_request_carries_no_beat_text_before_it_is_shown():
    events = [
        story_text(f"beat:{event}.say[0].text", package=PACKAGE)
        for event in ("van_arrives_1c", "crossing_signal_1c", "ramp_closing_1c", "transfer_window_1c")
    ]
    for turns in (1, 2, 4):
        _payload, (_system, user) = _request(turns)
        assert all(text not in user for text in events[max(0, turns - 1) :])

    for turns, expected in (
        (1, []),
        (2, [events[0]]),
        (4, [events[0], events[1], events[2]]),
    ):
        payload, (_system, user) = _request(turns)
        assert payload.get("already_shown", []) == expected
        assert events[3] not in user


def test_shown_beats_require_the_current_scene_and_committed_record():
    candidates = [ShownCandidate("shown", None), ShownCandidate("claim", "k1")]
    assert shown_beat_texts(candidates, ["shown"], blocked=frozenset(), listed_claim_ids={"k1"}) == ["shown"]
    assert shown_beat_texts(candidates, ["claim"], blocked=frozenset(), listed_claim_ids={"k1"}) == ["claim"]
    assert shown_beat_texts(candidates, ["shown", "claim"], blocked=frozenset(), listed_claim_ids=()) == ["shown"]


def test_standing_facts_come_from_the_world_turn_by_turn():
    zero, _ = _request(0)
    two, _ = _request(2)
    assert len(zero["standing_facts"]) == 1
    assert two["standing_facts"][1:] == [
        "hooded woman: at the top of the dock ramp, right behind the stumbling captive.",
        "Kristin: crouched behind the water pallets.",
    ]


def test_a_person_line_keeps_the_name_the_request_already_uses(monkeypatch):
    def setup(_state):
        monkeypatch.setattr(draft_request, "_name", lambda *_args: "numbers run in order")

    payload, _rendered = _request(2, after_prepare=setup)

    assert "numbers run in order: crouched behind the water pallets." in payload["standing_facts"]


def test_a_place_text_with_a_blocked_term_is_dropped(monkeypatch):
    def setup(_state):
        monkeypatch.setattr(
            draft_request,
            "contains_blocked",
            lambda text, _blocked: "water pallets" if text == "crouched behind the water pallets" else None,
        )

    payload, _rendered = _request(2, after_prepare=setup)

    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1C")
    assert payload["standing_facts"] == [
        frame.situation,
        "hooded woman: at the top of the dock ramp, right behind the stumbling captive.",
    ]


def test_a_situation_with_a_blocked_term_is_dropped(monkeypatch):
    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1C")

    def setup(_state):
        monkeypatch.setattr(
            draft_request,
            "contains_blocked",
            lambda text, _blocked: "guarded situation" if text == frame.situation else None,
        )

    payload, _rendered = _request(2, after_prepare=setup)

    assert payload["standing_facts"] == [
        "hooded woman: at the top of the dock ramp, right behind the stumbling captive.",
        "Kristin: crouched behind the water pallets.",
    ]


def test_every_line_dropped_leaves_no_list_and_no_briefing_line(monkeypatch):
    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1C")
    standing_texts = {
        frame.situation,
        "at the top of the dock ramp, right behind the stumbling captive",
        "crouched behind the water pallets",
    }

    def setup(_state):
        monkeypatch.setattr(
            draft_request,
            "contains_blocked",
            lambda text, _blocked: "guarded standing fact" if text in standing_texts else None,
        )

    payload, (_system, user) = _request(2, after_prepare=setup)

    assert "standing_facts" not in payload
    assert "STANDING FACTS:" not in user


def test_an_empty_situation_leaves_no_empty_standing_fact(monkeypatch):
    def setup(state):
        knowledge = state.package.knowledge
        frames = tuple(
            frame.model_copy(update={"situation": ""}) if frame.scene_id == "1C" else frame
            for frame in knowledge.scene_frames
        )
        state.package = state.package.model_copy(
            update={"knowledge": knowledge.model_copy(update={"scene_frames": frames})}
        )

    payload, (_system, user) = _request(2, after_prepare=setup)

    assert "" not in payload["standing_facts"]
    assert "- \n" not in user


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

    run_draft_line(copy.deepcopy(state), COMMAND, model)

    van = story_text("beat:van_arrives_1c.say[0].text", package=PACKAGE)
    assert "Other scene text." not in captured["record_texts"]
    assert "Not committed text." not in captured["record_texts"]
    assert any(van in text for text in captured["record_texts"])


def test_lists_render_in_place_and_validate():
    payload, _rendered = _request(2, [])
    payload.update({"standing_facts": ["s1"], "already_shown": ["a1"]})
    _system, user = render_draft(payload)
    assert user.count("STANDING FACTS:") == 1
    assert user.count("ALREADY SHOWN:") == 1
    assert user.index("STANDING FACTS:") < user.index("- Known:")
    assert user.index("ALREADY SHOWN:") > user.rindex("- Known:")
    assert user.split("ALREADY SHOWN:\n", 1)[1].startswith("- a1")

    for key in ("standing_facts", "already_shown"):
        invalid = copy.deepcopy(payload)
        invalid[key] = ["x", 3]
        with pytest.raises(ValueError) as error:
            render_draft(invalid)
        assert str(error.value) == f"{key} must be a list of strings"


def test_lists_come_after_the_holding_lines():
    payload, _rendered = _request(2, [])
    _system, user = render_draft(payload)
    scene = user.split("SCENE:\n", 1)[1].split("\n\nTHINGS:", 1)[0]
    lines = scene.splitlines()

    holding_lines = [f"- {custody['holder']} has {custody['thing']}." for custody in payload["scene"]["custody"]]
    last_holding = max(lines.index(line) for line in holding_lines)
    already_shown = lines.index("ALREADY SHOWN:")
    not_known_yet = lines.index("NOT KNOWN YET:")
    assert last_holding < already_shown < not_known_yet
    assert lines[-1].startswith("- ")
    assert lines[-1] != holding_lines[-1]


def test_holding_lines_and_remembered_line_stay_before_the_lists_without_a_not_known_yet_list():
    payload, _rendered = _request(2, [])
    payload.pop("not_known_yet")
    payload["remembered"] = {"thing": "watch", "description": "It is still ticking."}
    _system, user = render_draft(payload)
    scene = user.split("SCENE:\n", 1)[1].split("\n\nTHINGS:", 1)[0]
    lines = scene.splitlines()

    remembered = "- Remembered: watch. It is still ticking."
    already_shown = lines.index("ALREADY SHOWN:")
    assert max(lines.index(line) for line in ("- Kristin has handwritten number sequence.", remembered)) < already_shown
    assert lines[-1].startswith("- ")


def test_a_request_without_lists_is_unchanged():
    payload, _rendered = _request(2, [])
    payload.pop("already_shown")
    payload.pop("not_known_yet")
    _system, user = render_draft(payload)
    scene = user.split("SCENE:\n", 1)[1].split("\n\nTHINGS:", 1)[0]

    assert "ALREADY SHOWN:" not in scene
    assert "NOT KNOWN YET:" not in scene
    assert scene.splitlines()[-1] == "- Kristin has Transit token."


def test_render_draft_accepts_a_not_known_yet_key():
    payload, _rendered = _request(0)
    payload["not_known_yet"] = ["hidden"]
    _system, user = render_draft(payload)
    assert "NOT KNOWN YET:\n- hidden" in user
