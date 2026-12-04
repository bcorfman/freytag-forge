from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest
import yaml

from bench.core import resolve_variation
from scripts.ringer.stage7 import three_c_recall_replay as replay
from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import load_legacy_story_package
from storygame.story_source.lookup import story_text
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw, sw_frozen, sw_frozen_data

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "data/stories/continuity-initiative"

LEGACY_PACKAGE = ROOT / "tests/fixtures/continuity_initiative_pre_3c_adoption"


@pytest.fixture(autouse=True)
def _frozen_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    original_recorded_request = replay.recorded_request
    original_broadcast_strings = replay._broadcast_strings
    original_old_c1 = replay.OLD_C1
    original_old_c1_trace = replay.OLD_C1_TRACE
    original_c2_text = replay.C2_TEXT

    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda path: resolve_variation(sw_frozen_data(json.loads(Path(path).read_text(encoding="utf-8"))), Path(path)),
    )
    monkeypatch.setattr(replay, "recorded_request", lambda: sw_frozen_data(original_recorded_request()))
    monkeypatch.setattr(
        replay,
        "_broadcast_strings",
        lambda: tuple(sw_frozen(value) for value in original_broadcast_strings()),
    )
    monkeypatch.setattr(replay, "OLD_C1", sw_frozen(original_old_c1))
    monkeypatch.setattr(replay, "OLD_C1_TRACE", sw_frozen(original_old_c1_trace))
    monkeypatch.setattr(replay, "C2_TEXT", sw_frozen(original_c2_text))


def _compiled_package_and_state(root: Path, scene_id: str) -> tuple[object, RuntimeState]:
    package = load_compiled_copy(root)
    scene = next(scene for scene in package.scenes if scene.metadata.scene_id == scene_id)
    state = RuntimeState(package=package, current_scene_id=scene_id, phase=scene.metadata.freytag_phase)
    state._assert_scene_entry_fact(scene_id)
    world_for(package, state.facts).seed()
    apply_scene_placements(package, state.facts, scene_id)
    apply_world_effects(package, state.facts)
    return package, state


def _patched_variation(tmp_path: Path, claim_id: str, statement: str) -> dict[str, str]:
    root = tmp_path / "continuity-initiative-legacy"
    if not root.exists():
        shutil.copytree(LEGACY_PACKAGE, root)
    path = root / "knowledge.yaml"
    text = path.read_text(encoding="utf-8")
    records = yaml.safe_load(text)
    old = next(item["statement"] for item in records["knowledge"] if item["id"] == claim_id)
    encoded_statement = statement.replace("'", "''")
    if text.count(old) == 1:
        path.write_text(text.replace(old, encoded_statement, 1), encoding="utf-8")
    else:
        assert text.count(encoded_statement) == 1
    load_legacy_story_package(root)
    return {"_package_path": str(root)}


def _legacy_state_3c(*, turn_index: int = 0) -> RuntimeState:
    package = load_legacy_story_package(LEGACY_PACKAGE)
    state = RuntimeState(package=package, current_scene_id="3C", phase="resolution")
    state._assert_scene_entry_fact("3C")
    for fact_id in ("broadcast_started", "theorist_confession_available", "detention_locations_secured"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.turn_index = turn_index
    return state


def _legacy_provider(package, knowledge_id: str):
    knowledge = package.knowledge_indexes.by_id[knowledge_id]
    text = knowledge.delivery_text or knowledge.statement
    return lambda _command: {
        "segments": [{"kind": "narration", "text": text, "grounding_ids": [knowledge_id]}],
        "selected_knowledge_ids": [knowledge_id],
    }


def _legacy_reveal(engine: RuntimeEngine, package, knowledge_id: str, command: str) -> None:
    engine.provider = _legacy_provider(package, knowledge_id)
    engine.turn(command)
    engine._activate_pacing()  # noqa: SLF001 - inspect the next staged cue.


def _legacy_finish_a_and_b() -> tuple[object, RuntimeEngine]:
    package = load_legacy_story_package(LEGACY_PACKAGE)
    engine = RuntimeEngine(_legacy_state_3c(), _legacy_provider(package, "k_sl_3c_a_r1"))
    _legacy_reveal(engine, package, "k_sl_3c_a_r1", "Send the evidence package.")
    _legacy_reveal(
        engine, package, "k_sl_3c_b_r1", sw("Take the Portable $evidence_backup.noun from $executive.first.")
    )
    return package, engine


def _hashes(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()
    }


def test_variation_replaces_c1_once_and_loads_with_real_loader(tmp_path: Path) -> None:
    original_root = compiled_story_copy(tmp_path / "original")
    package, _ = _compiled_package_and_state(original_root, "3C")
    old_statement = package.knowledge_indexes.by_id["k_sl_3c_c_r1"].statement
    assert sum(item.statement.count(old_statement) for item in package.knowledge.knowledge) == 1
    root = compiled_story_copy(tmp_path)
    patch_source(root / "source", "scenes/3C.yaml", "reveals[sl_3c_c].variants.r1.says", replay.NEW_C1)
    package, _ = _compiled_package_and_state(root, "3C")
    assert package.knowledge_indexes.by_id["k_sl_3c_c_r1"].statement == replay.NEW_C1


def test_variation_changes_only_scene_file(tmp_path: Path) -> None:
    root = compiled_story_copy(tmp_path)
    patch_source(root / "source", "scenes/3C.yaml", "reveals[sl_3c_c].variants.r1.says", replay.NEW_C1)
    shipped = _hashes(PACKAGE / "source")
    loaded = _hashes(root / "source")
    assert {key: value for key, value in loaded.items() if key != "scenes/3C.yaml"} == {
        key: value for key, value in shipped.items() if key != "scenes/3C.yaml"
    }


def test_frozen_arms_have_three_c1_replacements_and_preserve_other_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda _path: _patched_variation(tmp_path, "k_sl_3c_c_r1", replay.NEW_C1),
    )
    pump, recall, count = replay.build_requests()
    assert pump == replay.recorded_request()
    assert count == 3
    assert pump["system"] == recall["system"]
    assert pump["user"].split("\nTHINGS:", 1)[0].count(replay.OLD_C1) == 1
    constraints = pump["user"].split("\nCONSTRAINTS:\n", 1)[1].split("\nPLAYER:\n", 1)[0]
    assert constraints.count(replay.OLD_C1) == 2
    assert recall["user"].count(replay.NEW_C1) == 3
    assert replay.OLD_C1_TRACE not in recall["user"]
    for marker in (replay.C2_TEXT, replay.BR1_DELIVERY_TEXT, replay.PUMP_NEED_TEXT):
        assert pump["user"].count(marker) == recall["user"].count(marker)
    assert replay.OLD_C1 not in json.dumps(recall)


def test_c1_only_does_not_make_surface_fact_true_and_c_orders_unlock_d() -> None:
    package, engine = _legacy_finish_a_and_b()
    _legacy_reveal(engine, package, "k_sl_3c_c_r1", "Restore the drainage pumps.")
    assert Fact(predicate="captives_reaching_surface", subject="story", value="true") not in engine.state.facts.asserted
    for first, second in (("k_sl_3c_c_r1", "k_sl_3c_c_r2"), ("k_sl_3c_c_r2", "k_sl_3c_c_r1")):
        package, engine = _legacy_finish_a_and_b()
        for knowledge_id, command in (
            (first, "Restore the drainage pumps." if first.endswith("r1") else "Give up the lower levels."),
            (second, "Restore the drainage pumps." if second.endswith("r1") else "Give up the lower levels."),
        ):
            _legacy_reveal(engine, package, knowledge_id, command)
        projection = engine.projector.project(
            engine.state, PLAYER_AUDIENCE, "Check reports from other detention sites."
        )
        assert (
            uniquely_matched_authored_handoff("Check reports from other detention sites.", projection.reveal_universe)
            is not None
        )


def test_dry_run_never_calls_network_and_cap_is_honored(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(replay, "urlopen", lambda *_args, **_kwargs: pytest.fail("network called"))
    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda _path: _patched_variation(tmp_path / "package", "k_sl_3c_c_r1", replay.NEW_C1),
    )
    out = tmp_path / "dry"
    monkeypatch.setattr(
        "sys.argv", ["three_c_recall_replay.py", "--n", "12", "--out", str(out), "--dry-run", "--max-requests", "1"]
    )
    replay.main()
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["network_calls"] == 0
    assert summary["replacement_occurrences"] == 3


def test_live_loop_stub_honors_cap_including_recovery(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[dict[str, str]] = []

    def fake_send(payload: dict[str, str], _url: str, _token: str) -> tuple[int, str]:
        calls.append(payload)
        return 200, "not json" if len(calls) == 1 else '{"segments":[{"text":"ok"}]}'

    monkeypatch.setattr(replay, "_send", fake_send)
    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda _path: _patched_variation(tmp_path / "package", "k_sl_3c_c_r1", replay.NEW_C1),
    )
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://offline.invalid")
    pump, recall, _ = replay.build_requests()
    args = type("Args", (), {"n": 12, "max_requests": 3})()
    replay.replay(args, pump, recall, tmp_path)
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["requests"] == 3
    assert len(calls) == 3
    assert summary["stop"] == "request cap reached"
    assert (tmp_path / "failure.txt").read_text(encoding="utf-8") == "request cap reached\n"


def test_live_cli_requires_confirm_without_network_or_writes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(replay, "urlopen", lambda *_args, **_kwargs: pytest.fail("network called"))
    out = tmp_path / "refused"
    monkeypatch.setattr("sys.argv", ["three_c_recall_replay.py", "--n", "1", "--out", str(out)])
    with pytest.raises(SystemExit) as raised:
        replay.main()
    assert raised.value.code != 0
    assert not out.exists()


def test_replay_checker_accepts_dry_and_rejects_bad_artifacts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from scripts.ringer.stage7 import check_three_c_recall_replay as checker

    dry = tmp_path / "dry"
    dry.mkdir()
    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda _path: _patched_variation(tmp_path / "package", "k_sl_3c_c_r1", replay.NEW_C1),
    )
    replay._write_dry(dry, *replay.build_requests()[:2], 3)
    assert checker.check(dry, 1, "dry") == []

    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    rows = [
        {"arm": arm, "index": index, "request_count": 1, "raw_reply_text": "{}"}
        for index in range(2)
        for arm in ("pump", "recall")
    ]
    (artifacts / "rows.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    (artifacts / "summary.json").write_text(
        json.dumps({"requests": 4, "max_requests": 4, "semantic_judge_calls": 0, "player_model_calls": 0})
    )
    assert checker.check(artifacts, 2, "artifacts") == []

    (artifacts / "summary.json").write_text(
        json.dumps({"requests": 3, "max_requests": 4, "semantic_judge_calls": 0, "player_model_calls": 0})
    )
    assert any("does not equal" in error for error in checker.check(artifacts, 2, "artifacts"))
    rows[1]["arm"] = "pump"
    (artifacts / "rows.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    assert any("alternating" in error for error in checker.check(artifacts, 2, "artifacts"))


def test_broadcast_variation_replaces_a_r1_only_and_preserves_b_r1_delivery(tmp_path: Path) -> None:
    original_root = compiled_story_copy(tmp_path / "original")
    original, _ = _compiled_package_and_state(original_root, "3C")
    assert (
        sum(item.statement.count(sw_frozen(replay.BROADCAST_OLD_LITERAL)) for item in original.knowledge.knowledge) == 1
    )
    root = compiled_story_copy(tmp_path)
    patch_source(
        root / "source", "scenes/3C.yaml", "reveals[sl_3c_a].variants.r1.says", sw_frozen(replay.BROADCAST_NEW_LITERAL)
    )
    package, _ = _compiled_package_and_state(root, "3C")
    assert package.knowledge_indexes.by_id["k_sl_3c_a_r1"].statement == sw_frozen(replay.BROADCAST_NEW_LITERAL)
    assert {key: value for key, value in _hashes(root / "source").items() if key != "scenes/3C.yaml"} == {
        key: value for key, value in _hashes(PACKAGE / "source").items() if key != "scenes/3C.yaml"
    }


def test_broadcast_arms_isolate_three_replacements_and_b_r1_delivery(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        replay,
        "load_variation",
        lambda _path: _patched_variation(tmp_path, "k_sl_3c_a_r1", sw_frozen(replay.BROADCAST_NEW_LITERAL)),
    )
    monkeypatch.setattr(
        replay,
        "_broadcast_strings",
        lambda: tuple(sw_frozen(value) for value in (replay.BROADCAST_OLD_LITERAL, replay.BROADCAST_NEW_LITERAL)),
    )
    pump, broadcast, count = replay.build_requests("broadcast")
    assert count == 3
    assert pump == replay.recorded_request()
    old_literal = sw_frozen(replay.BROADCAST_OLD_LITERAL)
    new_literal = sw_frozen(replay.BROADCAST_NEW_LITERAL)
    assert pump["user"].count(old_literal) == 3
    assert broadcast["user"].count(old_literal) == 0
    assert broadcast["user"].count(new_literal) == 3
    assert sw("$friend.first broadcasts captives") not in broadcast["user"]
    delivery = next(
        sentence.rstrip(".")
        for sentence in re.split(r"(?<=[.!?])\s+", story_text("claim:k_sl_3c_b_r1.text"))
        if "independent networks" in sentence
    )
    assert pump["user"].count(delivery) == broadcast["user"].count(delivery)


def test_broadcast_cli_guard_and_request_cap_with_stubbed_network(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(replay, "urlopen", lambda *_args, **_kwargs: pytest.fail("network called"))
    refused = tmp_path / "refused"
    monkeypatch.setattr(
        "sys.argv", ["three_c_recall_replay.py", "--experiment", "broadcast", "--n", "1", "--out", str(refused)]
    )
    with pytest.raises(SystemExit):
        replay.main()
    assert not refused.exists()

    calls: list[dict[str, str]] = []

    def fake_send(payload: dict[str, str], _url: str, _token: str) -> tuple[int, str]:
        calls.append(payload)
        return 200, '{"segments":[{"text":"ok"}]}'

    monkeypatch.setattr(replay, "_send", fake_send)
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://offline.invalid")
    monkeypatch.setattr(
        replay,
        "_broadcast_strings",
        lambda: tuple(sw_frozen(value) for value in (replay.BROADCAST_OLD_LITERAL, replay.BROADCAST_NEW_LITERAL)),
    )
    monkeypatch.setattr(replay, "_package_occurrences", lambda: [])
    pump, broadcast, _ = replay.build_requests("broadcast")
    args = type("Args", (), {"n": 12, "max_requests": 3})()
    out = tmp_path / "capped"
    out.mkdir()
    replay.replay(args, pump, broadcast, out, "broadcast")
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["requests"] == 3
    assert [row["arm"] for row in (json.loads(line) for line in (out / "rows.jsonl").read_text().splitlines())] == [
        "pump",
        "broadcast",
        "pump",
    ]


def test_broadcast_checker_accepts_good_artifacts_and_rejects_wrong_order(tmp_path: Path) -> None:
    from scripts.ringer.stage7 import check_three_c_recall_replay as checker

    rows = [
        {"arm": arm, "index": index, "request_count": 1, "raw_reply_text": "{}"}
        for index in range(2)
        for arm in ("pump", "broadcast")
    ]
    (tmp_path / "rows.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    (tmp_path / "summary.json").write_text(
        json.dumps({"requests": 4, "max_requests": 48, "semantic_judge_calls": 0, "player_model_calls": 0})
    )
    assert checker.check(tmp_path, 2, "artifacts", "broadcast") == []
    rows[1]["arm"] = "pump"
    (tmp_path / "rows.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    assert any("alternating" in error for error in checker.check(tmp_path, 2, "artifacts", "broadcast"))
