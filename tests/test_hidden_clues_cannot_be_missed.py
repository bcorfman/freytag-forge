"""The hidden-clue finds that gate a scene's exit are delivered even when the live model ignores them.

Owner report: in 1A, "Check under the drawer" got only generic narration, so the memory card was never found and the
scene has no recovery beat. The same class applies to the 1B bench clues. A forced claim is delivered on a uniquely
exact command whatever the model replies; looser phrasings must also reach the exact match.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import bind_name
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
IGNORED = reply(
    sw("$player.first glances around, finds nothing, and moves on."), attempt={"about": [], "relocates": []}
)

DRAWER_PHRASES = [
    "Check under the drawer.",
    "Look under the drawer.",
    "Search beneath the drawer.",
    "Feel under the drawer.",
    "Reach under the drawer.",
    "Reach under the desk drawer.",
    "Run my hand along the underside of the drawer.",
    sw("Slide my hand under the $player.initials.upper drawer."),
    "Feel underneath the workstation drawer.",
    "Look at the underside of the drawer.",
    "Reach beneath the workstation drawer.",
    "Search beneath the workstation drawer.",
    sw("Feel beneath the $player.initials.upper workstation drawer."),
    "Look underneath the workstation drawer.",
    "Run my hand under the workstation drawer.",
    "Run my fingers beneath the drawer.",
    "Examine the underside of the workstation drawer.",
    "Examine the gap beneath the drawer.",
    "Feel along the underside of the drawer.",
]
BENCH_PHRASES = [
    "Look under the bench.",
    "Check beneath the park bench.",
    "Search under the bench.",
    "Feel under the bench.",
    "Reach under the bench.",
    "Run my hand along the underside of the bench.",
]


def _has(state, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _forced(command: str, scene: str, facts: tuple[str, ...], turn_index: int):
    state, _engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=turn_index)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * 3)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    return state, result


@pytest.mark.parametrize("command", DRAWER_PHRASES)
def test_the_card_is_found_even_if_the_model_ignores_the_command(command: str) -> None:
    state, result = _forced(command, "1A", (), 2)
    assert "That did not work" not in result.published
    assert "taped" in result.published
    assert _has(state, "key_evidence_recovered")


@pytest.mark.parametrize("command", ["Check under the drawer.", "Reach under the desk drawer."])
def _invented_object_reply():
    return reply(
        "Her fingers brush against something small and metallic.",
        attempt={"about": ["drawer"], "relocates": []},
        changes=[
            {"op": "place", "thing": "small metallic object", "to": sw("$player.first"), "by": sw("$player.first")}
        ],
        discovery="o1",
    )


@pytest.mark.parametrize("command", ["Reach beneath the workstation drawer.", "Search beneath the drawer."])
def test_the_card_is_found_even_if_the_model_invents_an_object_for_the_find(command: str) -> None:
    """Replay 11, turn 9: the model named the find as a made-up object, both drafts were refused, card missed."""
    state, _engine = scene_engine(
        PACKAGE, "1A", true_facts=("patrol_in_house", "patrol_on_scene", "drawer_gap_pointed_out"), turn_index=8
    )
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _invented_object_reply()}] * 2)
    result = run_draft_line(state, command, model, earlier=[], line_index=1)
    assert "That did not work" not in result.published
    assert "taped" in result.published
    assert "metallic" not in result.published
    assert _has(state, "key_evidence_recovered")


def test_a_valid_change_in_the_same_reply_is_kept_when_only_the_invention_is_dropped() -> None:
    state, _engine = scene_engine(
        PACKAGE, "1A", true_facts=("patrol_in_house", "patrol_on_scene", "drawer_gap_pointed_out"), turn_index=8
    )
    both = reply(
        "Her fingers brush against something small and metallic.",
        attempt={"about": ["drawer"], "relocates": []},
        changes=[
            {"op": "place", "thing": "small metallic object", "to": sw("$player.first"), "by": sw("$player.first")},
            {"op": "place", "thing": "mug of tea", "to": sw("$player.first"), "by": sw("$player.first")},
        ],
        discovery="o1",
    )
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": both}] * 2)
    result = run_draft_line(state, "Reach beneath the workstation drawer.", model, earlier=[], line_index=1)
    assert "taped" in result.published
    assert _has(state, "key_evidence_recovered")
    mug = bind_name(state, "mug of tea").entity_id
    assert world_for(state.package, state.facts).holder(mug) == state.package.world.protagonist_id


@pytest.mark.parametrize("command", ["Check under the drawer.", "Reach under the desk drawer."])
def test_the_card_is_found_with_the_patrol_in_the_house(command: str) -> None:
    state, result = _forced(command, "1A", ("patrol_in_house", "patrol_on_scene"), 7)
    assert "taped" in result.published
    assert _has(state, "key_evidence_recovered")
    assert _has(state, "card_challenged")


@pytest.mark.parametrize("command", BENCH_PHRASES)
def test_the_bench_clues_are_found_even_if_the_model_ignores_the_command(command: str) -> None:
    state, result = _forced(command, "1B", (), 2)
    assert "That did not work" not in result.published
    assert "pockets all three" in result.published
    assert _has(state, "bench_clues_recovered")


@pytest.mark.parametrize("claim_id", ["k_sl_1a_b_r0", "k_sl_1a_b_r0w", "k_sl_1b_d_r1"])
def test_hidden_clue_claims_are_forced(claim_id: str) -> None:
    assert PACKAGE.knowledge_indexes.by_id[claim_id].draft_exact_handoff


@pytest.mark.parametrize(
    "command",
    [
        "Open the drawer.",
        "Inspect the drawer.",
        sw("Look at the $player.initials.upper workstation."),
        "Pull out the drawer.",
    ],
)
def test_a_command_that_is_not_the_underside_does_not_find_the_card(command: str) -> None:
    state, _result = _forced(command, "1A", (), 2)
    assert not _has(state, "key_evidence_recovered")


def test_the_drawer_phrases_select_the_card_claim_directly() -> None:
    for command in DRAWER_PHRASES:
        state = RuntimeState.bootstrap(PACKAGE)
        state.active_event_ids.add("SL-1A-E")
        projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
        handoff = uniquely_matched_authored_handoff(command, projection.candidates)
        assert handoff is not None, command
        assert handoff.candidate.id == "k_sl_1a_b_r0", command


@pytest.mark.parametrize(
    "command",
    [sw("Ask him about $friend.first."), "Ask the man about my friend.", sw("Talk to the man about $friend.first.")],
)
def test_asking_the_stranger_about_the_friend_is_delivered_even_if_the_model_ignores_it(command: str) -> None:
    state, result = _forced(command, "1B", ("bench_clues_recovered",), 3)
    assert "That did not work" not in result.published
    assert _has(state, "theorist_identified")
    assert _has(state, "missing_may_be_alive")


@pytest.mark.parametrize(
    "command", ["Follow him.", sw("Follow $theorist.first."), "Go through the gate.", "Open the gate."]
)
def test_following_the_stranger_out_is_delivered_even_if_the_model_ignores_it(command: str) -> None:
    facts = ("bench_clues_recovered", "theorist_identified", "missing_may_be_alive", "transport_route_identified")
    state, result = _forced(command, "1B", facts, 4)
    assert "That did not work" not in result.published
    assert _has(state, "park_pursuit_resolved")


def _wait_live(scene: str, facts: tuple[str, ...], start: int, turns: int):
    """Wait through the live draft path with a model that never awards anything."""
    state, _engine = scene_engine(PACKAGE, scene, true_facts=facts, turn_index=start)
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": IGNORED}] * (turns * 4))
    texts = []
    left_at = None
    for turn in range(turns):
        texts.append(run_draft_line(state, "Wait.", model, earlier=[], line_index=1).published)
        if state.current_scene_id != scene and left_at is None:
            left_at = turn + 1
    return state, texts, left_at


def test_1a_the_scene_ends_even_if_the_player_never_finds_the_card() -> None:
    state, texts, left_at = _wait_live("1A", (), 0, 18)
    assert left_at is not None and left_at <= 17
    assert any("small and white lies on the floor beneath it" in text for text in texts)
    assert _has(state, "player_marked_by_patrol")
    assert _has(state, "friend_lead_actionable")


def test_1a_an_idle_player_sees_the_card_hinted_before_it_is_forced() -> None:
    _state, texts, _left = _wait_live("1A", (), 0, 17)
    marks = (
        "rams it back",
        "white corner flicks into view",
        "small and white lies on the floor beneath it",
    )
    turns = [next(i for i, text in enumerate(texts) if mark in text) for mark in marks]
    assert turns == sorted(turns) and len(set(turns)) == 3


def test_1a_the_card_beat_does_not_fire_when_the_card_is_already_found() -> None:
    _state, texts, _left = _wait_live("1A", ("key_evidence_recovered",), 10, 4)
    assert not any("small and white lies" in text or "white corner" in text for text in texts)


FOUND_CARD = ("key_evidence_recovered", "card_challenged", "patrol_departed")


def test_1a_a_player_who_found_the_card_but_never_read_it_still_leaves() -> None:
    """Replay 10: the card was found at turn 10, the laptop was never reachable, and the scene never ended."""
    state, texts, left_at = _wait_live("1A", FOUND_CARD, 10, 10)
    assert left_at is not None and left_at <= 8
    assert any("only thing that can read it" in text for text in texts)
    assert _has(state, "friend_lead_actionable")
    assert _has(state, "federal_program_known")
    assert _has(state, "patrol_return_pressure")
    on_leaving, _texts, _left = _wait_live("1A", FOUND_CARD, 10, left_at)
    assert not _has(on_leaving, "player_marked_by_patrol")


def test_1a_the_unread_card_beat_waits_until_the_player_has_had_time_to_read_it() -> None:
    _state, texts, _left = _wait_live("1A", FOUND_CARD, 8, 3)
    assert not any("only thing that can read it" in text for text in texts)


def test_1a_the_unread_card_beat_does_not_fire_once_the_lead_is_known() -> None:
    facts = (*FOUND_CARD, "federal_program_known", "friend_lead_actionable")
    _state, texts, _left = _wait_live("1A", facts, 10, 4)
    assert not any("only thing that can read it" in text for text in texts)


def test_1b_the_stranger_and_the_gate_carry_the_scene_out_if_the_player_stalls() -> None:
    state, texts, left_at = _wait_live("1B", (), 0, 16)
    assert left_at is not None and left_at <= 14
    assert _has(state, "bench_clues_recovered")
    assert any("You walked right past it" in text for text in texts)


def test_1b_an_idle_player_sees_the_bench_hinted_before_it_is_forced() -> None:
    _state, texts, _left = _wait_live("1B", (), 0, 11)
    glance = next(i for i, text in enumerate(texts) if "keeps glancing at the bench" in text)
    mouthed = next(i for i, text in enumerate(texts) if "mouths two words" in text)
    takeover = next(i for i, text in enumerate(texts) if "You walked right past it" in text)
    assert glance < mouthed < takeover


def test_1b_the_recovery_beats_do_not_fire_when_the_player_already_did_it() -> None:
    facts = (
        "bench_clues_recovered",
        "theorist_identified",
        "missing_may_be_alive",
        "transport_route_identified",
        "park_pursuit_resolved",
    )
    _state, texts, _left = _wait_live("1B", facts, 5, 4)
    assert not any(
        "walked right past it" in text or "glancing at the bench" in text or "mouths two words" in text
        for text in texts
    )
