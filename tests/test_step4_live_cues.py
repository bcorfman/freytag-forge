from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from storygame.runtime.step4_cues import _final_reply, _review_reply
from storygame.runtime.step4_live import TOTAL_REQUESTS, RefusedToStart
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import PINNED_MODEL, StopRun, TransportReply
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def _fixture(tmp_path: Path, cue: str = "near_miss"):
    tmp_path.mkdir(parents=True, exist_ok=True)
    cases = sw_frozen_data(json.loads((RUN_ROOT / "cases-m6.json").read_text()))
    group = next(item for item in cases["groups"] if item["cue"] == cue)
    group["samples"] = 1
    case_path = tmp_path / "cases.json"
    case_path.write_text(json.dumps({"proof": "m6", "groups": [group]}))
    rows = [
        sw_frozen_data(json.loads(line))
        for line in (RUN_ROOT / "dry/m6/payloads.jsonl").read_text().splitlines()
        if line
    ]
    payload_path = tmp_path / "payloads.jsonl"
    payload_path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows if row["case"] == group["id"] and row["sample"] == 1)
    )
    live_dir = tmp_path / "live"
    live_dir.mkdir()
    (live_dir / "smoke.json").write_text(json.dumps({"ok": True, "revision": "rev-1", "llama_model": PINNED_MODEL}))
    (live_dir / "report-gate_s.json").write_text("{}")
    (live_dir / "ledger-gate_s.jsonl").write_text("")
    (live_dir / "lines-gate_s.jsonl").write_text(json.dumps({}) + "\n")
    approval = tmp_path / "approval"
    approval.write_text("m6")
    return case_path, payload_path, live_dir, approval, group


def _factory(calls: list, *, drift_at: int | None = None):
    def factory(context):
        def transport(system, user, max_tokens):
            calls.append((context.request.kind if context.request else None, system, user, max_tokens))
            revision = "rev-drift" if drift_at == len(calls) else "rev-1"
            raw = (
                _review_reply()
                if context.request and context.request.kind == "review"
                else _final_reply(context.request, context.group)
            )
            return TransportReply(200, revision, PINNED_MODEL, raw, None)

        return transport

    return factory


def _run(tmp_path, *, cue="near_miss", factory=None, **kwargs):
    case, payloads, live, approval, group = _fixture(tmp_path, cue)
    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=factory or _factory(calls),
        approval_path=approval,
        **kwargs,
    )
    return report, calls, live, group


def test_guards_check_scope_smoke_and_gate(tmp_path):
    case, payloads, live, approval, _ = _fixture(tmp_path)
    approval.write_text("m7")
    with pytest.raises(RefusedToStart, match="approval"):
        run_cue_proof(
            "m6",
            cases_path=case,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=lambda _: None,
            approval_path=approval,
        )
    approval.write_text("m6")
    (live / "smoke.json").unlink()
    with pytest.raises(RefusedToStart, match="smoke"):
        run_cue_proof(
            "m6",
            cases_path=case,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=lambda _: None,
            approval_path=approval,
        )
    (live / "smoke.json").write_text(json.dumps({"ok": True}))
    (live / "report-gate_s.json").unlink()
    with pytest.raises(RefusedToStart, match="gate S"):
        run_cue_proof(
            "m6",
            cases_path=case,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=lambda _: None,
            approval_path=approval,
        )


def test_scripted_first_is_free_and_report_is_written(tmp_path):
    report, calls, live, group = _run(tmp_path)
    assert report["stopped"] is None
    assert report["lines"] == 1
    assert len(calls) == len((live / "ledger-m6.jsonl").read_text().splitlines())
    assert json.loads((live / "report-m6.json").read_text())["proof"] == "m6"
    assert "no_draft_request" not in json.loads((live / "lines-m6.jsonl").read_text())
    assert group["scripted_first"]


def test_unusable_review_records_no_draft_request_and_continues(tmp_path):
    case, payloads, live, approval, _ = _fixture(tmp_path)
    cases = json.loads(case.read_text())
    cases["groups"][0]["samples"] = 2
    case.write_text(json.dumps(cases))

    def unusable_review_factory(context):
        def transport(system, user, max_tokens):
            raw = (
                "{}"
                if context.request and context.request.kind == "review"
                else _final_reply(context.request, context.group)
            )
            return TransportReply(200, "rev-1", PINNED_MODEL, raw, None)

        return transport

    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=unusable_review_factory,
        approval_path=approval,
    )
    rows = [json.loads(line) for line in (live / "lines-m6.jsonl").read_text().splitlines()]
    assert report["lines"] == 2
    assert [row["no_draft_request"] for row in rows] == [True, True]


def test_frozen_guard_sends_nothing(tmp_path):
    case, payloads, live, approval, _ = _fixture(tmp_path, cue="pressure")
    expected = hashlib.sha256(payloads.read_bytes()).hexdigest()
    row = json.loads(payloads.read_text())
    row["user"] += " changed"
    payloads.write_text(json.dumps(row) + "\n")
    calls = []
    with pytest.raises(RefusedToStart, match="frozen"):
        run_cue_proof(
            "m6",
            cases_path=case,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=_factory(calls),
            approval_path=approval,
            expected_sha256=expected,
        )
    assert calls == []
    assert not (live / "ledger-m6.jsonl").exists()


def test_pin_drift_stops_before_the_following_request(tmp_path):
    calls = []
    report, _, live, _ = _run(tmp_path, factory=_factory(calls, drift_at=2))
    assert report["stopped"] and "revision" in report["stopped"]
    assert len(calls) == 2
    assert len((live / "ledger-m6.jsonl").read_text().splitlines()) == 2


def test_ceiling_is_cumulative(tmp_path):
    case, payloads, live, approval, _ = _fixture(tmp_path)
    with (live / "ledger-other.jsonl").open("w") as handle:
        for _ in range(TOTAL_REQUESTS):
            handle.write(json.dumps({"estimated_usd": 0}) + "\n")
    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=_factory(calls),
        approval_path=approval,
    )
    assert not calls
    assert "maximum request count" in report["stopped"]


def test_rerun_and_resume_use_existing_artifacts(tmp_path):
    case, payloads, live, approval, _ = _fixture(tmp_path)
    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=_factory(calls),
        approval_path=approval,
    )
    assert report["lines"] == 1
    with pytest.raises(RefusedToStart, match="already"):
        run_cue_proof(
            "m6",
            cases_path=case,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=_factory([]),
            approval_path=approval,
        )
    more_calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=_factory(more_calls),
        approval_path=approval,
        rerun=True,
    )
    assert report["lines"] == 1 and more_calls
    resumed_calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=_factory(resumed_calls),
        approval_path=approval,
        resume=True,
    )
    assert report["lines"] == 0 and resumed_calls == []


def test_timing_calls_clock_twice_and_stoprun_is_reported(tmp_path):
    ticks = iter([10.0, 12.5])
    report, _, _, _ = _run(tmp_path, clock=lambda: next(ticks))
    assert report["wall_mean_s"] == 2.5
    assert report["time_rule_met"] is True

    case, payloads, live, approval, _ = _fixture(tmp_path / "stop")
    calls = []

    def stopping_factory(_):
        def transport(*_args):
            calls.append(True)
            raise StopRun("deliberate stop")

        return transport

    stopped = run_cue_proof(
        "m6",
        cases_path=case,
        payloads_path=payloads,
        live_dir=live,
        transport_factory=stopping_factory,
        approval_path=approval,
    )
    assert stopped["stopped"] == "deliberate stop"
