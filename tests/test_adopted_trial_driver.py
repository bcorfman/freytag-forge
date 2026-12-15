from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts.step4_1c_trial_run import main as trial_main
from scripts.step4_1c_trial_run import trial_remaining

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"


def test_driver_passes_smoke_resume_groups_and_the_cap(tmp_path, monkeypatch, capsys):
    import scripts.step4_1c_trial_run as driver

    approval = tmp_path / "approval"
    approval.write_text("m7-sfr")
    live = tmp_path / "live"
    live.mkdir()
    (live / "ledger-m7-sfr.jsonl").write_text("\n".join(json.dumps({"estimated_usd": 0.01}) for _ in range(5)) + "\n")
    calls = []
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "dummy")
    monkeypatch.setattr(driver, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        driver,
        "run_cue_proof",
        lambda *args, **kwargs: calls.append((args, kwargs)) or {"stopped": None, "requests": 0, "wall_mean_s": 0.0},
    )
    driver.main(
        [
            "--proof",
            "m7-sfr",
            "--smoke",
            "--resume",
            "--groups",
            "C5",
            "--approval",
            str(approval),
            "--live-dir",
            str(live),
        ]
    )
    args, kwargs = calls[-1]
    assert args[0] == "m7-sfr"
    assert kwargs["line_limit"] == 1 and kwargs["resume"] and kwargs["groups"] == ["C5"]
    assert kwargs["max_requests"] == 125 and kwargs["max_usd"] == pytest.approx(0.08)
    assert json.loads(capsys.readouterr().out) == {"requests": 0, "stopped": None, "wall_mean_s": 0.0}


def test_driver_refuses_without_approval_and_counts_the_cap(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sfr", "--approval", str(tmp_path / "missing")])
    assert error.value.code == 2 and "approval" in capsys.readouterr().out
    with (tmp_path / "ledger-m7-sfr.jsonl").open("a") as ledger:
        for _ in range(3):
            ledger.write(json.dumps({"estimated_usd": 0.01}) + "\n")
    assert trial_remaining(tmp_path, 130, 0.13, ("m7-sfr",)) == pytest.approx((127, 0.10))
    approval = tmp_path / "approval"
    approval.write_text("m7-sfr approved\n")
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "should-not-be-read")
    try:
        with pytest.raises(SystemExit) as error:
            trial_main(
                ["--proof", "m7-sfr", "--approval", str(approval), "--live-dir", str(tmp_path), "--cap-requests", "3"]
            )
        assert error.value.code == 2 and "trial cap reached" in capsys.readouterr().out
    finally:
        monkeypatch.undo()


def test_cases_and_frozen_requests_carry_the_three_lists():
    cases = json.loads((RUN / "cases-m7-sfq.json").read_text())
    assert cases["proof"] == "m7-sfq" and len(cases["groups"]) == 9
    rows = [json.loads(line) for line in (RUN / "dry/m7-sfq/payloads.jsonl").read_text().splitlines()]
    assert len(rows) == 54
    assert all(
        all(isinstance(row["payload"].get(key), list) for key in ("standing_facts", "not_known_yet")) for row in rows
    )
    frozen = json.loads((RUN / "frozen-sha256.json").read_text())
    payloads = RUN / "dry/m7-sfq/payloads.jsonl"
    relative_payloads = ".plans/new-game-plan/step4-run/dry/m7-sfq/payloads.jsonl"
    assert frozen[relative_payloads] == hashlib.sha256(payloads.read_bytes()).hexdigest()
    assert {row["case"] for row in rows if "already_shown" not in row["payload"]} == {"M7-sfq-C9"}


def test_driver_exact(tmp_path, monkeypatch, capsys):
    approval = tmp_path / "approval"
    with pytest.raises(SystemExit) as error:
        trial_main(["--approval", str(approval)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sf", "--approval", str(approval)])
    assert error.value.code == 2
    capsys.readouterr()
    import scripts.step4_1c_trial_run as driver

    monkeypatch.setattr(
        driver,
        "run_cue_proof",
        lambda *args, **kwargs: {"stopped": "line limit reached", "requests": 2, "wall_mean_s": 1.5},
    )
    monkeypatch.setattr(driver, "check_approval", lambda *args: None)
    monkeypatch.setattr(driver, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "dummy")
    monkeypatch.setattr(driver, "frozen_hash_for", lambda *args: "hash")
    trial_main(["--proof", "m7-sfr", "--approval", str(approval)])
    assert capsys.readouterr().out == '{"requests": 2, "stopped": "line limit reached", "wall_mean_s": 1.5}\n'


def test_driver_requires_approval_and_worker_url_for_the_adopted_arm(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sfr"])
    assert error.value.code == 2
    approval = tmp_path / "approval"
    approval.write_text("m7-sfr")
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL", raising=False)
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sfr", "--approval", str(approval), "--live-dir", str(tmp_path)])
    assert error.value.code == 2
    assert "CLOUDFLARE_WORKER_URL is missing" in capsys.readouterr().out


def test_driver_stops_when_the_usd_cap_is_exhausted(tmp_path, monkeypatch, capsys):
    approval = tmp_path / "approval"
    approval.write_text("m7-sfr")
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "dummy")
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sfr", "--approval", str(approval), "--live-dir", str(tmp_path), "--cap-usd", "0"])
    assert error.value.code == 2 and capsys.readouterr().out.strip() == "trial cap reached"


def test_an_unknown_proof_is_refused(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        trial_main(["--proof", "m7-sfz", "--approval", str(tmp_path / "approval")])
    assert error.value.code == 2
    assert capsys.readouterr().out.strip() == "unknown proof: m7-sfz"


def test_a_proof_name_that_is_not_a_trial_proof_is_refused(tmp_path, capsys):
    for proof in ("m6", "m7-sf", "../m7-sfq"):
        with pytest.raises(SystemExit) as error:
            trial_main(["--proof", proof, "--approval", str(tmp_path / "approval")])
        assert error.value.code == 2
        assert capsys.readouterr().out.strip() == f"unknown proof: {proof}"


def test_the_default_cap_is_per_proof(tmp_path):
    (tmp_path / "ledger-m7-sfq.jsonl").write_text(
        "\n".join(json.dumps({"estimated_usd": 0.01}) for _ in range(130)) + "\n"
    )
    assert trial_remaining(tmp_path, 130, 0.13, ("m7-sfr",)) == pytest.approx((130, 0.13))
