"""The 2C case choice and the 2B plate choice land on the player's own plain commands, and only on those."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.scene_harness import scene_engine
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
OK = json.dumps({"discovery_met": "yes", "answers_command": "yes", "changes_match": "yes", "conflicts": []})
CHOICES = ("case_kept", "case_handed_over", "case_swapped", "theorist_name_kept", "theorist_name_erased")


def _model(request):
    if request.kind == "review":
        return OK
    return json.dumps(
        {
            "prose": "[MODEL]",
            "attempt": {"about": [], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": None,
        }
    )


def _is_true(state, fact: str) -> bool:
    return any(item.predicate == fact and str(item.value).lower() == "true" for item in state.facts.asserted)


def _chosen(scene: str, command: str) -> set[str]:
    if scene == "2C":
        state = state_from_snapshot(PACKAGE, load_entry_snapshot(ROOT, "2C"), ROOT)
    else:
        state, _engine = scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=3)
    before = {fact for fact in CHOICES if _is_true(state, fact)}
    run_draft_line(state, command, _model, earlier=[])
    return {fact for fact in CHOICES if fact not in before if _is_true(state, fact)}


KEEP = [
    "Refuse her offer.",
    "Keep the case.",
    "Keep my case.",
    "Keep my data case.",
    "Tell her no.",
    "Say no.",
    "Hold on to the data case.",
    "Turn down her offer.",
]
HAND = [
    "Hand her the case.",
    "Give her the case.",
    sw("Give $executive.first the data case."),
    sw("Give $executive.first my data case."),
    "Hand the case to her.",
    "Hand over the case.",
    "Hand the case over.",
    "Surrender the case.",
]
SWAP = [
    "Swap the cases.",
    "Swap the case for the decoy.",
    sw("Swap my data case with $theorist.first's decoy case."),
    "Give her the empty twin.",
    "Hand her the decoy.",
    sw("Tell $theorist.first to give her the twin."),
    sw("Have $theorist.first hand her the decoy."),
    "Slip her the empty case.",
]
CASE_NOT_FORCED = [
    "Refuse.",
    "Look at the case.",
    "Examine the data case.",
    "Open the case.",
    sw("Show $executive.first the case."),
    "Ask her about the decoy.",
    sw("Ask $executive.first about the case."),
    "Don't give her the case.",
    "Keep the decoy.",
    sw("Give $theorist.first the case."),
    sw("Hand the case to $theorist.first."),
    "Put the case down.",
    sw("Tell $theorist.first no."),
    "Say nothing.",
    "Hold the case.",
    "Think about her offer.",
    "Give it to her.",
]


@pytest.mark.parametrize(
    ("commands", "fact"), [(KEEP, "case_kept"), (HAND, "case_handed_over"), (SWAP, "case_swapped")]
)
def test_the_case_choice_lands_on_the_players_plain_command(commands: list[str], fact: str) -> None:
    for command in commands:
        assert _chosen("2C", command) == {fact}, command


def test_looking_at_or_asking_about_the_case_decides_nothing() -> None:
    for command in CASE_NOT_FORCED:
        assert _chosen("2C", command) == set(), command


NAME_KEPT = [
    "Leave his name.",
    sw("Leave $theorist.first's name on the case."),
    "Leave the plate alone.",
    "Keep his name.",
    sw("Tell $theorist.first to leave his name."),
    "Walk out with the case.",
    "Walk out with my case.",
    sw("Let $theorist.first keep his name."),
]
NAME_ERASED = [
    sw("Let $theorist.first scrape his name off."),
    sw("Scrape $theorist.first's name from the steel case."),
    "Let him scrape it off.",
    "Scrape the plate.",
    "Remove the plate.",
    sw("Tell $theorist.first to scrape his name."),
    sw("Let $theorist.first do it."),
    "Let him do it.",
    "Erase his name.",
    sw("Scrape off $theorist.first's brass nameplate."),
    "Scrape off his nameplate.",
    "Pry off the brass nameplate.",
    sw("Peel off $theorist.first's nameplate."),
    "Scrape the nameplate off.",
]
PLATE_NOT_FORCED = [
    "Leave.",
    "Go.",
    "Leave the archive.",
    "Read the brass plate.",
    sw("Look at $theorist.first's name on the case."),
    "Examine the plate.",
    sw("Ask $theorist.first about his name."),
    sw("Tell $theorist.first no."),
    "Take the case.",
    "Don't scrape his name.",
    "Don't let him scrape it off.",
    "Keep the case.",
    "Keep it.",
    "Let him.",
    sw("Leave with $theorist.first."),
    "Remove the binders.",
    sw("Tell $theorist.first to leave."),
    "Let go of the case.",
]


@pytest.mark.parametrize(
    ("commands", "fact"), [(NAME_KEPT, "theorist_name_kept"), (NAME_ERASED, "theorist_name_erased")]
)
def test_the_plate_choice_lands_on_the_players_plain_command(commands: list[str], fact: str) -> None:
    for command in commands:
        assert _chosen("2B", command) == {fact}, command


def test_reading_or_asking_about_the_plate_decides_nothing() -> None:
    for command in PLATE_NOT_FORCED:
        assert _chosen("2B", command) == set(), command


def _published_2c(command: str, plate_fact: str) -> str:
    state = state_from_snapshot(PACKAGE, load_entry_snapshot(ROOT, "2C"), ROOT)
    other = "theorist_name_kept" if plate_fact == "theorist_name_erased" else "theorist_name_erased"
    for item in [item for item in state.facts.asserted if item.predicate == other]:
        state.facts.asserted.discard(item)
    state.facts.assert_fact(Fact(predicate=plate_fact, subject="story", value="true"))
    return run_draft_line(state, command, _model, earlier=[]).published


@pytest.mark.parametrize("command", ["Keep the case.", "Give her the case.", "Swap the cases."])
def test_theorist_reacts_to_the_case_choice_by_what_happened_to_his_name(command: str) -> None:
    kept = _published_2c(command, "theorist_name_kept")
    erased = _published_2c(command, "theorist_name_erased")

    assert "jaw sets" in kept
    assert "jaw sets" not in erased
    assert kept != erased
