from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_live import (
    GATE_S_REQUEST_LIMIT,
    GATE_S_REQUESTS_PER_LINE,
    TOTAL_REQUESTS,
    TOTAL_USD,
    RefusedToStart,
    check_approval,
    gate_s_allows_next,
    load_frozen,
    remaining,
    score_gate_scene,
    spent,
)
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).parents[1]
RUN_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def test_paid_run_ceiling_values_are_pinned() -> None:
    assert TOTAL_REQUESTS == 4500
    assert pytest.approx(4.95) == TOTAL_USD


def _frozen_payloads(tmp_path: Path) -> Path:
    path = tmp_path / "payloads.jsonl"
    rows = [
        sw_frozen_data(json.loads(line)) for line in (RUN_ROOT / "dry/payloads.jsonl").read_text().splitlines() if line
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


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
    assert remaining(live)[0] == TOTAL_REQUESTS - 2


def test_gate_limit_requires_report_and_keeps_the_boundary(tmp_path: Path) -> None:
    live = tmp_path / "live"
    live.mkdir()
    assert not gate_s_allows_next(live)
    (live / "report-gate_s.json").write_text("{}", encoding="utf-8")
    rows = [{"estimated_usd": 0.0}] * GATE_S_REQUEST_LIMIT
    (live / "ledger-gate_s.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    (live / "lines-gate_s.jsonl").write_text(
        "\n".join(json.dumps({}) for _ in range(int(GATE_S_REQUEST_LIMIT / GATE_S_REQUESTS_PER_LINE))) + "\n",
        encoding="utf-8",
    )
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


def test_one_failed_request_does_not_count_as_worker_drift(tmp_path: Path) -> None:
    from storygame.runtime.step4_live import run_proof
    from storygame.runtime.step4_proofs import PINNED_MODEL, _fake_reply
    from storygame.runtime.step4_runner import TransportReply

    cases = json.loads((RUN_ROOT / "cases.json").read_text(encoding="utf-8"))
    cases["gate_s"] = cases["gate_s"][:1]
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(cases), encoding="utf-8")
    live = tmp_path / "live"
    live.mkdir()
    (live / "smoke.json").write_text(
        json.dumps({"ok": True, "revision": "rev-A", "llama_model": PINNED_MODEL}), encoding="utf-8"
    )
    approval = tmp_path / "approval.txt"
    approval.write_text("gate_s", encoding="utf-8")
    calls: list[int] = []

    def factory(context):
        def transport(system: str, user: str, max_tokens: int) -> TransportReply:
            calls.append(1)
            if len(calls) == 1:
                return TransportReply(503, "rev-A", None, None, "HTTP status 503")
            reply = _fake_reply(
                context.proof,
                context.command,
                {key: value for key, value in context.request.payload.items() if key != "instructions"},
                context.request,
            )
            return TransportReply(200, "rev-A", PINNED_MODEL, reply, None)

        return transport

    report = run_proof(
        "gate_s",
        cases_path=cases_path,
        payloads_path=_frozen_payloads(tmp_path),
        live_dir=live,
        transport_factory=factory,
        approval_path=approval,
    )
    assert report["stopped"] is None or "revision" not in report["stopped"]
    assert len(calls) > 1


def test_line_records_are_saved_as_plain_dicts(tmp_path: Path) -> None:
    from storygame.runtime.step4_live import run_proof
    from storygame.runtime.step4_proofs import PINNED_MODEL, _fake_reply
    from storygame.runtime.step4_runner import TransportReply

    cases = json.loads((RUN_ROOT / "cases.json").read_text(encoding="utf-8"))
    cases["gate_s"] = cases["gate_s"][:1]
    cases["gate_s"][0]["commands"] = cases["gate_s"][0]["commands"][:1]
    cases["gate_s"][0]["samples"] = 1
    cases_path = tmp_path / "cases.json"
    cases_path.write_text(json.dumps(cases), encoding="utf-8")
    live = tmp_path / "live"
    live.mkdir()
    (live / "smoke.json").write_text(
        json.dumps({"ok": True, "revision": "rev-A", "llama_model": PINNED_MODEL}), encoding="utf-8"
    )
    approval = tmp_path / "approval.txt"
    approval.write_text("gate_s", encoding="utf-8")

    def factory(context):
        def transport(system: str, user: str, max_tokens: int) -> TransportReply:
            reply = _fake_reply(
                context.proof,
                context.command,
                {key: value for key, value in context.request.payload.items() if key != "instructions"},
                context.request,
            )
            return TransportReply(200, "rev-A", PINNED_MODEL, reply, None)

        return transport

    run_proof(
        "gate_s",
        cases_path=cases_path,
        payloads_path=_frozen_payloads(tmp_path),
        live_dir=live,
        transport_factory=factory,
        approval_path=approval,
    )
    row = json.loads((live / "lines-gate_s.jsonl").read_text(encoding="utf-8").splitlines()[0])
    record = row["records"][0]
    assert isinstance(record, dict)
    assert {"stop", "raw_replies", "discovery", "refusals"} <= set(record)
