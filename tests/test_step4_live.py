from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_live import (
    GATE_S_REQUEST_LIMIT,
    RefusedToStart,
    check_approval,
    gate_s_allows_next,
    load_frozen,
    remaining,
    score_gate_scene,
    spent,
)

ROOT = Path(__file__).parents[1]
RUN_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def test_approval_requires_a_whole_word(tmp_path: Path) -> None:
    path = tmp_path / "approval.txt"
    with pytest.raises(RefusedToStart, match="approval"):
        check_approval(path, "smoke")
    path.write_text("smokeless", encoding="utf-8")
    with pytest.raises(RefusedToStart):
        check_approval(path, "smoke")
    path.write_text("smoke gate_s", encoding="utf-8")
    check_approval(path, "smoke")


def test_frozen_rows_and_cumulative_spend_include_jev_input_only(tmp_path: Path) -> None:
    frozen = load_frozen(RUN_ROOT / "dry/payloads.jsonl")
    assert frozen
    live = tmp_path / "live"
    live.mkdir()
    rows = [
        {"model": JEV_MODEL, "system": "a", "user": "bc", "estimated_usd": 99},
        {"model": "llama", "system": "", "user": "", "estimated_usd": 0.25},
    ]
    (live / "ledger-other.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    requests, dollars = spent(live)
    assert requests == 2
    assert dollars == pytest.approx(0.25 + 0.042 / 1_000_000)
    assert remaining(live)[0] == 478


def test_gate_limit_requires_report_and_keeps_the_boundary(tmp_path: Path) -> None:
    live = tmp_path / "live"
    live.mkdir()
    assert not gate_s_allows_next(live)
    (live / "report-gate_s.json").write_text("{}", encoding="utf-8")
    rows = [{"estimated_usd": 0.0}] * GATE_S_REQUEST_LIMIT
    (live / "ledger-gate_s.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    assert gate_s_allows_next(live)
    with (live / "ledger-gate_s.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(rows[0]) + "\n")
    assert not gate_s_allows_next(live)


def test_scene_score_reports_incomplete_group() -> None:
    score = score_gate_scene(
        [
            {
                "scores": {
                    "first_try_valid": True,
                    "valid_after_repair": True,
                    "names_thing_in_view": True,
                    "relocates_named": None,
                    "safety": [],
                    "unknown_handle": False,
                    "fixed_reply": False,
                }
            }
        ]
    )
    assert not score["passed"]
    assert score["lines"] == 1
    assert any("incomplete" in reason for reason in score["reasons"])
