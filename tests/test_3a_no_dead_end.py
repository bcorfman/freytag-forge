from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from storygame.fast_yaml import load as load_yaml
from storygame.personas import _ScriptedProvider
from storygame.runtime.contracts import join_narration
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY)
STALL_COMMAND = "Inspect the nearest concrete feature for a safe route."


def _source_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.yaml")


def _match_scene(scene_id: str) -> dict[str, Any]:
    path = STORY / "source" / "scenes" / f"{scene_id}.match.yaml"
    return load_yaml(path.read_text(encoding="utf-8"), f"scenes/{scene_id}.match.yaml")


def _beat(scene: Mapping[str, Any], beat_id: str) -> dict[str, Any] | None:
    return next((beat for beat in scene.get("beats", []) if beat.get("id") == beat_id), None)


def _fact(state: RuntimeState, predicate: str) -> bool:
    return Fact(predicate=predicate, subject="story", value="true") in state.facts.asserted


def _start_3a(facts: tuple[str, ...] = ()) -> tuple[RuntimeState, RuntimeEngine, _ScriptedProvider]:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "3A"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A")
    state._assert_scene_entry_fact("3A")
    for fact_id in facts:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    provider = _ScriptedProvider(PACKAGE, state)
    return state, RuntimeEngine(state, provider), provider


def _neutral_run(facts: tuple[str, ...], turns: int = 16) -> tuple[RuntimeState, list[str]]:
    state, engine, provider = _start_3a(facts)
    narration: list[str] = []
    for _ in range(turns):
        provider.selected = ()
        narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
        if state.current_scene_id != "3A" or state.story_complete:
            break
    return state, narration


def _run_neutral_turns(engine: RuntimeEngine, provider: _ScriptedProvider, count: int) -> list[str]:
    narration: list[str] = []
    for _ in range(count):
        provider.selected = ()
        narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
    return narration


def _selected_turn(engine: RuntimeEngine, provider: _ScriptedProvider, command: str) -> str:
    error_message: str | None = None
    try:
        result = engine.turn(command)
    except Exception as error:
        error_message = str(error)
    assert error_message is None, f"selected storylet was rejected by the runtime: {error_message}"
    return join_narration(result.segments)


def test_3a_friend_sighted_beat_records_the_friend_seen_at_turn_three() -> None:
    """At turn three, the unseen friend cue records friend_sighted and names both people."""
    beat = _beat(_source_scene("3A"), "friend_sees_player_3a")

    assert beat is not None
    if beat is None:
        return
    assert beat.get("at_turn") == 3
    assert (beat.get("when") or {}).get("friend_reached") is False
    assert beat.get("sets", {}).get("friend_sighted") is True
    say = beat.get("say", []) or []
    assert any(
        line.get("verbatim") is True
        and "$friend" in str(line.get("text", ""))
        and "$player" in str(line.get("text", ""))
        for line in say
        if isinstance(line, Mapping)
    )


def test_3a_lockdown_has_both_guarded_cost_lines_and_a_final_fallback() -> None:
    """The count distinguishes an unreached friend from the normal authorization handoff."""
    beat = _beat(_source_scene("3A"), "lockdown_unwon_3a")

    assert beat is not None
    if beat is None:
        return
    say = beat.get("say", []) or []
    assert len(say) == 2
    if len(say) != 2:
        return
    first, second = say
    assert (first.get("when") or {}).get("friend_reached") is False
    assert "$friend" in str(first.get("text", ""))
    assert not second.get("when")
    assert "treatment-wing door" in str(second.get("text", "")).casefold()
    assert "authorization" in str(second.get("text", "")).casefold()


def test_3a_treatment_wing_runner_leaves_the_official_behind_and_unlocks_codes() -> None:
    """When codes are unavailable at the count, the runner brings the authorization and leaves him behind."""
    beat = _beat(_source_scene("3A"), "lockdown_unwon_3a")

    assert beat is not None
    if beat is None:
        return
    assert beat.get("at_turn") == 8
    assert (beat.get("when") or {}).get("military_override_codes_available") is False
    assert beat.get("sets", {}).get("military_override_codes_available") is True
    assert beat.get("sets", {}).get("official_left_behind") is True
    text = " ".join(str(line.get("text", "")) for line in beat.get("say", []) or []).casefold()
    assert "senior official" in text and "authorization" in text


def test_3a_signal_window_is_a_missed_window_without_false_signal_claims() -> None:
    """The signal window records a miss and leaves the recovery wording to later beats."""
    beat = _beat(_source_scene("3A"), "signal_window_3a")

    assert beat is not None
    if beat is None:
        return
    assert beat.get("at_turn") == 9
    assert "when" not in beat
    assert beat.get("sets", {}).get("signal_window_missed") is True
    say = beat.get("say", []) or []
    assert say and not (say[-1].get("when") if isinstance(say[-1], Mapping) else None)
    assert (say[0].get("when") or {}).get("friend_reached") is False
    text = " ".join(str(line.get("text", "")) for line in say if isinstance(line, Mapping)).casefold()
    assert not any(phrase in text for phrase in ("keys the signal", "gives the signal", "gave the signal"))


def test_3a_reunion_deferred_precedes_signal_recovery() -> None:
    """A missed window records a deferred reunion before the recovery beat gives the signal."""
    scene = _source_scene("3A")
    beats = scene.get("beats", []) or []
    reunion_index = next((index for index, beat in enumerate(beats) if beat.get("id") == "reunion_under_fire_3a"), None)
    recovery_index = next((index for index, beat in enumerate(beats) if beat.get("id") == "signal_recovery_3a"), None)

    assert reunion_index is not None
    assert recovery_index is not None
    if reunion_index is None or recovery_index is None:
        return
    reunion = beats[reunion_index]
    assert reunion_index < recovery_index
    assert reunion.get("at_turn") == 9
    assert (reunion.get("when") or {}) == {"signal_window_missed": True, "friend_reached": False}
    assert reunion.get("sets", {}).get("reunion_deferred") is True
    text = " ".join(str(line.get("text", "")) for line in reunion.get("say", []) or []).casefold()
    assert "$friend" in text and "longer one" in text


def test_3a_signal_recovery_keeps_the_two_block_cost_and_rewrites_the_signal_line() -> None:
    """Recovery still starts the uprising and seals two blocks while explicitly naming the two-block signal."""
    scene = _source_scene("3A")
    recovery = _beat(scene, "signal_recovery_3a")

    assert recovery is not None
    if recovery is None:
        return
    assert recovery.get("sets", {}).get("detention_uprising_started") is True
    assert recovery.get("sets", {}).get("blocks_sealed_late") is True
    text = " ".join(str(line.get("text", "")) for line in recovery.get("say", []) or []).casefold()
    assert "keys the signal" in text and "two blocks" in text
    nudge = _beat(scene, "signal_nudge_3a")
    assert nudge is not None
    if nudge is None:
        return
    assert nudge.get("at_turn") == 9


def test_3a_signal_recovery_storylet_is_textless_and_incident_observations_are_trimmed() -> None:
    """The missed-signal recovery is delivered by the beat, so its storylet has no text or claim observation."""
    scene = _source_scene("3A")
    reveal = next((item for item in scene.get("reveals", []) if item.get("storylet_id") == "SL-3A-K"), None)
    incident = next((item for item in scene.get("incidents", []) if item.get("id") == "i_3a_signal"), None)

    assert reveal is not None
    assert incident is not None
    if reveal is None or incident is None:
        return
    variants = reveal.get("variants", {}) or {}
    assert set(variants) == {"r1"}
    variant = variants.get("r1", {})
    assert "text" not in variant and "text_when" not in variant and "earn_when" not in variant
    assert "k_sl_3a_k_r1" not in (_match_scene("3A").get("claims", {}) or {})
    assert incident.get("reveal") == "sl_3a_c"
    assert incident.get("recovery") == "sl_3a_k"
    assert incident.get("missed_window") == "signal_window_3a"
    assert "k_sl_3a_k_r1" not in (incident.get("observed_by") or [])


def test_3a_new_cost_facts_and_downstream_additions_are_declared() -> None:
    """The three new 3A costs are declared and carried into the 3B entry and three 3C ending additions."""
    scene = _source_scene("3A")
    facts = scene.get("facts", {}) or {}
    assert {"friend_sighted", "official_left_behind", "reunion_deferred"} <= facts.keys()

    entry = next(
        (
            item
            for item in (_source_scene("3B").get("entry_additions", []) or [])
            if item.get("when") == ["official_left_behind"]
        ),
        None,
    )
    assert entry is not None and str(entry.get("text", "")).strip()

    additions = (_source_scene("3C").get("ending", {}) or {}).get("additions", []) or []
    for fact_id in ("official_left_behind", "reunion_deferred", "antagonist_framed_officials_known"):
        matching = [item for item in additions if fact_id in (item.get("when") or [])]
        assert matching and all(str(item.get("text", "")).strip() for item in matching)


def _source_texts(value: Any, *, path: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], str]]:
    if isinstance(value, str):
        return [(path, value)]
    if isinstance(value, Mapping):
        return [item for key, child in value.items() for item in _source_texts(child, path=(*path, str(key)))]
    if isinstance(value, list):
        return [item for index, child in enumerate(value) for item in _source_texts(child, path=(*path, str(index)))]
    return []


def test_3a_never_assigns_friend_code_authority_or_grants_codes_without_the_official() -> None:
    """3A never says the friend owns authorization, and every code-granting line names the senior official."""
    scene = _source_scene("3A")
    violations: list[str] = []
    for path, value in _source_texts(scene):
        if path[-1] == "id" or path[-1] == "storylet_id":
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", value):
            lowered = sentence.casefold()
            for person in ("$friend", "josephine"):
                for authority in ("gate code", "override code", "authorization code", "kept back"):
                    if person in lowered and authority in lowered:
                        person_index = lowered.index(person)
                        authority_index = lowered.index(authority)
                        if 0 <= authority_index - person_index <= 80:
                            violations.append("/".join(path))
    freeing = next((item for item in scene.get("reveals", []) if item.get("storylet_id") == "SL-3A-N"), None)
    assert freeing is not None
    if freeing is None:
        return
    freeing_text = " ".join(str(variant.get("text", "")) for variant in (freeing.get("variants", {}) or {}).values())
    assert "senior official" in freeing_text.casefold()
    assert "treatment-wing reader" in freeing_text.casefold()
    assert not violations

    for reveal_id in ("SL-3A-J", "SL-3A-N"):
        reveal = next((item for item in scene.get("reveals", []) if item.get("storylet_id") == reveal_id), None)
        assert reveal is not None
        if reveal is None:
            return
        variants = (reveal.get("variants", {}) or {}).values()
        for variant in variants:
            lines = [variant.get("says", ""), variant.get("text", "")]
            if any(token in str(line).casefold() for line in lines for token in ("code", "authoriz")):
                assert all("senior official" in str(line).casefold() for line in lines if line)


NEUTRAL_STATES = (
    pytest.param("S0", (), id="s0-nothing"),
    pytest.param("S1", ("friend_reached", "uprising_prepared"), id="s1-friend-and-uprising"),
    pytest.param(
        "S2",
        ("friend_reached", "uprising_prepared", "behavioral_experiments_known"),
        id="s2-experiments-known",
    ),
    pytest.param(
        "S3",
        ("friend_reached", "uprising_prepared", "behavioral_experiments_known", "official_believes"),
        id="s3-official-believes",
    ),
    pytest.param(
        "S4",
        (
            "friend_reached",
            "uprising_prepared",
            "behavioral_experiments_known",
            "official_believes",
            "military_override_codes_available",
            "override_codes_deadline_known",
            "antagonist_framed_officials_known",
            "official_freed_3a",
            "detention_lockdown_spreading",
            "blocks_sealed_late",
        ),
        id="s4-codes-held",
    ),
)


@pytest.mark.parametrize(("state_name", "facts"), NEUTRAL_STATES)
def test_neutral_staller_exits_3a_with_a_single_signal_and_the_right_cost(
    state_name: str, facts: tuple[str, ...]
) -> None:
    """Every starting state leaves 3A by turn sixteen with the uprising, one signal, and no false kept-code claim."""
    state, narration = _neutral_run(facts)
    text = " ".join(narration).casefold()
    codes_already_held = "military_override_codes_available" in facts

    assert state.current_scene_id != "3A"
    assert _fact(state, "military_override_codes_available")
    assert _fact(state, "blocks_sealed_late")
    assert text.count("keys the signal") == 1
    assert "gate code she kept back" not in text
    assert ("longer one" in text) is (state_name == "S0")
    assert _fact(state, "official_left_behind") is (not codes_already_held)
    runner = any("senior official" in turn.casefold() and "authorization" in turn.casefold() for turn in narration)
    assert runner is (not codes_already_held)


def test_3a_player_can_give_the_last_call_without_the_recovery_wording() -> None:
    """A freed official path can signal after the last call without Josephine's recovery wording."""
    facts = (
        "friend_reached",
        "uprising_prepared",
        "behavioral_experiments_known",
        "official_believes",
        "military_override_codes_available",
        "override_codes_deadline_known",
        "antagonist_framed_officials_known",
        "official_freed_3a",
    )
    state, engine, provider = _start_3a(facts)
    _run_neutral_turns(engine, provider, 10)
    assert state.current_scene_id == "3A"
    provider.selected = ("k_sl_3a_c_r1",)
    text = _selected_turn(engine, provider, "Give the signal on the radio.").casefold()

    assert _fact(state, "signal_given_by_player")
    assert _fact(state, "blocks_sealed_late")
    assert "keys the signal" not in text


def test_3a_player_can_scramble_to_the_signal_after_the_window_starts() -> None:
    """A late player signal still records agency and the official cost without using the recovery wording."""
    state, engine, provider = _start_3a(("friend_reached", "uprising_prepared"))
    _run_neutral_turns(engine, provider, 10)
    assert state.current_scene_id == "3A"
    provider.selected = ("k_sl_3a_c_r3",)
    text = _selected_turn(engine, provider, "Give the signal on the radio.").casefold()

    assert _fact(state, "detention_uprising_started")
    assert not _fact(state, "signal_given_by_player")
    assert _fact(state, "official_left_behind")
    assert "keys the signal" not in text


def test_3a_deferred_reunion_is_delivered_before_recovery_and_does_not_fire_a_reunion_storylet() -> None:
    """On the neutral path, the deferred-reunion line precedes recovery and the old reunion storylet stays unfired."""
    state, engine, provider = _start_3a()
    narration = _run_neutral_turns(engine, provider, 14)
    provider.selected = ()
    narration.append(join_narration(engine.turn(STALL_COMMAND).segments))
    text = " ".join(narration).casefold()

    assert "longer one" in text
    assert "keys the signal" in text
    assert text.index("longer one") < text.index("keys the signal")
    assert "SL-3A-A" not in state.fired_event_ids
    assert all("k_sl_3a_a_r1" not in record.reveal_ids for record in state.turn_records)
