"""The finite 3C incident completes every authored evacuation branch."""

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_web import turn_payload
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
ENTRY_FACTS = (
    "broadcast_started",
    "theorist_confession_available",
    "detention_locations_secured",
)
OUTCOME_FACTS = {"barrier_held", "captives_out_costly", "lower_levels_lost"}


def _state(*, include_entry_facts: bool = True) -> RuntimeState:
    state = RuntimeState(package=PACKAGE, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")
    if include_entry_facts:
        for fact_id in ENTRY_FACTS:
            state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    return state


def _provider(knowledge_id: str | None = None):
    knowledge = PACKAGE.knowledge_indexes.by_id[knowledge_id] if knowledge_id else None

    def provide(_player_input: str):
        if knowledge is None:
            return {"segments": [{"kind": "narration", "text": sw("$player.first checks the rising water.")}]}
        return {
            "segments": [
                {
                    "kind": "narration",
                    "text": knowledge.delivery_text or knowledge.statement,
                    "grounding_ids": [knowledge_id],
                }
            ],
            "selected_knowledge_ids": [knowledge_id],
        }

    return provide


def _texts(result) -> list[str]:
    return [segment.text for segment in result.segments]


def _start_at_evacuation(state: RuntimeState) -> RuntimeEngine:
    engine = RuntimeEngine(state, _provider("k_sl_3c_a_r1"))
    engine._activate_pacing()  # noqa: SLF001 - stage the first real 3C cue.
    engine.turn("Send the evidence package.")
    engine.provider = _provider("k_sl_3c_b_r1")
    engine.turn(sw("Take the Portable $evidence_case.noun from $executive.first."))
    engine._activate_pacing()  # noqa: SLF001 - expose the incident's evacuation handoff.
    return engine


def test_3c_finale_journey_completes_clean_costly_and_missed_recovery() -> None:
    cases = (
        ("k_sl_3c_c_r1", "Restore the pumps.", None),
        (
            "k_sl_3c_c_r2",
            "Give up the lower levels.",
            "The lower levels went under. Everyone who reached the surface lived.",
        ),
    )
    for knowledge_id, command, variant in cases:
        state = _state()
        engine = _start_at_evacuation(state)
        engine.provider = _provider(knowledge_id)
        result = engine.turn(command)
        facts = {fact.predicate for fact in state.facts.asserted if fact.value == "true"}
        assert state.story_complete is True
        if variant is None:
            assert "The lower levels stand." not in _texts(result)
            assert "went under" not in _texts(result)
        else:
            assert variant in _texts(result)
        assert "evacuation_complete" in facts

    state = _state(include_entry_facts=False)
    engine = RuntimeEngine(state, _provider())
    engine._activate_pacing()  # noqa: SLF001 - stage the neutral recovery window.
    result = None
    while not state.story_complete:
        result = engine.turn("Inspect the drainage pump controls.")
    facts = {fact.predicate for fact in state.facts.asserted if fact.value == "true"}
    assert "evacuation_window_missed" in facts
    assert "evacuation_surge_building" in facts

    assert state.story_complete is True
    assert "evacuation_complete" in facts
    assert "surge_forced_evacuation" in facts
    assert not OUTCOME_FACTS & facts
    assert result is not None
    assert any(
        sw("Dawn finds $friend.first alive and $player.first reunited with her. The captives are out.") in text
        for text in _texts(result)
    )
    assert "The surge, not a plan, carried the captives out, and no one has counted them yet." in _texts(result)


def test_3c_gate_authorization_handoff_changes_custody_and_ending_delivery() -> None:
    def play(state: RuntimeState, command: str, knowledge_id: str, prose: str) -> dict[str, object]:
        model = FakeModel(
            [
                {
                    "kind": "draft",
                    "piece": 1,
                    "reply": {
                        "prose": prose,
                        "attempt": {"about": [], "relocates": []},
                        "clarify": [],
                        "additions": [],
                        "changes": [],
                        "commitments": [],
                        "discovery": f"o:{knowledge_id}",
                    },
                },
                {
                    "kind": "review",
                    "piece": 1,
                    "reply": {
                        "answers_command": "yes",
                        "changes_match": "yes",
                        "discovery_met": "yes",
                        "conflicts": [],
                    },
                },
            ]
        )
        return turn_payload(state, command, model)

    state = _state()
    state.facts.assert_fact(Fact(predicate="military_override_codes_available", subject="story", value="true"))
    assert not apply_world_effects(PACKAGE, state.facts)
    _start_at_evacuation(state)
    assert world_for(PACKAGE, state.facts).holder("override_codes") == "player"

    play(
        state,
        sw("Hand the gate authorization to $friend.first."),
        "k_sl_3c_i_r1",
        sw("$player.first offers her the codes."),
    )
    assert "SL-3C-I" in state.fired_event_ids
    assert world_for(PACKAGE, state.facts).holder("override_codes") == "friend"

    result = play(state, "Restore the drainage pumps.", "k_sl_3c_c_r1", sw("$player.first starts the pumps."))
    assert result["story_complete"] is True
    assert sw("$friend.first uses the authorization $player.first gave her") in result["lines"][0]


def test_the_collapse_line_points_at_what_the_player_saw_scraped_off() -> None:
    """Replay: the old line said she "left without a copy of the development record", which she never saw."""
    source = Path("data/stories/continuity-initiative/source/scenes/3C.yaml").read_text()
    assert "development record bearing" not in source
    assert "nothing in it says whose hands built any of this" in source
