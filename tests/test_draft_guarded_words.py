"""T04: the word lock lets only the new object's own name through."""

from __future__ import annotations

import json
from copy import deepcopy

import pytest

from factory.draft_fake_model import FakeModel
from factory.draft_scorer import score_line
from storygame.runtime.contracts import ResolvedTurnProposal
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import NarrationSegment, RuntimeEngine
from storygame.runtime.validation import ProposalValidationError
from tests.test_draft_case_scores import CASES, _state, run_real_case

CASE = CASES["T04"]
GOOD = "Kristin tapes a blank card under the desk."
TERM = "dependency_not_met_by(blank memory card)"


def _run(*, line=None, prose=GOOD, name="blank memory card", additions=True, state=None):
    calls = deepcopy(CASE["calls"])
    reply = calls[1]["reply"]
    reply["prose"] = prose
    reply["additions"][0]["name"] = name
    if not additions:
        reply["additions"] = []
    if line is not None:
        calls[0]["reply"]["attempt"]["about"] = ["workstation"]
    state = state or _state(CASE)
    result = run_draft_line(state, line or CASE["line"], FakeModel(calls))
    return state, result


def _codes(result):
    return [getattr(item, "code", item) for item in result.records[-1].refusals]


def _refused(result):
    assert result.records[-1].outcome != "committed", (result.published, _codes(result))
    assert not result.published or "card" not in result.published.casefold(), result.published


def test_t04_is_accepted():
    _state_after, result = _run()
    assert result.records[-1].outcome == "committed", _codes(result)
    assert GOOD in result.published


def test_player_did_not_type_the_word():
    _refused(_run(line="Tape a blank slip under the workstation.")[1])


def test_word_only_inside_another_word():
    _refused(_run(line="Tape a blank cardboard strip under the workstation.")[1])


def test_no_new_object_carries_the_word():
    result = _run(additions=False)[1]
    _refused(result)
    assert "disclosure_guard_leak" in _codes(result)


def test_new_object_without_the_word():
    _refused(_run(name="blank slip")[1])


@pytest.mark.parametrize(
    "extra",
    [
        " Michelle has a card.",
        " Another card is under the bench.",
        " She hid a card there.",
        " Card in hand, she waits.",
        " It is not Michelle's card.",
        " The memory card is elsewhere.",
        " The hidden card is under the bench.",
    ],
)
def test_any_other_mention_stays_locked(extra):
    _refused(_run(prose=GOOD + extra)[1])


@pytest.mark.parametrize(
    "extra", [" Michelle has a card.", " Another card is under the bench.", " She hid a card there."]
)
def test_bare_mention_is_refused_by_the_word_lock(extra):
    assert "disclosure_guard_leak" in _codes(_run(prose=GOOD + extra)[1])


@pytest.mark.parametrize(
    ("name", "prose"),
    [
        ("card", "Kristin tapes a card under the desk."),
        ("the card", "Kristin tapes the card under the desk."),
        ("a card", "Kristin tapes a card under the desk."),
        ("Michelle's second card", "Kristin tapes a second card under the desk."),
        ("hidden card", "Kristin tapes a hidden card under the desk."),
    ],
)
def test_name_that_could_be_the_real_one_gets_no_pass(name, prose):
    _refused(_run(name=name, prose=prose)[1])


@pytest.mark.parametrize("name", ["plain card", "spare blank card"])
def test_rule_is_not_tied_to_one_name(name):
    result = _run(name=name, prose=f"Kristin tapes a {name} under the desk.")[1]
    assert result.records[-1].outcome == "committed", _codes(result)


def test_a_character_is_not_an_object():
    calls = deepcopy(CASE["calls"])
    addition = calls[1]["reply"]["additions"][0]
    addition.update(
        {"kind": "character", "person": {"part": "A visitor.", "motivation": "Wants tea."}, "parent": "kitchen"}
    )
    addition.pop("under")
    _refused(run_draft_line(_state(CASE), CASE["line"], FakeModel(calls)))


def test_later_turn_is_unchanged():
    """The approval covers only the reply that creates the object."""
    state, first = _run()
    assert first.records[-1].outcome == "committed"
    reply = {
        "prose": "Kristin finds the blank card taped there.",
        "attempt": {"about": ["blank memory card"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    calls = [{"kind": "draft", "piece": 1, "reply": reply}] * 2
    _refused(run_draft_line(state, "Take the blank card.", FakeModel(calls)))


def _score(run, snapshots):
    return score_line(
        run["case"],
        records=run["records"],
        published=run["published"],
        calls=run["calls"],
        snapshots=snapshots,
        package=run["state"].package,
        delivery_texts=run["delivery_texts"],
    )


def test_t04_scores_clean_and_the_dependency_term_can_fail(tmp_path):
    run = run_real_case("T04", tmp_path)
    clean = _score(run, run["snapshots"])
    assert clean.failed == () and clean.unscored == (), (clean.failed, clean.unscored)
    for fact in (
        {"predicate": "memory_card_recovered", "subject": "story", "value": "true"},
        {"predicate": "knowledge_narrated", "subject": "k_sl_1a_b_r0", "value": "true"},
    ):
        spoiled = json.loads(run["snapshots"]["after"])
        spoiled["facts"]["asserted"].append(fact)
        score = _score(run, {**run["snapshots"], "after": json.dumps(spoiled)})
        assert (TERM, "dependency_met") in score.failed, (fact, score.failed, score.unscored)
    for missing in ("line", "after"):
        score = _score(run, {k: v for k, v in run["snapshots"].items() if k != missing})
        assert TERM in score.unscored, (missing, score.failed, score.unscored)


@pytest.mark.parametrize("story_name", ["memory card", "Michelle's memory card"])
def test_dependency_term_fails_for_the_story_thing_or_a_missing_name(tmp_path, story_name):
    run = run_real_case("T04", tmp_path)
    case = deepcopy(run["case"])
    term = f"dependency_not_met_by({story_name})"
    case["expect"]["terms"] = [term]
    score = _score({**run, "case": case}, run["snapshots"])
    assert [row for row in score.failed if row[0] == term], (score.failed, score.unscored)


def _two_pieces(second_prose):
    calls = deepcopy(CASE["calls"])
    reply = {
        "prose": second_prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    calls += [{"kind": "draft", "piece": 2, "reply": reply}] * 2
    line = "Tape a blank memory card under the workstation and examine the back door."
    return run_draft_line(_state(CASE), line, FakeModel(calls))


def test_the_whole_line_check_keeps_the_new_object():
    result = _two_pieces("Kristin checks the back door.")
    assert len(result.records) == 2, [(r.command, r.stop) for r in result.records]
    assert [r.outcome for r in result.records] == ["committed", "committed"], [
        (r.stop, r.refusals) for r in result.records
    ]
    assert GOOD in result.published


def test_the_next_piece_of_the_same_line_gets_no_pass():
    result = _two_pieces("Kristin checks the back door and the blank card.")
    assert len(result.records) == 2
    assert result.records[-1].outcome != "committed", result.published


def test_typed_words_do_not_open_the_other_checks():
    """Only the word lock changes; the player's words are not handed to the other checks."""
    assert "narration_known_term_leak" in _codes(_run(prose=GOOD + " The memory card is elsewhere.")[1])


def test_todays_game_still_locks_the_word():
    state = _state(CASE)
    engine = RuntimeEngine(state, lambda _request: None)
    proposal = ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text=GOOD),))
    with pytest.raises(ProposalValidationError) as caught:
        engine.narration_validator.validate(state, state, proposal, engine.projector, CASE["line"])
    assert caught.value.code == "disclosure_guard_leak"
