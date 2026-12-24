from __future__ import annotations

import shutil
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from storygame.runtime import draft_judge, draft_line, draft_nudge, draft_pending
from storygame.runtime.contracts import NarrationSegment
from storygame.runtime.draft_cue_wiring import build_draft_cue
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeSnapshot, RuntimeState
from storygame.story_package import StoryPackageError
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import FactDelivery, RouteOperation
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.convert_facts import convert_facts
from tests.story_source.helpers import copy_fixture, patch_source, require_story_source

ROOT = Path(__file__).parents[1]
LIGHTHOUSE = ROOT / "tests/fixtures/stories/lighthouse-keeper-discovery"
LIGHTHOUSE_INCIDENT = ROOT / "tests/fixtures/stories/lighthouse-incident"
NUDGE = "Tom's bench looks like it deserves a closer search."
SECOND_FACT = "lamp_oil_found"
SECOND_NUDGE = "The lamp oil waits beside the dark lantern."


def _reply(prose: str = "Ada studies the bench.", *, discovery: str | None = None) -> dict:
    return {
        "prose": prose,
        "attempt": {"about": ["bench"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": discovery,
    }


def _package_without_yaml_nudge(tmp_path: Path):
    root = tmp_path / "lighthouse-keeper-discovery"
    shutil.copytree(LIGHTHOUSE, root)
    handoffs = yaml.safe_load((root / "handoffs.yaml").read_text(encoding="utf-8"))
    handoffs["deliveries"][0].pop("nudge_text")
    (root / "handoffs.yaml").write_text(yaml.safe_dump(handoffs, sort_keys=False), encoding="utf-8")
    package = load_story_package(root)
    delivery = package.deliveries[0].model_copy(update={"nudge_text": NUDGE})
    return package.model_copy(update={"deliveries": (delivery,)})


def _state(tmp_path: Path) -> RuntimeState:
    state = RuntimeState.bootstrap(_package_without_yaml_nudge(tmp_path))
    state.active_event_ids.add("SL-1A-A")
    return state


def _early_state(tmp_path: Path) -> RuntimeState:
    package = _package_without_yaml_nudge(tmp_path)
    window = next(item for item in package.pacing.scenes if item.scene_id == "1A")
    pacing = package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"nudge_after_turns": 2, "handoff_after_turns": 4}),
                *(item for item in package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    state = RuntimeState.bootstrap(package.model_copy(update={"pacing": pacing}))
    state.active_event_ids.add("SL-1A-A")
    return state


def _incident_early_state() -> RuntimeState:
    package = load_story_package(LIGHTHOUSE_INCIDENT)
    delivery = package.deliveries[0].model_copy(update={"nudge_text": NUDGE})
    window = next(item for item in package.pacing.scenes if item.scene_id == "1A")
    pacing = package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"nudge_after_turns": 2, "handoff_after_turns": 4}),
                *(item for item in package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    return RuntimeState.bootstrap(package.model_copy(update={"deliveries": (delivery,), "pacing": pacing}))


def _due_state(tmp_path: Path) -> RuntimeState:
    state = _state(tmp_path)
    state.turn_index = 1
    return state


def test_nudge_deliveries_returns_none_when_no_delivery_is_eligible(tmp_path: Path):
    state = _due_state(tmp_path)
    state.staged_handoff_fact_ids = ("no_such_fact",)

    assert draft_nudge.nudge_deliveries(state, state.facts, "Ada waits.") is None


def _run_nudge(state: RuntimeState, *, prose: str = "Ada studies the bench."):
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(prose)}])
    result = run_draft_line(state, "Search the bench.", fake)
    return result, fake


def _has_fact(state: RuntimeState, predicate: str, subject: str = "story") -> bool:
    return Fact(predicate=predicate, subject=subject, value="true") in state.facts.asserted


def _multi_nudge_state(tmp_path: Path) -> RuntimeState:
    package = _package_without_yaml_nudge(tmp_path)
    second = FactDelivery(
        fact_id=SECOND_FACT,
        scene_id="1A",
        source_kind="observation",
        source_entity_id="ada",
        must_convey=(("lamp oil",), ("Ada finds",)),
        fallback_text="Ada finds the lamp oil and keeps it safe.",
        nudge_text=SECOND_NUDGE,
    )
    package = package.model_copy(update={"deliveries": (*package.deliveries, second)})
    window = next(item for item in package.pacing.scenes if item.scene_id == "1A")
    pacing = package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"handoff_after_turns": 99}),
                *(item for item in package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    package = package.model_copy(update={"pacing": pacing})
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.add("SL-1A-A")
    state.turn_index = 0
    state.staged_handoff_fact_ids = ("brass_key_found", SECOND_FACT)
    return state


def _draft_cue(state: RuntimeState):
    setup = deepcopy(state)
    setup.turn_index += 1
    engine = RuntimeEngine(setup, lambda _request: None)
    projection = engine.projector.project(setup, PLAYER_AUDIENCE, "")
    return build_draft_cue(setup, (), projection)[0]


def test_nudge_line_starts_at_nudge_turn_before_handoff_turn(tmp_path: Path) -> None:
    state = _early_state(tmp_path)

    before_nudge, _fake = _run_nudge(state)
    at_nudge, _fake = _run_nudge(state)

    assert before_nudge.published == "Ada studies the bench."
    assert NUDGE in at_nudge.published
    assert state.current_scene_id == "1A"
    assert state.staged_handoff_fact_ids == ()
    assert not _has_fact(state, "brass_key_found")
    assert at_nudge.records[0].transition_cause == "none"


def test_early_nudge_adds_no_line_and_no_jump_when_reply_conveys_the_words(tmp_path: Path) -> None:
    state = _early_state(tmp_path)
    delivery = state.package.deliveries[0].model_copy(update={"must_convey": (("bench",),)})
    state.package = state.package.model_copy(update={"deliveries": (delivery,)})
    state.turn_index = 1

    result, _fake = _run_nudge(state, prose="Ada studies the bench.")

    assert result.published == "Ada studies the bench."
    assert NUDGE not in result.published
    assert not _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1A"
    assert state.staged_handoff_fact_ids == ()


def test_early_nudge_skips_delivery_without_nudge_text_and_never_forces_jump(tmp_path: Path) -> None:
    state = _early_state(tmp_path)
    state.package = state.package.model_copy(
        update={"deliveries": (state.package.deliveries[0].model_copy(update={"nudge_text": None}),)}
    )
    state.turn_index = 1

    early, _fake = _run_nudge(state)
    before_handoff, _fake = _run_nudge(state)
    handoff, _fake = _run_nudge(state)

    assert early.published == "Ada studies the bench."
    assert before_handoff.published == "Ada studies the bench."
    assert handoff.published == "Ada studies the bench."
    assert state.current_scene_id == "1A"
    assert not _has_fact(state, "brass_key_found")
    assert handoff.records[0].transition_cause == "none"


def test_early_nudge_waits_while_incident_open() -> None:
    state = _incident_early_state()
    state.turn_index = 1

    result, _fake = _run_nudge(state)

    assert result.published == "Ada studies the bench."
    assert NUDGE not in result.published
    assert state.current_scene_id == "1A"
    assert state.staged_handoff_fact_ids == ()
    assert not _has_fact(state, "brass_key_found")


def test_early_nudge_with_no_eligible_deliveries_does_not_select_a_nudge(tmp_path: Path) -> None:
    state = _early_state(tmp_path)
    state.turn_index = 1
    state.staged_handoff_fact_ids = ("missing_delivery",)

    assert draft_nudge.nudge_deliveries(state, state.facts.clone(), "Ada studies the bench.") is None


def test_early_nudge_now_cue_only_on_a_turn_that_adds_a_line(tmp_path: Path) -> None:
    state = _early_state(tmp_path)
    window = next(item for item in state.package.pacing.scenes if item.scene_id == "1A")
    pacing = state.package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"nudge_after_turns": 5, "handoff_after_turns": 7}),
                *(item for item in state.package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    state.package = state.package.model_copy(update={"pacing": pacing})
    state.turn_index = 4

    early_cue = _draft_cue(state)
    _run_nudge(state)
    quiet_cue = _draft_cue(state)

    assert early_cue is None
    assert quiet_cue is not None
    assert quiet_cue["kind"] in {"goal", "pressure"}


def test_old_turn_path_still_stages_handoff_only_at_handoff_turn(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state = _early_state(tmp_path)
    staged_at_turn: dict[int, tuple[str, ...]] = {}
    original_activate_pacing = RuntimeEngine._activate_pacing

    def capture_staging(self, *args, **kwargs):
        original_activate_pacing(self, *args, **kwargs)
        if self.state.current_scene_id == "1A" and self.state.turn_index in {2, 4}:
            staged_at_turn[self.state.turn_index] = self.state.staged_handoff_fact_ids

    monkeypatch.setattr(RuntimeEngine, "_activate_pacing", capture_staging)
    engine = RuntimeEngine(
        state,
        lambda _input: {"segments": [NarrationSegment(kind="narration", text="Ada studies the bench.").model_dump()]},
    )

    engine.turn("Wait.")
    assert state.staged_handoff_fact_ids == ()
    engine.turn("Wait again.")
    assert state.staged_handoff_fact_ids == ()
    engine.turn("Wait once more.")
    assert state.staged_handoff_fact_ids == ()
    engine.turn("Wait at the handoff.")

    assert staged_at_turn[2] == ()
    assert staged_at_turn[4] == ("brass_key_found",)


def test_one_nudge_line_per_turn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    monkeypatch.setattr(RuntimeEngine, "_ranked_cue_fact_ids", lambda _self: (SECOND_FACT, "brass_key_found"))

    result, _fake = _run_nudge(state)

    assert result.published == f"Ada studies the bench. {SECOND_NUDGE}"
    assert NUDGE not in result.published
    assert _has_fact(state, "handoff_nudged", SECOND_FACT)
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")
    assert state.current_scene_id == "1A"


def test_nudge_quiet_turn_between_lines(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    monkeypatch.setattr(RuntimeEngine, "_ranked_cue_fact_ids", lambda _self: ("brass_key_found", SECOND_FACT))

    first, _fake = _run_nudge(state)
    quiet, _fake = _run_nudge(state, prose="Ada waits beside the bench.")
    third, _fake = _run_nudge(state, prose="Ada studies the lantern.")

    assert NUDGE in first.published
    assert SECOND_NUDGE not in first.published
    assert quiet.published == "Ada waits beside the bench."
    assert quiet.records[0].transition_cause == "none"
    assert state.current_scene_id == "1A"
    assert SECOND_NUDGE in third.published


def test_unearnable_delivery_adds_no_line_and_no_forced_jump(tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    state.staged_handoff_fact_ids = (SECOND_FACT,)
    delivery = next(item for item in state.package.deliveries if item.fact_id == SECOND_FACT)
    closed = delivery.model_copy(
        update={
            "costs": (RouteOperation(op="assert", fact_id="scene_1a_entry_known", value=True),),
        }
    )
    state.package = state.package.model_copy(update={"deliveries": (state.package.deliveries[0], closed)})

    result, _fake = _run_nudge(state)

    assert result.published == "Ada studies the bench."
    assert state.current_scene_id == "1A"
    assert not _has_fact(state, "handoff_nudged", SECOND_FACT)


def test_already_conveyed_words_are_not_nudged(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    monkeypatch.setattr(RuntimeEngine, "_ranked_cue_fact_ids", lambda _self: ("brass_key_found", SECOND_FACT))

    result, _fake = _run_nudge(state, prose="Ada finds the brass key.")

    assert NUDGE not in result.published
    assert SECOND_NUDGE in result.published
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")
    assert _has_fact(state, "handoff_nudged", SECOND_FACT)
    assert state.current_scene_id == "1A"


def test_nudge_now_only_on_a_turn_that_adds_a_line(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    window = next(item for item in state.package.pacing.scenes if item.scene_id == "1A")
    pacing = state.package.pacing.model_copy(
        update={
            "scenes": (
                window.model_copy(update={"handoff_after_turns": 99}),
                *(item for item in state.package.pacing.scenes if item.scene_id != "1A"),
            )
        }
    )
    state.package = state.package.model_copy(update={"pacing": pacing})
    state.turn_index = 4
    monkeypatch.setattr(RuntimeEngine, "_ranked_cue_fact_ids", lambda _self: ("brass_key_found", SECOND_FACT))

    assert _draft_cue(state) is None
    _run_nudge(state)

    quiet_cue = _draft_cue(state)

    assert quiet_cue is not None
    assert quiet_cue["kind"] in {"goal", "pressure"}


def test_nudge_spacing_survives_restore(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    monkeypatch.setattr(RuntimeEngine, "_ranked_cue_fact_ids", lambda _self: ("brass_key_found", SECOND_FACT))
    _run_nudge(state)

    store = RuntimeStateSqliteStore(tmp_path / "nudge-spacing.sqlite")
    store.save("nudge", state)
    restored = store.load("nudge", state.package)
    result, _fake = _run_nudge(restored, prose="Ada waits beside the bench.")

    assert result.published == "Ada waits beside the bench."
    assert SECOND_NUDGE not in result.published
    assert restored.current_scene_id == "1A"


def test_nudge_text_timer_due_keeps_reply_and_scene(tmp_path: Path) -> None:
    state = _due_state(tmp_path)

    result, _fake = _run_nudge(state)

    assert result.published == f"Ada studies the bench. {NUDGE}"
    assert not _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1A"
    assert result.records[0].transition_cause == "none"


def test_nudge_text_next_due_turn_does_not_repeat(tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    first, _fake = _run_nudge(state)
    second, _fake = _run_nudge(state, prose="Ada checks the dust around the bench.")

    assert first.published.count(NUDGE) == 1
    assert NUDGE not in second.published
    assert not _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1A"
    assert second.records[0].transition_cause == "none"


def test_new_turn_never_forces_a_delivery_without_a_nudge_line(tmp_path: Path) -> None:
    package = _package_without_yaml_nudge(tmp_path)
    package = package.model_copy(
        update={"deliveries": (package.deliveries[0].model_copy(update={"nudge_text": None}),)}
    )
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])

    result = run_draft_line(state, "Search the bench.", fake)

    assert result.published == "Ada studies the bench."
    assert "Ada finds the brass key and keeps it safe." not in result.published
    assert "Ada carries the lantern into the lamp room." not in result.published
    assert not _has_fact(state, "brass_key_found")
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")
    assert state.current_scene_id == "1A"
    assert result.records[0].transition_cause == "none"


def test_new_turn_waits_for_an_unconveyed_delivery_without_a_nudge_line_and_nudges_the_one_with_a_line(
    tmp_path: Path,
) -> None:
    state = _multi_nudge_state(tmp_path)
    state.package = state.package.model_copy(
        update={
            "deliveries": (
                state.package.deliveries[0],
                state.package.deliveries[1].model_copy(update={"nudge_text": None}),
            )
        }
    )

    result, _fake = _run_nudge(state, prose="Ada studies the bench.")

    assert result.published == "Ada studies the bench. " + NUDGE
    assert result.published.count(NUDGE) == 1
    assert _has_fact(state, "handoff_nudged", "brass_key_found")
    assert not _has_fact(state, "handoff_nudged", SECOND_FACT)
    assert not _has_fact(state, "brass_key_found")
    assert not _has_fact(state, SECOND_FACT)
    assert state.current_scene_id == "1A"


def test_new_turn_moves_when_the_reply_conveys_a_delivery_that_has_no_nudge_line(tmp_path: Path) -> None:
    package = _package_without_yaml_nudge(tmp_path)
    package = package.model_copy(
        update={"deliveries": (package.deliveries[0].model_copy(update={"nudge_text": None}),)}
    )
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1

    result, _fake = _run_nudge(state, prose="Ada finds the brass key.")

    assert result.published.startswith("Ada finds the brass key.")
    assert _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1B"
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")


def test_new_turn_all_deliveries_without_a_nudge_line_add_no_nudge_text(tmp_path: Path) -> None:
    state = _multi_nudge_state(tmp_path)
    state.package = state.package.model_copy(
        update={
            "deliveries": tuple(
                delivery.model_copy(update={"nudge_text": None}) for delivery in state.package.deliveries
            )
        }
    )

    result, _fake = _run_nudge(state, prose="Ada studies the bench.")

    assert result.published == "Ada studies the bench."
    assert NUDGE not in result.published
    assert SECOND_NUDGE not in result.published
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")
    assert not _has_fact(state, "handoff_nudged", SECOND_FACT)
    assert not any(fact.predicate == "handoff_nudge_turn" for fact in state.facts.asserted)


def test_nudge_conveyed_reply_is_not_nudged_and_moves_normally(tmp_path: Path) -> None:
    state = _due_state(tmp_path)

    result, _fake = _run_nudge(state, prose="Ada finds the brass key.")

    assert result.published == (
        "Ada finds the brass key. Ada carries the lantern into the lamp room. Ada reaches the lamp room."
    )
    assert NUDGE not in result.published
    assert _has_fact(state, "brass_key_found")
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")
    assert state.current_scene_id == "1B"


def test_nudge_conveyed_one_group_is_nudged_without_commit(tmp_path: Path) -> None:
    state = _due_state(tmp_path)

    result, _fake = _run_nudge(state, prose="The brass key is on the bench.")

    assert result.published == f"The brass key is on the bench. {NUDGE}"
    assert not _has_fact(state, "brass_key_found")
    assert _has_fact(state, "handoff_nudged", "brass_key_found")
    assert state.current_scene_id == "1A"


def test_nudge_conveyed_no_groups_is_nudged_without_commit(tmp_path: Path) -> None:
    state = _due_state(tmp_path)

    result, _fake = _run_nudge(state, prose="Ada studies the bench.")

    assert result.published == f"Ada studies the bench. {NUDGE}"
    assert not _has_fact(state, "brass_key_found")
    assert _has_fact(state, "handoff_nudged", "brass_key_found")
    assert state.current_scene_id == "1A"


def test_nudge_text_fact_survives_snapshot_and_save_round_trip(tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    _run_nudge(state)
    snapshot = RuntimeSnapshot.model_validate_json(state.snapshot().model_dump_json())
    restored = RuntimeState.bootstrap(state.package)
    restored.restore_snapshot(snapshot)

    store = RuntimeStateSqliteStore(tmp_path / "nudge.sqlite")
    store.save("nudge", state)
    loaded = store.load("nudge", state.package)

    assert _has_fact(restored, "handoff_nudged", "brass_key_found")
    assert _has_fact(loaded, "handoff_nudged", "brass_key_found")


def test_nudge_text_fact_rolls_back_on_rejected_turn(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    monkeypatch.setattr(draft_line, "composed_line_rejected", lambda *_args: True)

    result, _fake = _run_nudge(state)

    assert result.records[0].stop == "composed_rejected"
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")


def test_nudge_text_fact_rolls_back_on_warning_go_back(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    monkeypatch.setattr(draft_judge, "_warning_required", lambda *_args: True)
    monkeypatch.setattr(
        draft_pending,
        "_warning_parts",
        lambda *_args: (["dependency"], [], None, ["brass_key_found"]),
    )

    result, _fake = _run_nudge(state)
    assert result.records[0].stop == "warning"
    assert not _has_fact(state, "handoff_nudged", "brass_key_found")

    resolve_draft_warning(state, "go_back")

    assert not _has_fact(state, "handoff_nudged", "brass_key_found")


def test_nudge_text_old_engine_path_still_forces(tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    engine = RuntimeEngine(
        state,
        lambda _input: {"segments": [NarrationSegment(kind="narration", text="Ada studies the bench.").model_dump()]},
    )

    result = engine.turn("Search the bench.")

    assert result.segments[0].text == "Ada finds the brass key and keeps it safe."
    assert _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1B"


def test_nudge_text_loader_source_validator_and_convert_round_trip(tmp_path: Path) -> None:
    package = load_story_package(LIGHTHOUSE)
    assert package.deliveries[0].nudge_text == NUDGE

    source_root = copy_fixture("mini_ok", tmp_path)
    patch_source(source_root, "scenes/1A.yaml", "facts.continuity_initiative_known.delivery.nudge_text", NUDGE)
    assert require_story_source().check_source_tree(source_root) == []
    compiled = compile_source_tree(source_root)
    converted = convert_facts(compiled)
    assert converted.scene_docs["1A"]["facts"]["continuity_initiative_known"]["delivery"]["nudge_text"] == NUDGE

    patch_source(source_root, "scenes/1A.yaml", "facts.continuity_initiative_known.delivery.nudge_text", " ")
    diagnostics = require_story_source().check_source_tree(source_root)
    assert any(diagnostic.field == "nudge_text" for diagnostic in diagnostics)

    handoffs = yaml.safe_load((LIGHTHOUSE / "handoffs.yaml").read_text(encoding="utf-8"))
    handoffs["deliveries"][0]["nudge_text"] = " "
    broken = tmp_path / "broken-lighthouse"
    shutil.copytree(LIGHTHOUSE, broken)
    (broken / "handoffs.yaml").write_text(yaml.safe_dump(handoffs, sort_keys=False), encoding="utf-8")
    with pytest.raises(StoryPackageError):
        load_story_package(broken)


def test_nudge_text_normal_search_earns_fact_and_moves_normally(tmp_path: Path) -> None:
    state = _due_state(tmp_path)
    _run_nudge(state)
    fake = FakeModel(
        [
            {"kind": "draft", "piece": 1, "reply": _reply("Ada finds the brass key.", discovery="o:k_find_key")},
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": "yes", "conflicts": []},
            },
        ]
    )

    result = run_draft_line(state, "Search the bench.", fake)

    assert _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1B"
    assert result.published.startswith("Ada finds the brass key. Ada carries the lantern into the lamp room.")
    assert NUDGE not in result.published
    assert "keeps it safe" not in result.published
