from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import storygame.runtime.entry_snapshots as snapshots_module
import storygame.story_source.lookup as story_lookup
from storygame.runtime.entry_seed import advance_state_to_scene
from storygame.runtime.entry_snapshots import (
    EntrySnapshotError,
    carry_in_report,
    check_entry_snapshots,
    load_entry_snapshot,
    main,
    state_from_snapshot,
    write_entry_snapshots,
)
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
STORY_ROOT = ROOT / "data" / "stories" / "continuity-initiative"
PACKAGE = load_story_package(STORY_ROOT)
SCENE_IDS = tuple(scene.metadata.scene_id for scene in PACKAGE.scenes)


@pytest.fixture(scope="module")
def canonical_entries():
    return snapshots_module._canonical_entries(PACKAGE)


def _copy_story(tmp_path: Path) -> Path:
    destination = tmp_path / "continuity-initiative"
    shutil.copytree(STORY_ROOT, destination)
    return destination


def _snapshots(root: Path) -> dict[str, dict[str, object]]:
    return {scene_id: load_entry_snapshot(root, scene_id) for scene_id in SCENE_IDS}


def test_the_fingerprint_is_stored_once_and_the_snapshots_do_not_carry_it(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)

    write_entry_snapshots(root)

    fingerprint = json.loads((root / "entry" / "fingerprint.json").read_text(encoding="utf-8"))
    assert set(fingerprint) == {"schema", "story_id", "source_fingerprint"}
    assert fingerprint["schema"] == 1
    assert fingerprint["story_id"] == PACKAGE.story_id
    assert isinstance(fingerprint["source_fingerprint"], str)
    assert all(
        "source_fingerprint" not in json.loads(path.read_text(encoding="utf-8"))
        for path in (root / "entry").glob("*.json")
        if path.name != "fingerprint.json"
    )


def test_loading_a_snapshot_merges_the_fingerprint_from_the_shared_file(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)

    snapshot = load_entry_snapshot(root, "1A")

    assert (
        snapshot["source_fingerprint"]
        == json.loads((root / "entry" / "fingerprint.json").read_text(encoding="utf-8"))["source_fingerprint"]
    )


def test_a_story_edit_changes_only_the_fingerprint_file_when_the_entry_state_is_unchanged(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    before = {
        path.name: path.read_bytes() for path in (root / "entry").glob("*.json") if path.name != "fingerprint.json"
    }
    old_fingerprint = (root / "entry" / "fingerprint.json").read_bytes()
    source = root / "source" / "story.yaml"
    source.write_text(source.read_text(encoding="utf-8") + "\n# source changed\n", encoding="utf-8")

    write_entry_snapshots(root)

    after = {
        path.name: path.read_bytes() for path in (root / "entry").glob("*.json") if path.name != "fingerprint.json"
    }
    assert after == before
    assert (root / "entry" / "fingerprint.json").read_bytes() != old_fingerprint


def test_committed_snapshots_report_the_case_branch_gate_and_list_optional_chains(
    capsys, monkeypatch, canonical_entries
) -> None:
    monkeypatch.setattr(snapshots_module, "_canonical_entries", lambda _package: canonical_entries)
    assert check_entry_snapshots(STORY_ROOT) == [
        "carry-in gate problem: scene 3A fact case_handed_over consumer k_sl_3a_j_r1 is not supplied"
    ]

    report = carry_in_report(PACKAGE, _snapshots(STORY_ROOT).values())
    optional_chains = [
        row for row in report if row["consumer_kind"] == "gate" and not row["consumer_required"] and not row["supplied"]
    ]
    assert len(optional_chains) == 4
    assert all(row["fact_id"] != "lemon_cake_calendar_read" for row in optional_chains)
    assert all(row["consumer_required"] is False for row in optional_chains)
    assert all(row["supplied"] is False for row in optional_chains)

    assert main(["check", "--story-root", str(STORY_ROOT)]) == 1
    assert capsys.readouterr().out == (
        "carry-in gate problem: scene 3A fact case_handed_over consumer k_sl_3a_j_r1 is not supplied\n"
        "optional chains not reachable from canonical entry\n"
        "carry-in gate: scene 1C fact emergency_water_label_read consumer SL-1C-E is not supplied\n"
        "carry-in gate: scene 1C fact emergency_water_label_read consumer k_sl_1c_e_r1 is not supplied\n"
        "carry-in gate: scene 2B fact loop_voice_heard consumer loop_voice_signed_2b is not supplied\n"
        "carry-in gate: scene 2B fact tech_left_in_open consumer tech_found_open_2b is not supplied\n"
    )


def test_entry_snapshot_runtime_does_not_import_http_layer() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import storygame.runtime.entry_snapshots; print('storygame.web_demo' in sys.modules)",
        ],
        cwd=ROOT,
        env={"PYTHONPATH": f"{ROOT}:{ROOT / 'packages' / 'worldkeeper' / 'src'}"},
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "False"


def test_regenerating_snapshots_twice_is_byte_identical(tmp_path: Path, monkeypatch, canonical_entries) -> None:
    root = _copy_story(tmp_path)
    monkeypatch.setattr(snapshots_module, "_canonical_entries", lambda _package: canonical_entries)

    paths = write_entry_snapshots(root)
    first = {path.name: path.read_bytes() for path in paths}
    write_entry_snapshots(root)

    assert first == {path.name: path.read_bytes() for path in paths}


def test_loader_package_is_identical_with_or_without_entry_directory(tmp_path: Path) -> None:
    with_entries = _copy_story(tmp_path)
    without_entries = tmp_path / "without-entry"
    shutil.copytree(STORY_ROOT, without_entries, ignore=shutil.ignore_patterns("entry"))

    assert load_story_package(with_entries) == load_story_package(without_entries)


def test_state_from_snapshot_matches_canonical_path_facts_and_world() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    for scene_id in SCENE_IDS:
        if scene_id != SCENE_IDS[0]:
            advance_state_to_scene(PACKAGE, state, scene_id, persona="canonical")
        snapshot = load_entry_snapshot(STORY_ROOT, scene_id)
        restored = state_from_snapshot(PACKAGE, snapshot, STORY_ROOT)
        assert restored.facts == state.facts
        assert world_for(PACKAGE, restored.facts).export_state() == world_for(PACKAGE, state.facts).export_state()
        world = world_for(PACKAGE, restored.facts)
        assert world.entry_problems(PACKAGE.world.protagonist_id, world.area(PACKAGE.world.protagonist_id)) == ()


def test_state_from_snapshot_uses_explicit_root_without_ambient_lookup(tmp_path: Path, monkeypatch) -> None:
    root = _copy_story(tmp_path)
    package = load_story_package(root)
    snapshot = load_entry_snapshot(root, "1A")
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()
    monkeypatch.chdir(unrelated)
    monkeypatch.setattr(story_lookup, "_REGISTERED", {})

    restored = state_from_snapshot(package, snapshot, root)
    assert restored.current_scene_id == "1A"

    source = root / "source" / "story.yaml"
    source.write_text(source.read_text(encoding="utf-8") + "\n# source changed\n", encoding="utf-8")
    edited_package = load_story_package(root)
    with pytest.raises(EntrySnapshotError, match="source_fingerprint"):
        state_from_snapshot(edited_package, snapshot, root)


def test_tampered_world_fact_is_reported_as_drift_with_entity_id(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    path = root / "entry" / "1B.json"
    snapshot = load_entry_snapshot(root, "1B")
    snapshot["world"]["facts"].append(
        {"predicate": "wk_hidden", "subject": "key_evidence", "object": None, "value": "true"}
    )
    snapshot.pop("source_fingerprint")
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    problems = check_entry_snapshots(root)

    assert any(problem == "DRIFT in scene 1B" for problem in problems)
    assert any("key_evidence" in problem for problem in problems)


def test_removed_story_fact_is_reported_as_drift(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    path = root / "entry" / "1A.json"
    snapshot = load_entry_snapshot(root, "1A")
    snapshot["story_facts"].pop()
    snapshot.pop("source_fingerprint")
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    problems = check_entry_snapshots(root)

    assert any(problem == "DRIFT in scene 1A" for problem in problems)
    assert any("story fact removed" in problem for problem in problems)


def test_source_edit_stales_every_snapshot_and_blocks_resume(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    package = load_story_package(root)
    old_snapshot = load_entry_snapshot(root, "1A")
    source = root / "source" / "story.yaml"
    source.write_text(source.read_text(encoding="utf-8") + "\n# source changed\n", encoding="utf-8")
    edited_package = load_story_package(root)

    problems = check_entry_snapshots(root)

    assert problems.count("stale entry fingerprint file") == 1
    with pytest.raises(EntrySnapshotError, match="source_fingerprint"):
        state_from_snapshot(edited_package, old_snapshot, root)
    assert package.story_id == edited_package.story_id


def test_hidden_held_item_in_snapshot_is_refused(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    snapshot = load_entry_snapshot(root, "1B")
    snapshot["world"]["facts"].append(
        {"predicate": "wk_hidden", "subject": "key_evidence", "object": None, "value": "true"}
    )
    with pytest.raises(EntrySnapshotError, match="held item key_evidence is hidden"):
        state_from_snapshot(load_story_package(root), snapshot, root)


def test_carry_in_report_has_shape_and_synthetic_fixture_detects_missing_supply() -> None:
    fixture = load_story_package(ROOT / "tests" / "fixtures" / "stories" / "lighthouse-keeper")
    scenes = {scene.metadata.scene_id for scene in fixture.scenes}
    fake_package = SimpleNamespace(
        world=fixture.world,
        knowledge=fixture.knowledge,
        scenes=fixture.scenes,
        storylet_routes=SimpleNamespace(storylets=()),
    )
    original_producers = snapshots_module.producers
    original_consumers = snapshots_module.consumers
    original_required_storylet_ids = snapshots_module.required_storylet_ids
    fact_id = fixture.world.facts[0]
    snapshots_module.producers = lambda _package, candidate: (
        [SimpleNamespace(kind="storylet realization", scene_id="1A")] if candidate == fact_id else []
    )
    snapshots_module.consumers = lambda _package, candidate: (
        [SimpleNamespace(kind="gate", record_id="next_gate", scene_id="1B")] if candidate == fact_id else []
    )
    snapshots_module.required_storylet_ids = lambda _package: frozenset()
    try:
        report = carry_in_report(
            fake_package,
            {scene_id: {"scene_id": scene_id, "story_facts": []} for scene_id in scenes},
        )
    finally:
        snapshots_module.producers = original_producers
        snapshots_module.consumers = original_consumers
        snapshots_module.required_storylet_ids = original_required_storylet_ids

    assert report == [
        {
            "scene_id": "1B",
            "fact_id": fact_id,
            "consumer_kind": "gate",
            "consumer_id": "next_gate",
            "consumer_required": False,
            "supplied": False,
            "producer_scenes": ["1A"],
        }
    ]


def test_required_synthetic_gate_still_fails_snapshot_check(tmp_path: Path, monkeypatch) -> None:
    root = _copy_story(tmp_path)

    monkeypatch.setattr(
        snapshots_module,
        "carry_in_report",
        lambda _package, _snapshots: [
            {
                "scene_id": "1B",
                "fact_id": "synthetic_fact",
                "consumer_kind": "gate",
                "consumer_id": "required_gate",
                "consumer_required": True,
                "supplied": False,
                "producer_scenes": ["1A"],
            }
        ],
    )

    problems = check_entry_snapshots(root)

    assert problems == ["carry-in gate problem: scene 1B fact synthetic_fact consumer required_gate is not supplied"]


def test_cli_write_succeeds_and_check_reports_the_case_branch_gate(
    tmp_path: Path, monkeypatch, canonical_entries, capsys
) -> None:
    root = _copy_story(tmp_path)
    monkeypatch.setattr(snapshots_module, "_canonical_entries", lambda _package: canonical_entries)

    assert main(["write", "--story-root", str(root)]) == 0
    capsys.readouterr()
    assert main(["check", "--story-root", str(root)]) == 1
    assert capsys.readouterr().out == (
        "carry-in gate problem: scene 3A fact case_handed_over consumer k_sl_3a_j_r1 is not supplied\n"
        "optional chains not reachable from canonical entry\n"
        "carry-in gate: scene 1C fact emergency_water_label_read consumer SL-1C-E is not supplied\n"
        "carry-in gate: scene 1C fact emergency_water_label_read consumer k_sl_1c_e_r1 is not supplied\n"
        "carry-in gate: scene 2B fact loop_voice_heard consumer loop_voice_signed_2b is not supplied\n"
        "carry-in gate: scene 2B fact tech_left_in_open consumer tech_found_open_2b is not supplied\n"
    )


def test_the_fingerprint_file_bytes_are_exactly_the_documented_json(tmp_path: Path) -> None:
    root = _copy_story(tmp_path)
    digest = hashlib.sha256()
    for path in sorted(
        path for path in root.rglob("*") if path.is_file() and path.relative_to(root).parts[0] != "entry"
    ):
        relative = path.relative_to(root)
        digest.update(relative.as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    expected = (
        json.dumps(
            {"schema": 1, "story_id": PACKAGE.story_id, "source_fingerprint": digest.hexdigest()},
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )

    write_entry_snapshots(root)

    assert (root / "entry" / "fingerprint.json").read_text(encoding="utf-8") == expected
