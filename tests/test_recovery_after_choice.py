from __future__ import annotations

from pathlib import Path

import pytest

from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

# Runs the whole real story; re-enable with --run-in-flux once the story is locked.
pytestmark = pytest.mark.story_in_flux

PACKAGE = Path("data/stories/continuity-initiative")


class _ScriptedProvider:
    def __init__(self, package) -> None:
        self.package = package
        self.selected: list[str] = []

    def __call__(self, _player_input: str) -> dict[str, object]:
        text = "A concrete authored consequence lands."
        if self.selected:
            knowledge = self.package.knowledge_indexes.by_id[self.selected[0]]
            text = {
                "k_sl_2b_a_r1": knowledge.statement,
                "k_sl_2c_d_r3": (
                    sw(
                        "The carts roll and the detention sectors seal. $friend.first's route reaches $ex"
                        "ecutive.first's secured office. "
                        "The broadcast can open the detention cells."
                    )
                ),
                "k_sl_2c_d_r4": (
                    sw(
                        "$player.first puts the data case into $executive.first's hands. The guard takes "
                        "his hand off the latch. "
                        "$friend.first's route reaches $executive.first's secured office. The broadcast c"
                        "an open the detention cells."
                    )
                ),
                "k_sl_2c_d_r5": (
                    sw(
                        "$theorist.first gives $executive.first the empty twin decoy while $player.first "
                        "keeps the real data case. "
                        "The carts stay. $friend.first's route reaches $executive.first's secured office."
                        " The broadcast can open the "
                        "detention cells."
                    )
                ),
            }.get(knowledge.id, knowledge.delivery_text or knowledge.statement)
        return {
            "segments": [{"kind": "narration", "text": text, "grounding_ids": list(self.selected)}],
            "selected_knowledge_ids": list(self.selected),
        }


def _drive(engine: RuntimeEngine, provider: _ScriptedProvider, selection: str | None) -> None:
    provider.selected = [selection] if selection else []
    if selection == "k_sl_1a_b_r1":
        world = world_for(engine.state.package, engine.state.facts)
        assert world.move("player", "outside_house").ok
        assert world.move("player", "truck_driver_seat").ok
    command = {
        "k_sl_1a_b_r1": sw("Read the files on $friend.first's memory card."),
        "k_sl_1b_d_r1": "Look under the park bench.",
        "k_sl_1b_b_r2": sw("Ask the man about $friend.first."),
        "k_sl_1b_c_r1": "Open the service gate.",
    }.get(selection, "Act on the strongest available lead.")
    engine.turn(command)


def _true_facts(state: RuntimeState) -> set[str]:
    return {fact.predicate for fact in state.facts.asserted if str(fact.value).lower() == "true"}


PREFIX_TO_2A = [
    "k_sl_1a_a_r1",
    "k_sl_1a_b_r0",
    None,
    None,
    "k_sl_1a_b_r1",
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    "k_sl_1b_d_r1",
    "k_sl_1b_b_r2",
    "k_sl_1b_c_r1",
    None,
    None,
    None,
    None,
    None,
    None,
    None,
    "k_sl_1c_c_reach_her",
    "k_sl_2a_b_r1",
]


def _start_at_2a() -> tuple[RuntimeState, _ScriptedProvider, RuntimeEngine]:
    package = load_story_package(PACKAGE)
    state = RuntimeState.bootstrap(package)
    provider = _ScriptedProvider(package)
    engine = RuntimeEngine(state, provider)
    for selection in PREFIX_TO_2A:
        _drive(engine, provider, selection)
    assert state.current_scene_id == "2A"
    return state, provider, engine


@pytest.mark.parametrize(
    ("selection", "expected_fact", "unexpected_fact"),
    [
        ("k_sl_2a_c_r5", "supervisor_convinced", "cover_suspected"),
        ("k_sl_2a_c_r6", "cover_suspected", "supervisor_convinced"),
    ],
)
@pytest.mark.parametrize("outcome_turn", [5, 6, 7])
def test_2a_recovery_never_fires_after_choice(
    selection: str, expected_fact: str, unexpected_fact: str, outcome_turn: int
) -> None:
    state, provider, engine = _start_at_2a()

    for _ in range(outcome_turn - 2):
        _drive(engine, provider, None)
    _drive(engine, provider, selection)

    facts = _true_facts(state)
    assert state.current_scene_id == "2B"
    assert expected_fact in facts
    assert "restricted_corridor_access" in facts
    assert unexpected_fact not in facts
    assert "inspection_recovery_ready" not in facts


def test_2a_neutral_staller_recovery_still_fires_and_exits() -> None:
    state, provider, engine = _start_at_2a()

    for _ in range(10):
        _drive(engine, provider, None)
        if state.current_scene_id != "2A":
            break

    facts = _true_facts(state)
    assert state.current_scene_id == "2B"
    assert "inspection_recovery_ready" in facts


def _start_at_2c() -> tuple[RuntimeState, _ScriptedProvider, RuntimeEngine]:
    state, provider, engine = _start_at_2a()
    _drive(engine, provider, "k_sl_2a_c_r5")
    assert state.current_scene_id == "2B"
    for selection in [
        "k_sl_2b_a_r1",
        None,
        None,
        "k_sl_2b_b_r5",
        "k_sl_2b_c_r3",
    ]:
        _drive(engine, provider, selection)
    assert state.current_scene_id == "2C"
    return state, provider, engine


@pytest.mark.parametrize(
    ("commit_turn", "timing"),
    [(4, "before_5"), (5, "at_5"), (6, "at_6"), (7, "at_7")],
)
@pytest.mark.parametrize(
    ("read_observation", "commitment"),
    [(True, "k_sl_2c_d_r3"), (True, "k_sl_2c_d_r4"), (True, "k_sl_2c_d_r5"), (False, None)],
    ids=["read-keep", "read-hand-over", "read-swap", "no-choice"],
)
def test_2c_case_choice_is_exclusive_and_late_choice_is_honoured(
    commitment: str | None, commit_turn: int, timing: str, read_observation: bool
) -> None:
    state, provider, engine = _start_at_2c()

    if read_observation:
        _drive(engine, provider, "k_sl_2c_c_r1")
        current_turn = 1
    else:
        current_turn = 0
    for _ in range(commit_turn - current_turn - 1):
        _drive(engine, provider, None)
    _drive(engine, provider, commitment if read_observation else None)

    facts = _true_facts(state)
    commitments = {"case_kept", "case_handed_over", "case_swapped"}
    assert commit_turn == {"before_5": 4, "at_5": 5, "at_6": 6, "at_7": 7}[timing]
    if read_observation:
        expected_commitment = {
            "k_sl_2c_d_r3": "case_kept",
            "k_sl_2c_d_r4": "case_handed_over",
            "k_sl_2c_d_r5": "case_swapped",
        }[commitment]
        other_commitment = commitments - {expected_commitment}
        assert expected_commitment in facts
        assert not other_commitment & facts
        if commit_turn < 7:
            assert state.current_scene_id == "2C"
        else:
            assert state.current_scene_id == "3A"
        if commit_turn < 7:
            assert "purge_recovery_ready" not in facts
        elif commit_turn == 7:
            # 2C holds the scene open until its minimum turn after a neutral recovery;
            # a commitment inside that window is an earned choice and is honoured.
            assert "purge_recovery_ready" in facts
    else:
        assert not commitments & facts
    assert len(commitments & facts) <= 1


def test_2c_neutral_staller_recovery_still_fires_and_exits() -> None:
    state, provider, engine = _start_at_2c()

    for _ in range(10):
        _drive(engine, provider, None)
        if state.current_scene_id != "2C":
            break

    facts = _true_facts(state)
    assert state.current_scene_id == "3A"
    assert "purge_recovery_ready" in facts
    assert "combined_broadcast_rescue_plan_known" in facts
    assert not {"case_kept", "case_handed_over", "case_swapped"} & facts
