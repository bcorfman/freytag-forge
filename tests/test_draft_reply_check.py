"""Focused coverage for discovery-only reply checks and the 1A drawer clue."""

import json
from pathlib import Path

import pytest

import storygame.runtime.draft_turn as draft_turn
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_reply import ReplyRefused, parse_review_reply
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
LETTERS = sw("Three letters are scratched beside the handle, small enough to miss: $player.initials.upper.")


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(load_story_package(STORY))


def _draft(discovery=None):
    return {
        "prose": sw("$player.first examines the drawer."),
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": discovery,
    }


def _review(verdict="yes"):
    return {"discovery_met": verdict, "ignored_extra": "ignored"}


def _card_state(*, laptop_reachable=True):
    state = _state()
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    world = world_for(state.package, state.facts)
    assert world.move("friend_phone", "player").ok
    assert world.move("player", "truck_driver_seat").ok
    if not laptop_reachable:
        assert world.move("player_laptop", "kitchen").ok
    return state


def _card_draft(discovery="o:k_sl_1a_b_r1"):
    return {
        "prose": sw("$player.first plugs the memory card into the laptop."),
        "attempt": {"about": ["memory card", "laptop"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": discovery,
    }


def _drawer_letters_id(state):
    return next(item.id for item in state.package.knowledge.knowledge if LETTERS in (item.delivery_text or ""))


def _offered_ids(state):
    seen = []

    def model(request):
        seen.append(request)
        return json.dumps(_draft())

    run_draft_line(state, "Examine the drawer.", model)
    return set(seen[0].handles.values())


def test_no_review_call_without_a_claimed_discovery():
    state = _state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft()}])

    run_draft_line(state, "Examine the drawer.", fake)

    assert [request.kind for request in fake.requests] == ["draft"]


def test_the_review_request_has_no_story_facts():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o6")},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )

    run_draft_line(state, "Look closely under the drawer.", fake)

    payload = fake.requests[-1].payload
    assert set(payload) == {"instructions", "reply_format", "command", "reply", "condition", "scene"}
    assert "facts" not in payload
    assert "changes" not in payload
    assert "answers_command" not in json.dumps(payload)
    assert "changes_match" not in json.dumps(payload)
    assert "conflicts" not in json.dumps(payload)


def test_a_denied_discovery_still_runs_the_command():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o6")},
            {"kind": "review", "piece": 1, "reply": _review("no")},
        ]
    )

    result = run_draft_line(state, "Look closely under the drawer.", fake)

    assert state.turn_index == 1
    assert result.records[0].outcome == "committed"
    assert result.records[0].refusals[0].code == "discovery_denied"
    assert sw("$player.first examines the drawer.") in result.published


def test_a_conflict_or_unanswered_verdict_from_the_reviewer_refuses_nothing():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o6")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"discovery_met": "yes", "answers_command": "no", "conflicts": ["ignored"]},
            },
        ]
    )

    result = run_draft_line(state, "Look closely under the drawer.", fake)

    assert state.turn_index == 1
    assert result.records[0].outcome == "committed"
    assert result.records[0].refusals == []


def test_a_reviewer_no_or_uncertain_commits_without_the_discovery():
    for verdict in ("no", "uncertain"):
        state = _state()
        fake = FakeModel(
            [
                {"kind": "draft", "piece": 1, "reply": _draft("o6")},
                {"kind": "review", "piece": 1, "reply": _review(verdict)},
            ]
        )

        result = run_draft_line(state, "Look closely under the drawer.", fake)
        record = result.records[0]

        assert record.outcome == "committed"
        assert record.text.startswith(sw("$player.first examines the drawer."))
        assert sw("$player.first examines the drawer.") in result.published
        assert record.discovery.granted is False
        assert record.discovery.verdict == verdict
        assert [call.kind for call in record.model_calls] == ["draft", "review"]
        assert [item.code for item in record.refusals] == ["discovery_denied"]


def test_an_unreadable_review_still_runs_the_command():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o6")},
            {"kind": "review", "piece": 1, "raw": "not a review"},
        ]
    )

    result = run_draft_line(state, "Look closely under the drawer.", fake)
    record = result.records[0]

    assert record.outcome == "committed"
    assert sw("$player.first examines the drawer.") in result.published
    assert record.discovery.granted is False
    assert record.discovery.verdict == "uncertain"
    assert record.review.requested is True
    assert record.review.answers_command is None
    assert record.review.changes_match is None
    assert record.review.conflicts == []
    assert record.raw_replies[-1] == "not a review"
    assert [call.kind for call in record.model_calls] == ["draft", "review"]


def test_the_review_reply_parser_reads_old_and_new_forms():
    old = '{"discovery_met": "yes", "answers_command": "no", "conflicts": ["ignored"]}'
    assert parse_review_reply(old).discovery_met == "yes"
    assert parse_review_reply("- discovery_met: **uncertain**\n- answers_command: no").discovery_met == "uncertain"
    assert parse_review_reply('{"discovery_met": null}').discovery_met is None

    for raw in (
        '{"answers_command": yes}',
        "- answers_command: yes\n- conflicts: []",
    ):
        with pytest.raises(ReplyRefused):
            parse_review_reply(raw)


def test_please_plug_the_card_is_granted_without_a_review(monkeypatch):
    state = _card_state()
    monkeypatch.setattr(draft_turn, "_seated_use_discovery", lambda *_args: None)
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _card_draft()}])

    result = run_draft_line(state, "Please plug the memory card into the laptop.", fake)

    assert result.records[0].outcome == "committed"
    assert result.records[0].discovery.granted is True
    assert result.published.startswith(sw("The card holds $friend.first's saved files and a damaged recording."))
    assert sw("$player.first plugs the memory card into the laptop.") not in result.published
    assert [request.kind for request in fake.requests] == ["draft"]

    state = _card_state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _card_draft()},
            {"kind": "review", "piece": 1, "reply": _review("yes")},
        ]
    )
    result = run_draft_line(state, "Show the memory card to the laptop.", fake)

    assert result.records[0].outcome == "committed"
    assert result.records[0].discovery.granted is True
    assert [request.kind for request in fake.requests] == ["draft", "review"]

    state = _card_state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _card_draft()}])
    result = run_draft_line(state, "Plug the memory card into the laptop.", fake)

    assert result.records[0].discovery.granted is True
    assert [request.kind for request in fake.requests] == ["draft"]


def test_the_opening_names_the_drawer_without_the_letters():
    scene = next(scene for scene in load_story_package(STORY).scenes if scene.metadata.scene_id == "1A")
    entry = scene.metadata.entry_text

    assert "drawer" in entry
    assert sw("$player.initials.upper") not in entry


def test_looking_at_the_drawer_shows_the_letters():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o8")},
            {"kind": "review", "piece": 1, "reply": _review()},
        ]
    )

    result = run_draft_line(state, "Examine the drawer.", fake)

    assert LETTERS in result.published


@pytest.mark.parametrize("command", ("Examine the workstation.", "Examine the markings.", "Look at the drawer handle."))
def test_direct_inspection_delivers_the_authored_drawer_letters(command):
    state = _state()
    prose = sw("$player.first cannot make sense of the scratches.")
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": {**_draft(), "prose": prose}}])

    result = run_draft_line(state, command, fake)

    assert LETTERS in result.published
    assert prose not in result.published
    assert state.facts.matching("drawer_initials_found", subject="story")
    assert [request.kind for request in fake.requests] == ["draft"]


@pytest.mark.parametrize(
    "command",
    ("Check the back door handle.", "Examine the mug on the workstation.", "Examine the photograph beside the drawer."),
)
def test_inspecting_a_different_target_does_not_force_the_drawer_letters(command):
    state = _state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft()}])

    result = run_draft_line(state, command, fake)

    assert LETTERS not in result.published
    assert not state.facts.matching("drawer_initials_found", subject="story")


@pytest.mark.parametrize("discovery", (None, "o:k_sl_1a_m_r1"))
def test_a_search_with_a_dropped_addition_does_not_silently_discover_the_letters(discovery):
    state = _state()
    draft = _draft(discovery)
    draft["additions"] = [
        {"ref": "new1", "name": "pencil", "kind": "thing", "parent": "drawer", "description": "A pencil."}
    ]
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": draft}])

    result = run_draft_line(state, "Check the drawer handle for a pencil.", fake, repair_used=True)

    assert "no pencil" in result.published
    assert LETTERS not in result.published
    assert not state.facts.matching("drawer_initials_found", subject="story")


def test_a_model_claim_outside_an_exact_command_still_requires_review():
    state = _state()
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _draft("o:k_sl_1a_m_r1")},
            {"kind": "review", "piece": 1, "reply": _review("no")},
        ]
    )

    result = run_draft_line(state, "Check the back door handle.", fake)

    assert [request.kind for request in fake.requests] == ["draft", "review"]
    assert LETTERS not in result.published
    assert not state.facts.matching("drawer_initials_found", subject="story")


@pytest.mark.parametrize(
    ("discovery", "letters"),
    (
        (None, sw("$player.initials.upper")),
        ("o:k_sl_1a_m_r1", sw("$player.initials.upper")),
        (None, sw("$player.initials_spaced.upper")),
        (None, sw("$player.initials_hyphen.upper")),
        (None, sw("$player.initials_and")),
        (None, sw("$player.initials_dotted.upper") + "."),
    ),
)
def test_the_draft_cannot_tell_the_letters_without_an_approved_discovery(discovery, letters):
    state = _state()
    draft = {
        **_draft(discovery),
        "prose": sw(f"$player.first reads her initials {letters} scratched beside the handle."),
    }
    replies = [{"kind": "draft", "piece": 1, "reply": draft}]
    if discovery:
        replies.append({"kind": "review", "piece": 1, "reply": _review("no")})
    fake = FakeModel(replies)

    result = run_draft_line(state, "Check the back door handle.", fake, repair_used=True)

    assert letters not in result.published
    assert not state.facts.matching("drawer_initials_found", subject="story")
    assert state.turn_index == 0


def test_searching_under_the_drawer_does_not_force_the_less_specific_letters_clue():
    state = _state()
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft()}])

    result = run_draft_line(state, "Look closely under the drawer.", fake)

    assert LETTERS not in result.published
    assert not state.facts.matching("drawer_initials_found", subject="story")


def test_a_follow_up_inspection_supplies_the_letters_after_they_are_read():
    state = _state()
    first = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft()}])
    assert LETTERS in run_draft_line(state, "Examine the workstation.", first).published
    assert not any(sw("$player.initials.upper") in fact for fact in first.requests[0].payload.get("known", ()))

    followup = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft()}])
    run_draft_line(state, "Examine the markings.", followup)

    assert any(sw("$player.initials.upper") in fact for fact in followup.requests[0].payload["known"])


def test_the_letters_are_not_offered_after_the_gap_or_the_card():
    state = _state()
    letters_id = _drawer_letters_id(state)

    for fact_id in ("drawer_gap_pointed_out", "key_evidence_recovered"):
        gated = _state()
        gated.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
        assert letters_id not in _offered_ids(gated)

    assert letters_id in _offered_ids(state)
