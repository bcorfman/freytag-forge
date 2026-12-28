from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from storygame import audit, audit_budget, story_cli
from storygame.runtime import sync_derived
from storygame.story_package import authoring_view
from storygame.story_source import c_world, identity, lookup
from storygame.story_source.reader import read_source_tree
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
SOURCE_ROOT = ROOT / "data/stories/continuity-initiative/source"
PACKAGE_ROOT = ROOT / "data/stories/continuity-initiative"


def test_sync_derived_schema_hash_and_shard_durations_steps(tmp_path, monkeypatch, capsys):
    schema_test = tmp_path / "test_package_view_scope.py"
    schema_test.write_text((ROOT / "tests/test_package_view_scope.py").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(sync_derived, "SCHEMA_TEST", schema_test)

    schema_output = sync_derived._schema_hash(tmp_path)
    assert list(schema_output) == [tmp_path / "tests/test_package_view_scope.py"]
    schema_target = tmp_path / "tests/test_package_view_scope.py"
    assert b'EXPECTED_SCHEMA_HASH = "' in schema_output[schema_target]

    manifest = tmp_path / "tests/shard_durations.json"
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({"version": 1, "files": {"tests/old.py": 1.0}}), encoding="utf-8")
    monkeypatch.setattr(
        sync_derived.shutil,
        "copy2",
        lambda source, destination: Path(destination).write_bytes(b"staged"),
    )
    monkeypatch.setattr(sync_derived, "build_shard_durations", lambda root, reports: {manifest: str(reports).encode()})
    from scripts import regen_shard_durations as regen

    monkeypatch.setattr(regen, "main", lambda *args, **kwargs: 0)
    monkeypatch.setattr(
        regen,
        "load_payload",
        lambda path: {"tests/old.py": 1.0} if Path(path) == manifest else {"tests/new.py": 2.5},
    )
    output = sync_derived._shard_durations(tmp_path)
    assert output == {manifest: b"{'tests/new.py': 2.5}"}

    path = tmp_path / "status.txt"
    path.write_bytes(b"old")
    assert sync_derived.run(tmp_path, steps=(sync_derived.Step("rewrite", lambda _: {path: b"new"}),)) == 0
    assert sync_derived.run(tmp_path, check=True, steps=(sync_derived.Step("mismatch", lambda _: {path: b"old"}),)) == 1
    assert capsys.readouterr().out.splitlines() == [
        "rewrite: wrote 1 file(s)",
        "mismatch: STALE 1 file(s): " + str(path),
    ]


def test_sync_derived_entry_snapshots_and_coverage_ledger_steps(tmp_path, monkeypatch, capsys):
    story_root = tmp_path / "story"
    story_root.mkdir()
    (story_root / "entry").mkdir()
    (story_root / "story.yaml").write_text("story: test\n", encoding="utf-8")
    monkeypatch.setattr(sync_derived, "STORY_ROOT", story_root)

    def write_snapshots(staged):
        (staged / "entry" / "snapshot.json").write_text("snapshot", encoding="utf-8")

    monkeypatch.setattr("storygame.runtime.entry_snapshots.write_entry_snapshots", write_snapshots)
    snapshots = sync_derived._entry_snapshots(tmp_path)
    assert snapshots == {tmp_path / "data/stories/continuity-initiative/entry/snapshot.json": b"snapshot"}

    from scripts.qualification import coverage_ledger

    def write_ledger(argv):
        Path(argv[1]).write_text("# Ledger\n", encoding="utf-8")
        return 0

    monkeypatch.setattr(coverage_ledger, "main", write_ledger)
    ledger = sync_derived._coverage_ledger(tmp_path)
    assert ledger == {tmp_path / ".plans/qualification/coverage-ledger.md": b"# Ledger\n"}

    called = []
    monkeypatch.setattr(sync_derived, "run", lambda *, check: called.append(check) or 1)
    assert sync_derived.main(["--check"]) == 1
    assert called == [True]
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("as_json", "report", "expected", "exit_code"),
    [
        (False, SimpleNamespace(changed=[("claim", "aliases")], mismatches=[]), "changed: 1A claim.aliases\n", 0),
        (True, SimpleNamespace(changed=[], mismatches=["mismatch"]), '{"scene": "1A", "mismatch": "mismatch"}\n', 1),
    ],
)
def test_story_cli_lock_reports_and_exits(monkeypatch, capsys, as_json, report, expected, exit_code):
    class FakeLock:
        @staticmethod
        def lock_scene(root, scene, *, adopt):
            assert scene == "1A"
            return report

    monkeypatch.setattr(story_cli, "_lock_module", lambda: FakeLock)
    argv = ["--story", "continuity-initiative"] + (["--json"] if as_json else []) + ["lock", "1A"]
    assert story_cli.main(argv) == exit_code
    assert capsys.readouterr().out == expected


@pytest.mark.parametrize(
    ("helper", "identifier", "expected"),
    [
        (lookup._source_beat, "patrol_leaves_1a", "patrol_leaves_1a"),
        (lookup._source_exit_scene, "t_1a_1b", "1A"),
        (lookup._source_outline, "1A.1", sw("$friend.first Is Gone")),
        (
            lookup._source_ending,
            "story",
            sw(
                "The emergency speakers crackle, and the calm voice of the emergency statement comes through, the one "
                "that signs off as the acting coordinator of the federal emergency response, breath in the same place "
                "and all. \u201cResidents are reminded that the broadcast chamber is closed. Do not return to the "
                "broadcast chamber.” Then $theorist.first, hoarse, coughing on the fumes from the"
                " scorched relay housing: "
                "“That's not $antagonist.first... that's me. He breathes on schedule... I'm breat"
                "hing whenever I can get it... "
                "I'm not kidding about the chamber, $player.first. Everyone does what that dumb v"
                "oice says... so I made it say "
                "something decent once. $friend.first... hold on to her. Go up... Find out what h"
                "ome means now... and tell me "
                "about it someday.\u201d Then his voice falls silent. "
                "Dawn finds $friend.first alive and $player.first reunited with her. The captives"
                " are out. $theorist.first was last seen "
                "holding the relay, and no one knows what happened to him. $antagonist.first is s"
                "till out there. Their old lives "
                "are gone."
            ),
        ),
        (lookup._source_entity, "friend_home", sw("$friend.first's house")),
        (lookup._source_outcome, "i_1c_freight_transfer/reach_her", "reach_her"),
    ],
)
def test_lookup_source_helpers_return_the_address_text(helper, identifier, expected):
    tree, diagnostics = read_source_tree(SOURCE_ROOT)
    assert diagnostics == []
    result = helper(tree, identifier)
    if helper is lookup._source_exit_scene:
        actual = result
    elif helper is lookup._source_ending:
        actual = result["text"]
    elif helper is lookup._source_entity:
        actual = result["name"]
    elif helper is lookup._source_outcome:
        actual = result["id"]
    elif helper is lookup._source_outline:
        actual = result["title"]
    else:
        actual = result["id"]
    assert actual == expected


def test_identity_model_ids_lists_the_declared_models():
    def record(identifier):
        return SimpleNamespace(id=identifier)

    package = SimpleNamespace(
        fact_ids={"fact_a"},
        knowledge=SimpleNamespace(facts=[record("fact_b")], knowledge={"claim_a": object()}),
        world=SimpleNamespace(
            locations=[record("place_a")],
            npcs=[record("npc_a")],
            groups=[record("group_a")],
            items=[record("item_a")],
            kinds=[record("kind_a")],
            props=[record("prop_a")],
        ),
        storylets=[record("storylet_a")],
        incidents=[record("incident_a")],
        scenes=[SimpleNamespace(beats=[record("beat_a")], metadata=SimpleNamespace(transition_ids=("exit_a",)))],
        storylet_routes=[SimpleNamespace(realizations=[record("realization_a")])],
    )
    assert identity._model_ids(package) == {
        "fact": frozenset({"fact_a"}),
        "claim": frozenset({"claim_a"}),
        "storylet": frozenset({"storylet_a"}),
        "incident": frozenset({"incident_a"}),
        "entity": frozenset({"place_a", "npc_a", "group_a", "item_a", "kind_a", "prop_a"}),
        "beat": frozenset({"beat_a"}),
        "outline": frozenset({"beat_a"}),
        "realization": frozenset({"realization_a"}),
        "exit": frozenset({"exit_a"}),
    }


def test_c_world_build_deliveries_builds_each_delivery(monkeypatch):
    built = []

    class FakeDelivery:
        @classmethod
        def model_validate(cls, data):
            return cls(**data)

        def __init__(self, **data):
            built.append(data)
            self.__dict__.update(data)

    monkeypatch.setattr(c_world, "FactDelivery", FakeDelivery)
    scenes = [("1A", {"facts": {"fact_a": {}}}), ("1B", {"facts": {"fact_b": {}}})]
    facts = [
        ("fact_a", {"delivery": {"source_kind": "observation", "fallback_text": "A", "costs": {"fact_b": True}}}),
        ("fact_b", {"delivery": {"source_kind": "message", "scene": "1C", "fallback_text": "B"}}),
        ("ignored", {}),
    ]
    result = c_world.build_deliveries(scenes, facts)
    assert [delivery.__dict__ for delivery in result] == built
    assert [item["fact_id"] for item in built] == ["fact_a", "fact_b"]
    assert built[0]["scene_id"] == "1A"
    assert built[1]["scene_id"] == "1C"
    assert built[0]["costs"][0].fact_id == "fact_b"


def test_audit_mains_print_their_reports(monkeypatch, tmp_path, capsys):
    report = {"findings": [], "scenes": ["1A"]}
    monkeypatch.setattr(audit, "audit_package", lambda root: report)
    monkeypatch.setattr(sys, "argv", ["audit", str(tmp_path)])
    assert audit.main() == 0
    assert capsys.readouterr().out.splitlines()[0] == "{"

    rows = [{"scene_id": "1A", "entry_narration_chars": 1, "narration_chars": 2, "narration_chars_all_alternates": 3}]
    monkeypatch.setattr(audit_budget, "report", lambda package: rows)
    assert audit_budget.main(["--package", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "scene  entry chars  deep chars  all-alternates chars  over 6500"


def test_authoring_view_main_writes_its_view(tmp_path, capsys):
    output = tmp_path / "view.json"
    assert authoring_view._main([str(PACKAGE_ROOT), "--out", str(output)]) == 0
    assert capsys.readouterr().out == ""
    rendered = output.read_text(encoding="utf-8")
    assert rendered.startswith("{\n")
    assert set(json.loads(rendered)) == {"knowledge", "pacing", "handoffs", "routes", "frames", "variables"}
