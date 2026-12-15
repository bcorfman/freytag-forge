from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import scripts.step4_1c_trial_run as trial_run
from storygame.runtime import sync_derived

ROOT = Path(__file__).parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"
APPROVAL = (
    "Owner approval for the 1C handoff-telling check (2026-12-15): proofs m7-sfn (A2) and m7-sfo (B3), "
    "cases C1 and C3, 8 samples each, 32 lines, cap 60 requests / $0.06 per proof, inside the shared ceiling "
    "of 813 requests / $0.96 across every m7-sf proof."
)


def _rows(proof: str) -> list[dict]:
    return [json.loads(line) for line in (RUN / f"dry/{proof}/payloads.jsonl").read_text().splitlines() if line]


def test_n_and_o_requests_equal_the_rerun_requests():
    expected_cases = {
        "m7-sfn": ("7838a085bc02dcda9c0b687c1972e7331586573c5888a3806df8dc95e6baf023", "m7-sfg"),
        "m7-sfo": ("f2b7ee9fec5f16437aa3efd01f3f2ae1025271f1e19663c92ada8be7e1d8b7e5", "m7-sfm"),
    }
    frozen = json.loads((RUN / "frozen-sha256.json").read_text(encoding="utf-8"))
    for proof, (case_hash, baseline_proof) in expected_cases.items():
        case_path = RUN / f"cases-{proof}.json"
        assert hashlib.sha256(case_path.read_bytes()).hexdigest() == case_hash
        cases = json.loads(case_path.read_text(encoding="utf-8"))
        assert [group["id"].rsplit("-", 1)[-1] for group in cases["groups"]] == ["C1", "C3"]
        assert all(group["samples"] == 8 for group in cases["groups"])

        rows = _rows(proof)
        baseline = {row["case"].rsplit("-", 1)[-1]: row for row in _rows(baseline_proof) if row["sample"] == 1}
        assert len(rows) == 16
        for row in rows:
            reference = baseline[row["case"].rsplit("-", 1)[-1]]
            assert (row["system"], row["user"]) == (reference["system"], reference["user"])

        payload_path = f".plans/new-game-plan/step4-run/dry/{proof}/payloads.jsonl"
        assert payload_path in sync_derived.PROOF_RECORDS
        assert frozen[payload_path] == hashlib.sha256((ROOT / payload_path).read_bytes()).hexdigest()


def test_driver_arms_n_and_o(monkeypatch, tmp_path, capsys):
    approval = tmp_path / "approval"
    approval.write_text(APPROVAL)
    live = tmp_path / "live"
    live.mkdir()
    (live / "ledger-m7-sfn.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(10)))
    calls = []
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://dummy")
    monkeypatch.setattr(trial_run, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        trial_run,
        "run_cue_proof",
        lambda proof, **kwargs: calls.append((proof, kwargs)) or {"stopped": None, "requests": 0, "wall_mean_s": 0.0},
    )

    trial_run.main(["--arm", "n", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfn"
    assert calls[-1][1]["max_requests"] == 50
    assert calls[-1][1]["max_usd"] == pytest.approx(0.05)

    trial_run.main(["--arm", "o", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfo"
    assert calls[-1][1]["max_requests"] == 60
    assert calls[-1][1]["max_usd"] == pytest.approx(0.06)

    trial_run.main(["--arm", "o", "--smoke", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][1]["line_limit"] == 1
    assert trial_run.TRIAL_PROOFS[-2:] == ("m7-sfn", "m7-sfo")
    capsys.readouterr()

    (live / "ledger-m7-sfg.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(803)))
    with pytest.raises(SystemExit, match="2"):
        trial_run.main(["--arm", "o", "--approval", str(approval), "--live-dir", str(live)])
    assert capsys.readouterr().out == "trial cap reached\n"
