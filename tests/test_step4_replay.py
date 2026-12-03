from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_live import TOTAL_REQUESTS, RefusedToStart
from storygame.runtime.step4_replay import run_c, run_m5_arm, sha256_file
from storygame.runtime.step4_runner import PINNED_MODEL, TransportReply


def _write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _base(tmp_path: Path, *, smoke: dict | None = None) -> tuple[Path, Path]:
    live = tmp_path / "live"
    live.mkdir(parents=True)
    _write(
        live / "smoke.json",
        smoke
        or {
            "ok": True,
            "revision": "r1",
            "llama_model": PINNED_MODEL,
            "jev_revision": "j1",
            "jev_model": JEV_MODEL,
        },
    )
    _write(live / "report-gate_s.json", {"ok": True})
    _jsonl(live / "ledger-gate_s.jsonl", [{"proof": "gate_s", "model": PINNED_MODEL}])
    _jsonl(live / "lines-gate_s.jsonl", [{"proof": "gate_s"}])
    approval = tmp_path / "approval.txt"
    approval.write_text("c m5_llama m5_jev\n", encoding="utf-8")
    return live, approval


def _c_files(tmp_path: Path, count: int = 18) -> tuple[Path, Path, str]:
    cases = []
    payloads = []
    for index in range(count):
        kind = "earning" if index < 9 else "near_miss"
        case_id = f"case-{index}"
        cases.append({"id": case_id, "claim_id": f"claim-{index}", "kind": kind})
        payloads.append(
            {
                "proof": "c",
                "case": case_id,
                "sample": 1,
                "system": "jev",
                "user": json.dumps({"state": {}, "questions": {}}),
                "max_tokens": 16,
            }
        )
    cases_path = tmp_path / "cases.json"
    payloads_path = tmp_path / "payloads.jsonl"
    _write(cases_path, {"c": {"commands": cases}})
    _jsonl(payloads_path, payloads)
    return cases_path, payloads_path, sha256_file(payloads_path)


def _transport(replies: list[TransportReply]):
    calls: list[tuple[str, str, int]] = []

    def transport(system: str, user: str, max_tokens: int) -> TransportReply:
        calls.append((system, user, max_tokens))
        return replies.pop(0)

    transport.calls = calls  # type: ignore[attr-defined]
    return transport


def test_sha256_and_c_scoring_and_timing(tmp_path: Path):
    live, approval = _base(tmp_path)
    cases, payloads, digest = _c_files(tmp_path)
    replies = []
    for index in range(18):
        score = 0.9 if index < 9 else 0.1
        replies.append(TransportReply(200, "j1", JEV_MODEL, json.dumps({f"claim-{index}": {"noul": score}}), None))
    ticks = iter([0.0, 2.0] * 18)
    report = run_c(
        cases_path=cases,
        payloads_path=payloads,
        expected_sha256=digest,
        live_dir=live,
        jev_transport_=_transport(replies),
        approval_path=approval,
        clock=lambda: next(ticks),
    )
    assert report["earning_chosen"] == 9
    assert report["near_miss_chosen"] == 0
    assert report["passed"] is True
    assert report["wall_mean_s"] == 2.0
    assert len(report) and sha256_file(payloads) == hashlib.sha256(payloads.read_bytes()).hexdigest()


def test_c_wrong_hash_sends_nothing_and_scope_is_required(tmp_path: Path):
    live, approval = _base(tmp_path)
    cases, payloads, _digest = _c_files(tmp_path, count=1)
    transport = _transport([])
    with pytest.raises(RefusedToStart, match="frozen"):
        run_c(
            cases_path=cases,
            payloads_path=payloads,
            expected_sha256="wrong",
            live_dir=live,
            jev_transport_=transport,
            approval_path=approval,
        )
    assert transport.calls == []
    approval.write_text("m5_llama\n", encoding="utf-8")
    with pytest.raises(RefusedToStart, match="approval"):
        run_c(
            cases_path=cases,
            payloads_path=payloads,
            expected_sha256=_digest,
            live_dir=live,
            jev_transport_=_transport([]),
            approval_path=approval,
        )


def test_c_failure_continues_and_revision_drift_stops_after_revealing_call(tmp_path: Path):
    live, approval = _base(tmp_path)
    cases, payloads, digest = _c_files(tmp_path, count=3)
    replies = [
        TransportReply(500, "j1", JEV_MODEL, None, "bad request"),
        TransportReply(200, "j2", JEV_MODEL, '{"claim-1": {"noul": 0.9}}', None),
        TransportReply(200, "j2", JEV_MODEL, '{"claim-2": {"noul": 0.9}}', None),
    ]
    transport = _transport(replies)
    report = run_c(
        cases_path=cases,
        payloads_path=payloads,
        expected_sha256=digest,
        live_dir=live,
        jev_transport_=transport,
        approval_path=approval,
    )
    assert len(transport.calls) == 2
    assert "revision" in report["stopped"]
    lines = [json.loads(line) for line in (live / "lines-c.jsonl").read_text().splitlines()]
    assert lines[0]["error"] == "bad request"


def test_c_rerun_refusal_and_cumulative_ceiling(tmp_path: Path):
    live, approval = _base(tmp_path)
    cases, payloads, digest = _c_files(tmp_path, count=1)
    _jsonl(live / "ledger-c.jsonl", [{"model": JEV_MODEL, "system": "x", "user": "y"}])
    with pytest.raises(RefusedToStart, match="already"):
        run_c(
            cases_path=cases,
            payloads_path=payloads,
            expected_sha256=digest,
            live_dir=live,
            jev_transport_=_transport([]),
            approval_path=approval,
        )
    fresh_live, fresh_approval = _base(tmp_path / "fresh")
    _jsonl(fresh_live / "ledger-old.jsonl", [{"model": JEV_MODEL, "system": "x"}] * TOTAL_REQUESTS)
    report = run_c(
        cases_path=cases,
        payloads_path=payloads,
        expected_sha256=digest,
        live_dir=fresh_live,
        jev_transport_=_transport([]),
        approval_path=fresh_approval,
        rerun=True,
    )
    assert "maximum request count" in report["stopped"]


def test_m5_filters_arm_and_requires_saved_drafts(tmp_path: Path):
    live, approval = _base(tmp_path)
    requests = tmp_path / "requests.jsonl"
    _jsonl(
        requests,
        [
            {"arm": "llama", "case": "l", "max_tokens": 16, "system": "s", "user": "u"},
            {"arm": "jev", "case": "j", "max_tokens": 16, "system": "s", "user": "u"},
        ],
    )
    digest = sha256_file(requests)
    with pytest.raises(RefusedToStart, match="m3"):
        run_m5_arm(
            "llama",
            requests_path=requests,
            expected_sha256=digest,
            live_dir=live,
            transport=_transport([]),
            approval_path=approval,
        )
    _jsonl(live / "ledger-m3.jsonl", [{"proof": "m3"}])
    _jsonl(live / "ledger-m4.jsonl", [{"proof": "m4"}])
    transport = _transport([TransportReply(200, "r1", PINNED_MODEL, "ok", None)])
    report = run_m5_arm(
        "llama",
        requests_path=requests,
        expected_sha256=digest,
        live_dir=live,
        transport=transport,
        approval_path=approval,
    )
    assert report["requests"] == 1
    assert len(transport.calls) == 1
    assert json.loads((live / "lines-m5_llama.jsonl").read_text())["case"] == "l"
