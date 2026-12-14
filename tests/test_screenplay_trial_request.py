from __future__ import annotations

import copy
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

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
