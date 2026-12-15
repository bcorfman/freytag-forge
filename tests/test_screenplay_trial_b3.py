from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import scripts.step4_1c_trial_run as trial_run
from storygame.runtime import sync_derived
from storygame.runtime.draft_screenplay import BRIEFING_LINES

ROOT = Path(__file__).parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"
APPROVAL = (
    "Owner approval for the 1C adjust round (2026-12-15): proof m7-sfm (arm B3 = B2 without the NOT KNOWN "
    "YET list, all nine 1C cases, 6 samples each, 54 lines, cap 130 requests / $0.13), inside the shared "
    "ceiling of 813 requests / $0.96 across every m7-sf proof."
)


def _rows(proof):
    return [json.loads(line) for line in (RUN / f"dry/{proof}/payloads.jsonl").read_text().splitlines() if line]


def _without_not_known_yet(lines, item_count):
    start = lines.index("NOT KNOWN YET:")
    return lines[:start] + lines[start + item_count + 1 :]


def test_b3_requests_are_b2_minus_not_known_yet():
    cases_path = RUN / "cases-m7-sfm.json"
    assert hashlib.sha256(cases_path.read_bytes()).hexdigest() == (
        "e189fc7156855a3c6e13a5a9e2a756c21c7426cfe61d5e9e1f730f611fea9d11"
    )
    cases = json.loads(cases_path.read_text())
    assert [group["id"].rsplit("-", 1)[-1] for group in cases["groups"]] == [
        "C6",
        "C1",
        "C2",
        "C3",
        "C4",
        "C5",
        "C7",
        "C8",
        "C9",
    ]
    assert all(group["omit"] == ["not_known_yet"] for group in cases["groups"])

    baseline = {(row["case"].rsplit("-", 1)[-1], row["sample"]): row for row in _rows("m7-sfh")}
    rows = _rows("m7-sfm")
    assert len(rows) == 54
    for row in rows:
        reference = baseline[(row["case"].rsplit("-", 1)[-1], row["sample"])]
        assert row["system"].splitlines() == [
            line for line in reference["system"].splitlines() if line not in BRIEFING_LINES["not_known_yet"]
        ]
        assert row["user"].splitlines() == _without_not_known_yet(
            reference["user"].splitlines(), len(reference["payload"]["not_known_yet"])
        )
        assert "not_known_yet" not in row["payload"]
        assert row["payload"]["standing_facts"] == reference["payload"]["standing_facts"]
        assert row["payload"].get("already_shown") == reference["payload"].get("already_shown")

    payload_path = ".plans/new-game-plan/step4-run/dry/m7-sfm/payloads.jsonl"
    frozen = json.loads((RUN / "frozen-sha256.json").read_text())
    assert payload_path in sync_derived.PROOF_RECORDS
    assert frozen[payload_path] == hashlib.sha256((ROOT / payload_path).read_bytes()).hexdigest()


def test_driver_arm_m(monkeypatch, tmp_path, capsys):
    approval = tmp_path / "approval"
    approval.write_text(APPROVAL)
    live = tmp_path / "live"
    live.mkdir()
    (live / "ledger-m7-sfm.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(10)))
    calls = []
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://dummy")
    monkeypatch.setattr(trial_run, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        trial_run,
        "run_cue_proof",
        lambda proof, **kwargs: calls.append((proof, kwargs)) or {"stopped": None, "requests": 0, "wall_mean_s": 0.0},
    )

    trial_run.main(["--arm", "m", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfm"
    assert str(calls[-1][1]["cases_path"]).endswith("cases-m7-sfm.json")
    assert calls[-1][1]["max_requests"] == 120
    assert calls[-1][1]["max_usd"] == pytest.approx(0.12)

    trial_run.main(["--arm", "m", "--smoke", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][1]["line_limit"] == 1
    trial_run.main(["--arm", "m", "--resume", "--groups", "C6", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][1]["groups"] == ["C6"]
    assert calls[-1][1]["resume"] is True
    assert trial_run.TRIAL_PROOFS[-3] == "m7-sfm"
    capsys.readouterr()

    (live / "ledger-m7-sfg.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(803)))
    with pytest.raises(SystemExit, match="2"):
        trial_run.main(["--arm", "m", "--approval", str(approval), "--live-dir", str(live)])
    assert capsys.readouterr().out == "trial cap reached\n"
