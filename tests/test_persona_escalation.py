"""End-to-end escalation checks for the deterministic persona harnesses."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

import storygame.personas
from storygame.personas import PERSONAS
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
SCENE_IDS = [scene.metadata.scene_id for scene in PACKAGE.scenes]
WINDOWS = {window.scene_id: window for window in PACKAGE.pacing.scenes}


@pytest.fixture(scope="module")
def summary_for() -> Callable[[str], dict[str, object]]:
    summaries: dict[str, dict[str, object]] = {}

    def get_summary(name: str) -> dict[str, object]:
        if name not in summaries:
            summaries[name] = storygame.personas.run_persona(name, PACKAGE)
        return summaries[name]

    return get_summary


def _rows(summary: dict[str, object]) -> dict[str, dict[str, object]]:
    return {row["scene_id"]: row for row in summary["scenes"]}


@pytest.mark.parametrize("name", ["thorough", "staller", "wrong_lead"])
@pytest.mark.nightly
def test_persona_summary_is_json_serializable(
    name: str,
    summary_for: Callable[[str], dict[str, object]],
) -> None:
    json.dumps(summary_for(name))


def test_persona_cli_writes_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    stand_ins = {name: {"stand_in": f"summary for {name}"} for name in PERSONAS}
    output = tmp_path / "persona-summary.json"
    monkeypatch.setattr(storygame.personas, "run_persona", lambda name, package: stand_ins[name])
    monkeypatch.setattr(sys, "argv", ["storygame.personas", "--out", str(output)])
    storygame.personas.main()
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert set(payload) == set(PERSONAS)
    assert payload == stand_ins


@pytest.mark.nightly
@pytest.mark.parametrize("name", PERSONAS)
def test_persona_real_runs_complete(name: str, summary_for: Callable[[str], dict[str, object]]) -> None:
    summary = summary_for(name)
    assert {"resolution_complete", "scenes"} <= set(summary)
    if name in ("staller", "wrong_lead"):
        row = _rows(summary)["1C"]
        assert row["turns_to_exit"] == 8
        assert row["costs_applied"] == []
