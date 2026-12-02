from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from storygame.runtime.step4_matcher import (
    MatcherNotCalled,
    build_matcher_request,
    matcher_verdict,
    prepare_c_state,
)

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / ".plans/new-game-plan/step4-run/cases-c.json"


def _cases() -> list[dict[str, str]]:
    return json.loads(CASES.read_text(encoding="utf-8"))["c"]["commands"]


@pytest.mark.parametrize("case", _cases(), ids=lambda case: case["id"])
def test_each_case_reaches_matcher_once(case: dict[str, str]) -> None:
    request = build_matcher_request(prepare_c_state(case["setup"]), case["text"])
    assert case["claim_id"] in request["questions"]
    assert request["state"] == {"command": case["text"]}


def test_matcher_not_called_for_empty_command() -> None:
    with pytest.raises(MatcherNotCalled):
        build_matcher_request(prepare_c_state("radio"), "")


@pytest.mark.parametrize(
    ("answer", "expected"),
    [({"noul": 0.5}, False), ({"noul": 0.5001}, True), ({"noul": 0}, False), ({}, False)],
)
def test_matcher_verdict_threshold(answer: dict[str, object], expected: bool) -> None:
    assert matcher_verdict({"claim": answer}, "claim") is expected


def test_dry_run_is_deterministic(tmp_path: Path) -> None:
    env = {"PYTHONPATH": f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"}
    command = [
        ".venv/bin/python",
        "-m",
        "storygame.runtime.step4_matcher",
        "dry-run",
        "--cases",
        str(CASES),
    ]
    first = tmp_path / "first"
    second = tmp_path / "second"
    subprocess.run([*command, "--out", str(first)], cwd=ROOT, env={**env}, check=True)
    subprocess.run([*command, "--out", str(second)], cwd=ROOT, env={**env}, check=True)
    assert (first / "payloads.jsonl").read_bytes() == (second / "payloads.jsonl").read_bytes()
    assert (first / "summary.json").read_bytes() == (second / "summary.json").read_bytes()
    assert json.loads((first / "summary.json").read_text()) == {"lines": 18, "not_called": [], "requests": 18}


def test_matcher_preparation_has_no_live_path(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("live transport used")

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", fail)
    request = build_matcher_request(prepare_c_state("files"), "Scroll through the other files on the memory card.")
    assert request["questions"]
