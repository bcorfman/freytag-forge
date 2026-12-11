from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from storygame.runtime import draft_judge, draft_line, draft_pending
from storygame.runtime.contracts import NarrationSegment
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeSnapshot, RuntimeState
from storygame.story_package import StoryPackageError
from storygame.story_package.loader import load_story_package
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.convert_facts import convert_facts
from tests.story_source.helpers import copy_fixture, patch_source, require_story_source

ROOT = Path(__file__).parents[1]
LIGHTHOUSE = ROOT / "tests/fixtures/stories/lighthouse-keeper-discovery"
NUDGE = "Tom's bench looks like it deserves a closer search."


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


def _due_state(tmp_path: Path) -> RuntimeState:
    state = _state(tmp_path)
    state.turn_index = 1
    return state


def _run_nudge(state: RuntimeState, *, prose: str = "Ada studies the bench."):
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply(prose)}])
    result = run_draft_line(state, "Search the bench.", fake)
    return result, fake


def _has_fact(state: RuntimeState, predicate: str, subject: str = "story") -> bool:
    return Fact(predicate=predicate, subject=subject, value="true") in state.facts.asserted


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


def test_nudge_text_missing_delivery_field_forces_handoff(tmp_path: Path) -> None:
    package = _package_without_yaml_nudge(tmp_path)
    package = package.model_copy(
        update={"deliveries": (package.deliveries[0].model_copy(update={"nudge_text": None}),)}
    )
    state = RuntimeState.bootstrap(package)
    state.turn_index = 1
    fake = FakeModel([{"kind": "draft", "piece": 1, "reply": _reply()}])

    result = run_draft_line(state, "Search the bench.", fake)

    assert result.published.startswith("Ada finds the brass key and keeps it safe.")
    assert "Ada carries the lantern into the lamp room." in result.published
    assert _has_fact(state, "brass_key_found")
    assert state.current_scene_id == "1B"
    assert result.records[0].transition_cause == "forced"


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
    assert result.published.startswith("Ada finds the brass key. Ada finds the brass key.")
    assert NUDGE not in result.published
    assert "keeps it safe" not in result.published
