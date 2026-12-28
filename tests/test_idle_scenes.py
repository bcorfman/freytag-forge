from __future__ import annotations

import json
from pathlib import Path

import pytest

import storygame.runtime.engine as engine_module
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"
SCENE_IDS = ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")
NAME_KEPT_2B = ("case_taken", "archive_crisis_understood", "secret_system_evidence", "theorist_name_kept")
CASE_SWAPPED_2C = (
    "case_swapped",
    "executive_expects_decoy",
    "executive_offer_active",
    "antagonist_split_known",
    "purge_clock_started",
    "route_plan_ready",
    "executive_office_required_for_broadcast",
    "combined_broadcast_rescue_plan_known",
    "case_decided",
)
CASES = [(scene_id, None) for scene_id in SCENE_IDS] + [("2B", NAME_KEPT_2B), ("2C", CASE_SWAPPED_2C)]
IDLE_PROSE = sw("$player.first waits and listens.")

EXPECTED_BEATS = {
    "1A": (
        "A white corner flicks into view in the gap, then the tape drags it out of sight.",
        "something small and white lies on the floor beneath it.",
    ),
    "1B": (
        sw("The man across the path keeps glancing at the bench, not at $player.first."),
        sw("the man mouths two words at $player.first across the path: under it."),
        "You walked right past it",
    ),
    "2A": (
        sw(
            "The shift supervisor's patience ends. He escorts $player.first and $theorist.fir"
            "st in to watch the inspection."
        ),
        sw("The shift supervisor stays close. He tells $player.first to prove what is wrong with the cooling water."),
    ),
    "2B": (
        "The audit sweep reaches the archive stacks. Footsteps are coming down the aisle.",
        sw(
            "The shift supervisor is close to the archive stacks. Every word between $player.first and $theorist.first "
            "has to stay a whisper."
        ),
    ),
    "2C": (
        sw(
            'The purge alarm sounds along the command corridor, and the guards fall back to the doors. "I chose," '
            "$executive.first says. At the far end the guard at the first cart hauls the latc"
            "h back, and the carts lurch through "
            "the far doors."
        ),
        sw(
            "The purge alarm keeps sounding. A maintenance worker presses a folded ticket int"
            "o $player.first's palm without "
            "looking at her. It is in $friend.first's hand: the way down the stairs behind th"
            "e notched door. $theorist.first is "
            "already at that door. He forces the seam and leans, and the lock cracks open. So"
            "mewhere above them a siren "
            "starts."
        ),
    ),
}


@pytest.mark.parametrize(("scene_id", "extra_fact"), CASES)
def test_idle_scenes(scene_id: str, extra_fact: tuple[str, ...] | None, monkeypatch: pytest.MonkeyPatch) -> None:
    package = load_story_package(STORY_ROOT)
    state = state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, scene_id), STORY_ROOT)
    for fact in extra_fact or ():
        state.facts.assert_fact(Fact(predicate=fact, subject="story", value="true"))

    handoff_calls = []
    original_prepare_handoff = engine_module.RuntimeEngine._prepare_handoff

    def spy_prepare_handoff(self, proposal):
        handoff_calls.append(self.state.staged_handoff_fact_ids)
        return original_prepare_handoff(self, proposal)

    monkeypatch.setattr(engine_module.RuntimeEngine, "_prepare_handoff", spy_prepare_handoff)

    def model(_request):
        return json.dumps(
            {
                "prose": IDLE_PROSE,
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": None,
            }
        )

    pacing = next(scene for scene in package.pacing.scenes if scene.scene_id == scene_id)
    turn_cap = min(pacing.handoff_after_turns + 3, 24)
    published_turns: list[str] = []
    starting_scene = state.current_scene_id

    for turn_number in range(1, turn_cap + 1):
        result = run_draft_line(state, "Wait.", model)
        published = result.published or ""
        published_turns.append(published)

        assert IDLE_PROSE in published, f"idle turn {turn_number} replaced the player's reply in {scene_id}"
        for delivery in package.deliveries:
            if delivery.fallback_text is not None:
                assert delivery.fallback_text not in published, (
                    f"idle turn {turn_number} emitted fallback delivery {delivery.fact_id} in {scene_id}"
                )

        if state.current_scene_id != starting_scene or state.story_complete:
            break

    assert state.current_scene_id != starting_scene or state.story_complete, (
        f"idle run for {scene_id} never changed scene or completed within {turn_cap} turns"
    )

    if extra_fact is None and scene_id in EXPECTED_BEATS:
        published = "\n".join(published_turns)
        for beat in EXPECTED_BEATS[scene_id]:
            assert beat in published, f"idle run for {scene_id} did not publish authored beat: {beat}"
