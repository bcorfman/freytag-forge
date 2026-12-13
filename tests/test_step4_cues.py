from __future__ import annotations

import json
from pathlib import Path

import storygame.runtime.step4_cues as step4_cues
from storygame.runtime.step4_cues import run_dry
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).parents[1]
CASES_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def _write_cases(tmp_path: Path, group: dict) -> Path:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"version": 1, "proof": "m7", "groups": [group]}), encoding="utf-8")
    return path


def test_scripted_first_is_not_counted(tmp_path: Path) -> None:
    group = {
        "id": "inline-near-miss",
        "cue": "near_miss",
        "story": "continuity-initiative",
        "scene": "1A",
        "prelude": [],
        "scripted_first": {"discovery": "o1", "about": []},
        "expect_lines": ["The listed discovery was not earned.", "Answer the attempt without it."],
        "samples": 1,
        "commands": [{"id": "inline-near-miss-command", "text": "Study the workstation lamp."}],
    }
    summary = run_dry(_write_cases(tmp_path, group), tmp_path / "out")
    assert summary["lines"] == 1
    assert summary["requests"] == 1
    assert summary["missing_line"] == []
    assert len((tmp_path / "out/payloads.jsonl").read_text(encoding="utf-8").splitlines()) == 1


def test_payloads_are_byte_deterministic(tmp_path: Path) -> None:
    cases = _write_cases(
        tmp_path,
        {
            "id": "inline-pressure",
            "cue": "pressure",
            "story": "continuity-initiative",
            "scene": "1A",
            "prelude": [],
            "expect_lines": [],
            "samples": 1,
            "commands": [{"id": "inline-pressure-command", "text": "Study the mug of tea."}],
        },
    )
    first = tmp_path / "first"
    second = tmp_path / "second"
    run_dry(cases, first)
    run_dry(cases, second)
    assert (first / "payloads.jsonl").read_bytes() == (second / "payloads.jsonl").read_bytes()
    assert (first / "summary.json").read_bytes() == (second / "summary.json").read_bytes()


def test_frozen_m6_and_m7_reach_every_line(tmp_path: Path) -> None:
    paths = []
    for name in ("cases-m6.json", "cases-m7.json"):
        path = tmp_path / name
        path.write_text(json.dumps(sw_frozen_data(json.loads((CASES_ROOT / name).read_text()))), encoding="utf-8")
        paths.append(path)
    m6 = run_dry(paths[0], tmp_path / "m6")
    m7 = run_dry(paths[1], tmp_path / "m7")
    assert m6["lines"] == 42
    assert m6["requests"] == 42
    assert m6["missing_line"] == []
    assert m6["setup_failures"] == []
    assert m7 == {"lines": 12, "requests": 12, "missing_line": [], "setup_failures": []}


def test_dry_run_never_uses_live_transport(monkeypatch, tmp_path: Path) -> None:
    def fail(*_args, **_kwargs):
        raise AssertionError("live transport was called")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    summary = run_dry(
        _write_cases(
            tmp_path,
            {
                "id": "inline-pressure",
                "cue": "pressure",
                "story": "continuity-initiative",
                "scene": "1A",
                "prelude": [],
                "expect_lines": [],
                "samples": 1,
                "commands": [{"id": "inline-pressure-command", "text": "Study the mug of tea."}],
            },
        ),
        tmp_path / "out",
    )
    assert summary["setup_failures"] == []


def test_the_reveal_guard_holds_closing_on_2a_and_2b_but_not_3b(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / "cases-m6.json"
    path.write_text(
        json.dumps(sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text()))), encoding="utf-8"
    )
    cases = step4_cues.load_cases(path)
    seen: dict[str, bool] = {}
    real = step4_cues.run_draft_line

    def record(state, text, model, **kwargs):
        result = real(state, text, model, **kwargs)
        seen["closing"] = any(cue.kind == "closing" for item in result.records for cue in item.cues)
        return result

    monkeypatch.setattr(step4_cues, "run_draft_line", record)
    cued = {}
    for group in cases["groups"]:
        if group["cue"] == "closing":
            step4_cues._run_line(step4_cues._prepare(group, []), group, group["commands"][0], 1, [])
            cued[group["id"]] = seen["closing"]

    assert cued == {"M6-closing-ci-3B": True, "M6-closing-ci-2B": False, "M6-closing-ci-2A": False}
