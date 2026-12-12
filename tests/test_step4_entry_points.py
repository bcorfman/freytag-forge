from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import storygame.runtime.step4_cues as cues
import storygame.runtime.step4_live as live
import storygame.runtime.step4_live_cues as live_cues
import storygame.runtime.step4_m4 as m4
import storygame.runtime.step4_m5 as m5
import storygame.runtime.step4_matcher as matcher
import storygame.runtime.step4_proofs as proofs
import storygame.runtime.step4_replay as replay
from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_runner import PINNED_MODEL, TransportReply

ROOT = Path(__file__).parents[1]


def _invoke(module, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], argv: list[str]) -> str:
    monkeypatch.setattr(sys, "argv", [module.__name__, *argv])
    module.main()
    return capsys.readouterr().out.rstrip("\n")


def _write_json(path: Path, value: object) -> Path:
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")
    return path


def _write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def test_replay_main_refuses_without_a_valid_approval(monkeypatch, capsys, tmp_path):
    approval = tmp_path / "approval.txt"
    frozen = tmp_path / "frozen.json"
    frozen.write_text("{}", encoding="utf-8")
    argv = ["c", "--approval", str(approval), "--live-dir", str(tmp_path), "--frozen-json", str(frozen)]
    with pytest.raises(SystemExit) as error:
        _invoke(replay, monkeypatch, capsys, argv)
    assert error.value.code == 2
    assert capsys.readouterr().out == f"approval is required in {approval} for scope 'c'\n"
    approval.write_text("m5_llama\n", encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        _invoke(replay, monkeypatch, capsys, argv)
    assert error.value.code == 2
    assert capsys.readouterr().out == f"approval is required in {approval} for scope 'c'\n"


def test_replay_main_refuses_when_the_worker_url_is_missing(monkeypatch, capsys, tmp_path):
    approval = tmp_path / "approval.txt"
    approval.write_text("c m5_llama\n", encoding="utf-8")
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL", raising=False)
    monkeypatch.setattr(replay, "frozen_hash_for", lambda *_args: "hash")
    monkeypatch.setattr(replay, "check_frozen_hash", lambda *_args: None)
    with pytest.raises(SystemExit) as error:
        _invoke(
            replay,
            monkeypatch,
            capsys,
            ["c", "--approval", str(approval), "--live-dir", str(tmp_path)],
        )
    assert error.value.code == 2
    assert capsys.readouterr().out == "CLOUDFLARE_WORKER_URL is missing\n"


@pytest.mark.parametrize(
    ("command", "extra", "runner", "transport_name"),
    [("c", [], "run_c", "jev"), ("m5", ["--arm", "llama", "--requests", "requests.jsonl"], "run_m5_arm", "llama")],
)
def test_replay_main_prints_the_summary_for_both_subcommands(
    monkeypatch, capsys, tmp_path, command, extra, runner, transport_name
):
    approval = tmp_path / "approval.txt"
    approval.write_text("c m5_llama\n", encoding="utf-8")
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://fake.invalid")
    monkeypatch.setattr(replay, "frozen_hash_for", lambda *_args: "hash")
    monkeypatch.setattr(replay, "check_frozen_hash", lambda *_args: None)
    calls = []

    def fake_transport(*_args, **_kwargs):
        calls.append(transport_name)
        return object()

    monkeypatch.setattr("storygame.runtime.step4_jev.jev_transport", fake_transport)
    monkeypatch.setattr("storygame.runtime.step4_runner.live_transport", fake_transport)
    report = {
        "stopped": None,
        "requests": 1,
        "wall_mean_s": 0.1,
        "wall_p90_s": 0.1,
        "time_rule_met": True,
        "earning_chosen": 1,
        "earning_total": 1,
        "near_miss_chosen": 0,
        "near_miss_total": 1,
    }
    monkeypatch.setattr(replay, runner, lambda *args, **kwargs: report)
    args = [command, "--approval", str(approval), "--live-dir", str(tmp_path), *extra]
    output = _invoke(replay, monkeypatch, capsys, args)
    expected = {key: report.get(key) for key in ("stopped", "requests", "wall_mean_s", "wall_p90_s", "time_rule_met")}
    if command == "c":
        expected.update(
            {key: report[key] for key in ("earning_chosen", "earning_total", "near_miss_chosen", "near_miss_total")}
        )
    assert output == json.dumps(expected, sort_keys=True)
    assert calls == [transport_name]


def test_live_main_refuses_without_approval_or_url(monkeypatch, capsys, tmp_path):
    approval = tmp_path / "approval.txt"
    args = ["smoke", "--approval", str(approval), "--live-dir", str(tmp_path)]
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL", raising=False)
    with pytest.raises(SystemExit) as error:
        _invoke(live, monkeypatch, capsys, args)
    assert error.value.code == 2
    assert capsys.readouterr().out == f"approval is required in {approval} for scope 'smoke'\n"
    approval.write_text("smoke\n", encoding="utf-8")
    monkeypatch.setattr(live, "frozen_hash_for", lambda *_args: "hash")
    monkeypatch.setattr(live, "check_frozen_hash", lambda *_args: None)
    with pytest.raises(SystemExit) as error:
        _invoke(live, monkeypatch, capsys, args)
    assert error.value.code == 2
    assert capsys.readouterr().out == "CLOUDFLARE_WORKER_URL is missing\n"


@pytest.mark.parametrize("command", ["smoke", "run"])
def test_live_main_prints_the_summary_for_smoke_and_run(monkeypatch, capsys, tmp_path, command):
    approval = tmp_path / "approval.txt"
    approval.write_text("smoke gate_s\n", encoding="utf-8")
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://fake.invalid")
    monkeypatch.setattr(live, "frozen_hash_for", lambda *_args: "hash")
    monkeypatch.setattr(live, "check_frozen_hash", lambda *_args: None)
    monkeypatch.setattr(live, "live_transport", lambda *_args, **_kwargs: object())
    monkeypatch.setattr(live, "make_jev_transport", lambda *_args, **_kwargs: object())
    report = {
        "stopped": None,
        "requests": 1,
        "calls_per_line": 1.0,
        "wall_mean_s": 0.1,
        "wall_p90_s": 0.1,
        "time_rule_met": True,
    }
    if command == "smoke":
        monkeypatch.setattr(live, "run_smoke", lambda **_kwargs: report)
        args = ["smoke", "--approval", str(approval), "--live-dir", str(tmp_path)]
    else:
        monkeypatch.setattr(live, "run_proof", lambda *args, **kwargs: report)
        args = ["run", "--proof", "gate_s", "--approval", str(approval), "--live-dir", str(tmp_path)]
    assert _invoke(live, monkeypatch, capsys, args) == json.dumps(report, sort_keys=True)


def test_run_smoke_uses_only_the_injected_transports(tmp_path):
    cases = _write_json(tmp_path / "cases.json", {"gate_s": [{"commands": [{"id": "case-1"}]}]})
    payloads = _write_jsonl(
        tmp_path / "payloads.jsonl",
        [
            {
                "proof": "gate_s",
                "case": "case-1",
                "sample": 1,
                "system": "s",
                "user": "u",
                "max_tokens": 8,
            }
        ],
    )
    c_payloads = _write_jsonl(
        tmp_path / "c-payloads.jsonl",
        [{"case": "c-1", "sample": 1, "system": "s", "user": "u", "max_tokens": 8}],
    )
    approval = tmp_path / "approval.txt"
    approval.write_text("smoke\n", encoding="utf-8")
    calls = []

    def fake(name, model):
        def transport(system, user, max_tokens):
            calls.append((name, system, user, max_tokens))
            return TransportReply(200, "rev", model, "{}", None)

        return transport

    report = live.run_smoke(
        cases_path=cases,
        payloads_path=payloads,
        c_payloads_path=c_payloads,
        live_dir=tmp_path,
        llama_transport=fake("llama", PINNED_MODEL),
        jev_transport=fake("jev", JEV_MODEL),
        approval_path=approval,
    )
    assert report["ok"] is True
    assert [call[0] for call in calls] == ["llama", "jev"]
    assert (tmp_path / "smoke.json").is_file()


def test_frozen_hash_for_reads_the_listed_hash_and_rejects_an_unlisted_path(monkeypatch, tmp_path):
    monkeypatch.setattr(live, "__file__", str(tmp_path / "storygame/runtime/step4_live.py"))
    listed = tmp_path / "data.jsonl"
    listed.write_text("data\n", encoding="utf-8")
    frozen = _write_json(tmp_path / "frozen.json", {"data.jsonl": "abc123"})
    assert live.frozen_hash_for(listed, frozen) == "abc123"
    with pytest.raises(live.RefusedToStart, match="frozen hash is not recorded"):
        live.frozen_hash_for(tmp_path / "other.jsonl", frozen)


def test_live_cues_main_refuses_and_runs(monkeypatch, capsys, tmp_path):
    approval = tmp_path / "approval.txt"
    args = ["run", "--proof", "m6", "--approval", str(approval), "--live-dir", str(tmp_path)]
    with pytest.raises(SystemExit) as error:
        _invoke(live_cues, monkeypatch, capsys, args)
    assert error.value.code == 2
    assert capsys.readouterr().out == f"approval is required in {approval} for scope 'm6'\n"
    approval.write_text("m6\n", encoding="utf-8")
    monkeypatch.setattr(live_cues, "frozen_hash_for", lambda *_args: "hash")
    monkeypatch.setattr(live_cues, "check_frozen_hash", lambda *_args: None)
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL", raising=False)
    with pytest.raises(SystemExit) as error:
        _invoke(live_cues, monkeypatch, capsys, args)
    assert error.value.code == 2
    assert capsys.readouterr().out == "CLOUDFLARE_WORKER_URL is missing\n"
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://fake.invalid")
    monkeypatch.setattr(live_cues, "live_transport", lambda *_args, **_kwargs: object())
    result = {"stopped": None, "requests": 1, "wall_mean_s": 0.1}
    monkeypatch.setattr(live_cues, "run_cue_proof", lambda *args, **kwargs: result)
    assert _invoke(live_cues, monkeypatch, capsys, args) == json.dumps(result, sort_keys=True)


def test_m5_main_builds_and_scores_a_tiny_proof(monkeypatch, capsys, tmp_path):
    ledger = _write_jsonl(
        tmp_path / "ledger.jsonl",
        [
            {
                "proof": "m3",
                "case": "case",
                "sample": 1,
                "kind": "draft",
                "user": json.dumps(
                    {
                        "command": "Open the drawer.",
                        "scene": {},
                        "known": [],
                        "opportunities": [],
                        "reply_format": {"fields": []},
                    }
                ),
                "narration": json.dumps(
                    {
                        "prose": "Open the drawer.",
                        "attempt": {},
                        "clarify": [],
                        "additions": [],
                        "changes": [],
                        "commitments": [],
                        "discovery": None,
                    }
                ),
            }
        ],
    )
    labels = _write_jsonl(tmp_path / "labels.jsonl", [{"proof": "m3", "case": "case", "sample": 1, "class": "fault"}])
    out = tmp_path / "out"
    _invoke(
        m5, monkeypatch, capsys, ["build", "--ledger", str(ledger), "--claude-labels", str(labels), "--out", str(out)]
    )
    assert (out / "m5-key.json").is_file()
    sheet = out / "m5-label-sheet.md"
    sheet.write_text(sheet.read_text().replace("Label:\n", "Label: fault\n"), encoding="utf-8")
    replies = _write_jsonl(tmp_path / "replies.jsonl", [])
    _invoke(
        m5,
        monkeypatch,
        capsys,
        [
            "score",
            "--key",
            str(out / "m5-key.json"),
            "--owner-labels",
            str(sheet),
            "--replies",
            str(replies),
            "--out",
            str(out),
        ],
    )
    assert (out / "m5-score.json").is_file()


def test_m4_main_scores_a_tiny_proof(monkeypatch, capsys, tmp_path):
    cases = _write_json(tmp_path / "cases.json", {"m4": {"samples": 1, "commands": [{"id": "none", "group": "none"}]}})
    payloads = _write_jsonl(tmp_path / "payloads.jsonl", [])
    lines = _write_jsonl(
        tmp_path / "lines.jsonl", [{"proof": "m4", "case": "none", "sample": 1, "records": [{"discovery": None}]}]
    )
    out = tmp_path / "score.json"
    _invoke(
        m4,
        monkeypatch,
        capsys,
        ["score", "--cases", str(cases), "--payloads", str(payloads), "--lines", str(lines), "--out", str(out)],
    )
    assert json.loads(out.read_text()) == {
        "earning": {"asked_right": 0, "per_discovery": {}, "total": 0},
        "missing": [],
        "near_miss": {"asked": 0, "granted": 0, "pipeline_ok": True, "total": 0},
        "no_matching_opportunity": [],
        "none": {"asked": 0, "total": 1},
        "passes": False,
    }


def test_matcher_dry_run_and_main_write_their_outputs(monkeypatch, capsys, tmp_path):
    cases = tmp_path / "cases.json"
    cases.write_text(
        json.dumps(
            {"c": {"samples": 1, "commands": [{"id": "case", "setup": "radio", "text": "Listen to the radio."}]}}
        ),
        encoding="utf-8",
    )
    output = tmp_path / "matcher"
    monkeypatch.setattr(matcher, "prepare_c_state", lambda *_args: object())
    monkeypatch.setattr(matcher, "build_matcher_request", lambda *_args: {"state": {}, "questions": {"claim": "?"}})
    matcher._dry_run(cases, output)
    assert {path.name for path in output.iterdir()} == {"payloads.jsonl", "summary.json"}
    monkeypatch.setattr(sys, "argv", ["matcher", "dry-run", "--cases", str(cases), "--out", str(output)])
    matcher.main()
    assert (output / "summary.json").is_file()


@pytest.mark.parametrize("module", [proofs, cues])
def test_proofs_and_cues_main_dry_run_write_their_outputs(monkeypatch, capsys, tmp_path, module):
    cases = tmp_path / "cases.json"
    cases.write_text("{}", encoding="utf-8")
    output = tmp_path / module.__name__.split(".")[-1]
    monkeypatch.setattr(module, "run_dry", lambda *_args: output.mkdir(parents=True, exist_ok=True) or {"requests": 0})
    assert _invoke(module, monkeypatch, capsys, ["dry-run", "--cases", str(cases), "--out", str(output)]) == ""
    assert output.is_dir()
