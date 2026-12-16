from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.step4_cues import _final_reply, _review_reply, _run_line, line_settings
from storygame.runtime.step4_live import RefusedToStart
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import PINNED_MODEL, TransportReply
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"


def test_default_line_rule_is_the_sample_number():
    assert line_settings({}, 7) == 7


def test_an_unknown_line_rule_is_refused():
    with pytest.raises(ValueError, match="other"):
        line_settings({"line_rule": "other"}, 1)


def _group(**extra):
    value = {"prelude": ["Watch the ramp.", "Watch the ramp."], "line_rule": "own_line"}
    value.update(extra)
    return value


def test_own_line_rule_puts_every_sample_on_a_fresh_line():
    assert line_settings(_group(), 1) == 3
    assert line_settings({"prelude": ["x", "y"]}, 1) == 1
    with pytest.raises(ValueError, match="other"):
        line_settings(_group(line_rule="other"), 1)


def test_run_cue_proof_honours_line_limit_cap_groups_and_resume(tmp_path, monkeypatch):
    captured = []

    def fake_request_payload(request):
        return "system", "user", {"request": "payload"}

    def fake_runner(state, text, model, *, line_index):
        captured.append((state, text, line_index))
        model(type("Request", (), {"kind": "draft", "payload": {}})())

    monkeypatch.setattr("storygame.runtime.step4_cues._request_payload", fake_request_payload)
    monkeypatch.setattr("storygame.runtime.step4_cues._final_reply", lambda request, group: "reply")
    monkeypatch.setattr("storygame.runtime.step4_cues.run_draft_line", fake_runner)
    requests = []
    result = _run_line(
        "state",
        {"id": "case", "cue": "nudge_follow", "prelude": ["Watch the ramp."]},
        {"text": "Watch the ramp."},
        1,
        requests,
    )
    assert captured == [("state", "Watch the ramp.", 1)]
    assert result["payload"] == {"request": "payload"}
    assert requests == [result]

    cases = sw_frozen_data(json.loads((RUN / "cases-m6.json").read_text()))
    group = next(item for item in cases["groups"] if item["cue"] == "near_miss")
    group["samples"] = 2
    case_path = tmp_path / "cases.json"
    case_path.write_text(json.dumps({"proof": "m6", "groups": [group]}))
    payloads = [
        sw_frozen_data(json.loads(line)) for line in (RUN / "dry/m6/payloads.jsonl").read_text().splitlines() if line
    ]
    payload_path = tmp_path / "payloads.jsonl"
    payload_path.write_text(
        "".join(json.dumps(row) + "\n" for row in payloads if row["case"] == group["id"] and row["sample"] in (1, 2))
    )
    live = tmp_path / "live"
    live.mkdir()
    (live / "smoke.json").write_text(json.dumps({"ok": True, "revision": "rev-1", "llama_model": PINNED_MODEL}))
    (live / "report-gate_s.json").write_text("{}")
    (live / "ledger-gate_s.jsonl").write_text("")
    (live / "lines-gate_s.jsonl").write_text(json.dumps({}) + "\n")
    approval = tmp_path / "approval"
    approval.write_text("m6")

    def factory(calls):
        def make(context):
            def transport(system, user, max_tokens):
                calls.append(True)
                raw = (
                    _review_reply()
                    if context.request and context.request.kind == "review"
                    else _final_reply(context.request, context.group)
                )
                return TransportReply(200, "rev-1", PINNED_MODEL, raw, None)

            return transport

        return make

    with pytest.raises(RefusedToStart, match="^unknown group: C9$"):
        run_cue_proof(
            "m6",
            cases_path=case_path,
            payloads_path=payload_path,
            live_dir=live,
            transport_factory=factory([]),
            approval_path=approval,
            groups=["C9"],
        )
    selected_group = group["id"].rsplit("-", 1)[-1]
    selected = run_cue_proof(
        "m6",
        cases_path=case_path,
        payloads_path=payload_path,
        live_dir=live,
        transport_factory=factory([]),
        approval_path=approval,
        groups=[selected_group],
        line_limit=0,
    )
    assert selected["lines"] == 0

    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case_path,
        payloads_path=payload_path,
        live_dir=live,
        transport_factory=factory(calls),
        approval_path=approval,
        line_limit=1,
    )
    assert len([json.loads(line) for line in (live / "lines-m6.jsonl").read_text().splitlines()]) == 1
    assert report["stopped"] == "line limit reached"
    first_call_count = len(calls)
    assert first_call_count > 0
    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case_path,
        payloads_path=payload_path,
        live_dir=live,
        transport_factory=factory(calls),
        approval_path=approval,
        resume=True,
    )
    assert len((live / "lines-m6.jsonl").read_text().splitlines()) == 2
    assert report["stopped"] is None
    assert calls
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    for path in live.iterdir():
        if path.name not in {"lines-m6.jsonl", "ledger-m6.jsonl", "report-m6.json"}:
            target = fresh / path.name
            target.write_bytes(path.read_bytes())
    calls = []
    report = run_cue_proof(
        "m6",
        cases_path=case_path,
        payloads_path=payload_path,
        live_dir=fresh,
        transport_factory=factory(calls),
        approval_path=approval,
        max_requests=1,
    )
    assert len(calls) <= 1 and "maximum request count" in report["stopped"]
    no_usd = tmp_path / "no-usd"
    no_usd.mkdir()
    for path in live.iterdir():
        if path.name not in {"lines-m6.jsonl", "ledger-m6.jsonl", "report-m6.json"}:
            (no_usd / path.name).write_bytes(path.read_bytes())
    calls = []
    run_cue_proof(
        "m6",
        cases_path=case_path,
        payloads_path=payload_path,
        live_dir=no_usd,
        transport_factory=factory(calls),
        approval_path=approval,
        max_usd=0.0,
    )
    assert calls == []
