"""Whole-game journeys that force each player-visible realization, offline and free.

For every realization the player can earn, one scripted playthrough prefers it over
its sibling alternatives (siblings are withheld, because a storylet fires once) and
otherwise plays the deterministic thorough policy. Each journey must reach the
resolution through real validation and commit with no deadline backstop event.

Scripted histories prove branch reachability and downstream state, not free-text
usability. Observer-only realizations (audience not player-visible) cannot be
chosen by a player and are not journeyed; the ledger lists them.

Four 3C aftermath branches cannot currently play; they are pinned below as a
named story gap so a package fix has to update this file deliberately.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pytest

from storygame.personas import (
    _legacy_package,
    _resolution_complete,
)
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests import journey_prefix
from tests.journey_prefix import run as run_with_prefix
from tests.story_words import sw

# Pins the route through the current story; re-enable with --run-in-flux once the story is locked.
pytestmark = pytest.mark.story_in_flux

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
PLAYED = _legacy_package(PACKAGE)
AUTHORED_TURN_BUDGET = 122

SIBLINGS: dict[str, list[str]] = {}
for _item in PACKAGE.knowledge.knowledge:
    if _item.source.storylet_id:
        SIBLINGS.setdefault(_item.source.storylet_id, []).append(_item.id)

# A realization that needs an earlier alternative of the same scene to be offered first.
CHAINS: dict[str, tuple[str, ...]] = {
    "k_sl_1a_d_r1": ("k_sl_1a_b_r2", "k_sl_1a_d_r1"),
    "k_sl_1a_f_r2": ("k_sl_1a_f_r1", "k_sl_1a_f_r3", "k_sl_1a_f_r2"),
    "k_sl_1a_f_r3": ("k_sl_1a_f_r1", "k_sl_1a_f_r3"),
    "k_sl_1a_j_r3": ("k_sl_1a_j_r1", "k_sl_1a_j_r3"),
    "k_sl_1a_b_r1": ("k_sl_1a_b_r0", "k_sl_1a_b_r1"),
    "k_sl_1b_a_r1": ("k_sl_1b_d_r1", "k_sl_1b_a_r1"),
    "k_sl_1b_a_r2": ("k_sl_1b_d_r1", "k_sl_1b_a_r2"),
    "k_sl_1b_b_r1": ("k_sl_1b_d_r1", "k_sl_1b_b_r1"),
    "k_sl_2a_c_r5": ("k_sl_2a_b_r1", "k_sl_2a_c_r5"),
    "k_sl_2a_c_r6": ("k_sl_2a_b_r1", "k_sl_2a_c_r6"),
    "k_sl_2a_g_r1": ("k_sl_2a_b_r1", "k_sl_2a_g_r1"),
    "k_sl_2b_a_r3": ("k_sl_2a_i_r2", "k_sl_2b_a_r3"),
    "k_sl_2b_b_r4": ("k_sl_2b_a_r1", "k_sl_2b_b_r4"),
    "k_sl_2b_b_r5": ("k_sl_2b_a_r1", "k_sl_2b_b_r5"),
    "k_sl_2b_c_r3": ("k_sl_2b_a_r1", "k_sl_2b_b_r4", "k_sl_2b_c_r3"),
    "k_sl_2c_d_r3": ("k_sl_2b_a_r1", "k_sl_2b_b_r4", "k_sl_2b_c_r3", "k_sl_2c_c_r1", "k_sl_2c_d_r3"),
    "k_sl_2c_d_r4": ("k_sl_2b_a_r1", "k_sl_2b_b_r4", "k_sl_2b_c_r3", "k_sl_2c_c_r1", "k_sl_2c_d_r4"),
    "k_sl_2c_d_r5": ("k_sl_2b_a_r1", "k_sl_2b_b_r4", "k_sl_2b_c_r3", "k_sl_2c_c_r1", "k_sl_2c_d_r5"),
    "k_sl_2c_g_r1": ("k_sl_2c_c_r1", "k_sl_2c_g_r1"),
    "k_sl_2c_i_r2": (
        "k_sl_2b_a_r1",
        "k_sl_2b_b_r4",
        "k_sl_2b_c_r3",
        "k_sl_2c_c_r1",
        "k_sl_2c_d_r3",
        "k_sl_2c_i_r2",
    ),
}

journey_prefix.ACTION_COMMANDS.update(
    {
        "k_sl_1a_l_r2": "Inspect the lake photograph.",
        "k_sl_2a_b_r1": "Inspect the cooling manifold.",
        "k_sl_2a_c_r5": (
            "Diagnose the genuine cooling-water pressure fault and the real ventilation fault to the supervisor."
        ),
        "k_sl_2a_c_r6": "Give the supervisor a vague explanation of the cooling pressure fault.",
        "k_sl_2a_e_r1": "Inspect the badge readers.",
        "k_sl_2a_f_r1": "Ask the shift supervisor how often the cooling alarm fires.",
        "k_sl_2a_i_r2": "Take the pump tech's badge.",
        "k_sl_2a_i_r4": "Hit the pump tech.",
        "k_sl_2b_a_r1": "Call the audit clerk on her radio.",
        "k_sl_2b_a_r2": "Tip the binder cart into the aisle.",
        "k_sl_2b_a_r3": "Walk the county badge past the sweep reader.",
        "k_sl_2b_b_r4": "Keep the theorist's name on the plate.",
        "k_sl_2b_b_r5": "Let the theorist scrape his name off the plate.",
        "k_sl_2b_c_r3": "Write one word back on the note.",
        "k_sl_2c_c_r1": sw("Tell $executive.first my answer to her offer."),
        "k_sl_2c_d_r3": "Refuse the data case.",
        "k_sl_2c_d_r4": sw("Hand the data case to $executive.first."),
        "k_sl_2c_d_r5": "Swap the decoy for the data case.",
        "k_sl_2c_g_r1": "Ask the captives in the carts what they were told.",
        "k_sl_2c_i_r2": "Force the stair door.",
    }
)

# Named issues N-1 and N-2 were fixed by widening the two bridge activations.
# Add entries back only for a branch that reaches the exit through a forced scene exit.
KNOWN_FORCED_EXITS: dict[str, list[tuple[str, str]]] = {}

KNOWN_UNREACHABLE: dict[str, str] = {
    item_id: (
        "the rebuilt 3C resolution ends the game before captives_reaching_surface can be earned, so the 3C "
        "aftermath storylets D and E cannot play; story gap N-3: the 3C aftermath storylets D and E cannot play; "
        "fix the package, then delete this entry"
    )
    for item_id in ("k_sl_3c_d_r1", "k_sl_3c_d_r2", "k_sl_3c_e_r1", "k_sl_3c_e_r2")
}


@dataclass
class Journey:
    state: RuntimeState
    picked: list[str] = field(default_factory=list)
    forced_exits: list[tuple[str, str]] = field(default_factory=list)
    scenes: list[str] = field(default_factory=list)
    entry_texts: list[str] = field(default_factory=list)

    @property
    def deadline_events(self) -> list[str]:
        return [event for record in self.state.turn_records for event in record.deadline_event_ids]


def play(preferred: tuple[str, ...] = ()) -> Journey:
    result = run_with_prefix(preferred)
    return Journey(
        state=result.state,
        picked=result.picked,
        forced_exits=result.forced_exits,
        scenes=result.scenes,
        entry_texts=result.entry_texts,
    )


PLAYER_REALIZATIONS = [
    pytest.param(item.id, marks=pytest.mark.xfail(strict=True, reason=KNOWN_UNREACHABLE[item.id]))
    if item.id in KNOWN_UNREACHABLE
    else item.id
    for item in PACKAGE.knowledge.knowledge
    if item.source.kind == "storylet_realization" and item.audience.kind == "public" and item.audience.player_visible
]


@pytest.mark.nightly
def test_the_default_policy_earns_the_whole_chain_without_a_deadline() -> None:
    journey = play()

    assert _resolution_complete(journey.state)
    assert journey.scenes == ["1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C"]
    assert journey.forced_exits == []
    assert journey.deadline_events == []
    assert journey.state.turn_index <= AUTHORED_TURN_BUDGET


@pytest.mark.parametrize("item_id", PLAYER_REALIZATIONS)
@pytest.mark.nightly
def test_every_player_realization_has_an_earned_continuation_to_the_ending(item_id: str) -> None:
    preferred = CHAINS.get(item_id, (item_id,))

    journey = play(preferred)

    assert item_id in journey.picked, f"{item_id} was never offered on a legal route"
    assert _resolution_complete(journey.state)
    assert journey.deadline_events == []
    assert journey.forced_exits == KNOWN_FORCED_EXITS.get(item_id, [])
    assert journey.state.turn_index <= AUTHORED_TURN_BUDGET
