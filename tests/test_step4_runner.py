import http.client
import json
import urllib.error
from pathlib import Path

import pytest

from storygame.runtime.draft_types import DraftRequest, DraftTransportError
from storygame.runtime.step4_runner import (
    RunnerTransportError,
    Step4Runner,
    StopRun,
    TransportReply,
    draft_model,
    estimate_usd,
    live_transport,
)


def wire_payload():
    return {
        "instructions": ["one"],
        "reply_format": {
            "fields": ["prose"],
            "prose": "text",
            "attempt": {"about": "names", "relocates": "moves"},
            "clarify": "empty",
            "additions": "none",
            "changes": {"max": 1, "op": "place"},
            "commitments": "none",
            "discovery": None,
        },
        "command": "Look.",
        "scene": {"protagonist": "Priya", "place": "park", "people": [], "things": [], "custody": []},
        "outline": {"goal": "goal"},
        "PLACES": {"here": {"name": "park"}, "reachable": [], "shut": [], "WITH": []},
    }


MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


def successful(*, narration="reply", revision="rev-1", model=MODEL):
    return TransportReply(200, revision, model, narration, None)


class FakeTransport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, system, user, max_tokens):
        self.calls.append((system, user, max_tokens))
        return self.replies.pop(0)


def make_runner(tmp_path, transport, **kwargs):
    return Step4Runner(transport, tmp_path / "ledger.jsonl", **kwargs)


def send(runner, *, max_tokens=12):
    return runner.send(
        proof="proof-1",
        case="case-1",
        sample=3,
        system="system",
        user="user",
        max_tokens=max_tokens,
    )


def read_rows(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_estimate_usd_uses_input_and_actual_or_worst_case_output_lengths():
    assert estimate_usd("ab", "c", None, 4) == pytest.approx((1 * 0.293 + 4 * 2.253) / 1_000_000)
    assert estimate_usd("ab", "c", "1234", 999) == pytest.approx((1 * 0.293 + 2 * 2.253) / 1_000_000)


def test_success_calls_once_records_full_reply_and_tracks_actual_spend(tmp_path):
    transport = FakeTransport([successful(narration="hello")])
    runner = make_runner(tmp_path, transport, max_requests=2, max_usd=1)

    assert send(runner) == "hello"
    assert transport.calls == [("system", "user", 12)]
    assert runner.requests_made == 1
    assert runner.spent_usd == estimate_usd("system", "user", "hello", 12)
    row = read_rows(tmp_path / "ledger.jsonl")[0]
    assert set(row) == {
        "proof",
        "case",
        "sample",
        "kind",
        "status",
        "revision",
        "model",
        "narration",
        "error",
        "elapsed_s",
        "estimated_usd",
        "system",
        "user",
        "max_tokens",
    }
    assert row["proof"] == "proof-1"
    assert row["case"] == "case-1"
    assert row["sample"] == 3
    assert row["kind"] == "draft"
    assert row["status"] == 200
    assert row["revision"] == "rev-1"
    assert row["model"] == MODEL
    assert row["narration"] == "hello"
    assert row["error"] is None
    assert row["elapsed_s"] >= 0
    assert row["estimated_usd"] == runner.spent_usd
    assert row["system"] == "system"
    assert row["user"] == "user"
    assert row["max_tokens"] == 12


def test_ledger_row_records_explicit_kind(tmp_path):
    runner = make_runner(tmp_path, FakeTransport([successful()]), max_requests=1, max_usd=1)

    runner.send(
        proof="proof-1",
        case="case-1",
        sample=3,
        system="system",
        user="user",
        max_tokens=12,
        kind="repair",
    )

    assert read_rows(tmp_path / "ledger.jsonl")[0]["kind"] == "repair"


def test_request_limit_stops_before_transport_and_ledger_write(tmp_path):
    transport = FakeTransport([successful()])
    runner = make_runner(tmp_path, transport, max_requests=0, max_usd=1)

    with pytest.raises(StopRun):
        send(runner)
    assert transport.calls == []
    assert runner.requests_made == 0
    assert not (tmp_path / "ledger.jsonl").exists()


def test_worst_case_budget_limit_stops_before_transport_and_ledger_write(tmp_path):
    transport = FakeTransport([successful()])
    worst = estimate_usd("system", "user", None, 12)
    runner = make_runner(tmp_path, transport, max_requests=1, max_usd=worst - 1e-12)

    with pytest.raises(StopRun):
        send(runner)
    assert transport.calls == []
    assert runner.requests_made == 0
    assert not (tmp_path / "ledger.jsonl").exists()


def test_failure_is_recorded_and_can_be_followed_by_a_success(tmp_path):
    transport = FakeTransport(
        [
            TransportReply(503, "rev-1", MODEL, None, "upstream unavailable"),
            successful(narration="recovered"),
        ]
    )
    runner = make_runner(tmp_path, transport, max_requests=2, max_usd=1)

    with pytest.raises(RunnerTransportError, match="upstream unavailable"):
        send(runner)
    assert send(runner) == "recovered"
    assert runner.requests_made == 2
    rows = read_rows(tmp_path / "ledger.jsonl")
    assert rows[0]["error"] == "upstream unavailable"
    assert rows[0]["narration"] is None
    assert rows[0]["estimated_usd"] == estimate_usd("system", "user", None, 12)
    assert rows[1]["error"] is None


def test_missing_narration_is_a_failure_even_without_error(tmp_path):
    transport = FakeTransport([TransportReply(200, "rev-1", MODEL, "", None)])
    runner = make_runner(tmp_path, transport, max_requests=1, max_usd=1)

    with pytest.raises(RunnerTransportError, match="narration"):
        send(runner)
    assert runner.requests_made == 1
    assert len(read_rows(tmp_path / "ledger.jsonl")) == 1


def test_third_consecutive_failure_stops_and_success_resets_failure_streak(tmp_path):
    transport = FakeTransport(
        [
            TransportReply(None, "rev-1", MODEL, None, "one"),
            TransportReply(None, "rev-1", MODEL, None, "two"),
            TransportReply(None, "rev-1", MODEL, None, "three"),
        ]
    )
    runner = make_runner(tmp_path, transport, max_requests=4, max_usd=1)

    with pytest.raises(RunnerTransportError):
        send(runner)
    with pytest.raises(RunnerTransportError):
        send(runner)
    with pytest.raises(StopRun, match="third"):
        send(runner)
    assert runner.requests_made == 3
    assert len(read_rows(tmp_path / "ledger.jsonl")) == 3


def test_success_resets_failure_streak_before_a_later_pair_of_failures(tmp_path):
    transport = FakeTransport(
        [
            TransportReply(None, "rev-1", MODEL, None, "one"),
            successful(narration="ok"),
            TransportReply(None, "rev-1", MODEL, None, "two"),
            TransportReply(None, "rev-1", MODEL, None, "three"),
        ]
    )
    runner = make_runner(tmp_path, transport, max_requests=4, max_usd=1)

    with pytest.raises(RunnerTransportError):
        send(runner)
    assert send(runner) == "ok"
    with pytest.raises(RunnerTransportError):
        send(runner)
    with pytest.raises(RunnerTransportError):
        send(runner)
    assert runner.requests_made == 4


def test_wrong_model_is_recorded_then_stops(tmp_path):
    transport = FakeTransport([successful(model="another-model")])
    runner = make_runner(tmp_path, transport, max_requests=1, max_usd=1)

    with pytest.raises(StopRun, match="model"):
        send(runner)
    assert len(read_rows(tmp_path / "ledger.jsonl")) == 1


def test_revision_change_is_recorded_then_stops(tmp_path):
    transport = FakeTransport([successful(revision="rev-1"), successful(revision="rev-2")])
    runner = make_runner(tmp_path, transport, max_requests=2, max_usd=1)

    assert send(runner) == "reply"
    with pytest.raises(StopRun, match="revision"):
        send(runner)
    assert runner.requests_made == 2
    assert [row["revision"] for row in read_rows(tmp_path / "ledger.jsonl")] == ["rev-1", "rev-2"]


class FakeResponse:
    def __init__(self, status=200, body=None, headers=None):
        self.status = status
        self.body = json.dumps(body if body is not None else {}).encode()
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


def test_live_transport_requires_nonempty_approval_file(tmp_path):
    with pytest.raises(RuntimeError, match="approval"):
        live_transport("https://worker.example", "token", approval_path=tmp_path / "approved")


def test_live_transport_posts_expected_json_and_headers(tmp_path):
    approval = tmp_path / "approved"
    approval.write_text("approved")
    seen = []

    def fake_urlopen(request, timeout):
        seen.append((request, timeout))
        return FakeResponse(
            body={"narration": "from worker", "model": MODEL},
            headers={"X-Worker-Revision": "rev-live"},
        )

    transport = live_transport(
        "https://worker.example/turn",
        "secret",
        approval_path=approval,
        urlopen=fake_urlopen,
        timeout=7,
    )
    reply = transport("system", "user", 99)

    assert reply == TransportReply(200, "rev-live", MODEL, "from worker", None)
    request, timeout = seen[0]
    assert timeout == 7
    assert request.full_url == "https://worker.example/turn"
    assert json.loads(request.data) == {"system": "system", "user": "user", "max_tokens": 99}
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("User-agent") == "Mozilla/5.0 (X11; Linux x86_64)"
    assert request.get_header("Authorization") == "Bearer secret"


@pytest.mark.parametrize(
    "failure, expected_status",
    [
        (urllib.error.HTTPError("https://worker.example", 502, "bad gateway", http.client.HTTPMessage(), None), 502),
        (OSError("connection refused"), None),
    ],
)
def test_live_transport_turns_http_and_other_exceptions_into_replies(tmp_path, failure, expected_status):
    approval = tmp_path / "approved"
    approval.write_text("approved")

    def fake_urlopen(request, timeout):
        raise failure

    transport = live_transport("https://worker.example", "token", approval_path=approval, urlopen=fake_urlopen)
    reply = transport("system", "user", 10)

    assert reply.status == expected_status
    assert reply.narration is None
    assert reply.error
    if expected_status:
        assert "502" in reply.error


def test_live_transport_rejects_non_success_http_status_even_with_body(tmp_path):
    approval = tmp_path / "approved"
    approval.write_text("approved")

    transport = live_transport(
        "https://worker.example",
        "token",
        approval_path=approval,
        urlopen=lambda request, timeout: FakeResponse(
            status=503,
            body={"narration": "should not be accepted", "model": MODEL},
        ),
    )

    reply = transport("system", "user", 10)
    assert reply.status == 503
    assert reply.narration == "should not be accepted"
    assert reply.error == "HTTP status 503"


def test_draft_model_serializes_instructions_separately_and_maps_transport_errors(tmp_path):
    transport = FakeTransport([successful(narration="draft")])
    runner = make_runner(tmp_path, transport, max_requests=1, max_usd=1)
    model = draft_model(runner, proof="proof", case="case", sample=4)
    request_payload = wire_payload()
    request_payload["instructions"] = ["one", "two"]
    request = DraftRequest(kind="draft", piece=1, payload=request_payload)

    assert model(request) == "draft"
    assert transport.calls[0][0].startswith("one\ntwo\n\nExample reply:")
    assert "CHARACTERS:" in transport.calls[0][1]

    failing = make_runner(
        tmp_path / "failing",
        FakeTransport([TransportReply(500, "rev-1", MODEL, None, "nope")]),
        max_requests=1,
        max_usd=1,
    )
    with pytest.raises(DraftTransportError, match="nope"):
        draft_model(failing, proof="proof", case="case", sample=4)(request)


def test_draft_model_writes_request_kind_to_ledger(tmp_path):
    runner = make_runner(tmp_path, FakeTransport([successful(narration="review")]), max_requests=1, max_usd=1)
    request = DraftRequest(
        kind="review",
        piece=1,
        payload={"instructions": ["one"], "number": 4},
    )

    assert draft_model(runner, proof="proof", case="case", sample=4)(request) == "review"
    assert read_rows(tmp_path / "ledger.jsonl")[0]["kind"] == "review"


def test_draft_model_does_not_catch_stop_run(tmp_path):
    runner = make_runner(tmp_path, FakeTransport([]), max_requests=0, max_usd=1)
    request = DraftRequest(kind="draft", piece=1, payload=wire_payload())

    with pytest.raises(StopRun):
        draft_model(runner, proof="proof", case="case", sample=1)(request)
