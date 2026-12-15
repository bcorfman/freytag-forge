from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scripts import step4_1c_trial_run as trial_run
from storygame.runtime.step4_live import RefusedToStart
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import PINNED_MODEL
from tests.test_step4_live_cues import _factory

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"


def test_rerun_requests_equal_the_trial_requests():
    for new, old in (("m7-sfg", "m7-sfa"), ("m7-sfh", "m7-sfb")):
        new_rows = {(row["case"].split("-")[-1], row["sample"]): row for row in _rows(new)}
        old_rows = {(row["case"].split("-")[-1], row["sample"]): row for row in _rows(old)}
        assert len(new_rows) == len(old_rows) == 54
        for key, row in new_rows.items():
            assert (row["system"], row["user"]) == (old_rows[key]["system"], old_rows[key]["user"])


def test_sweep_cases_cover_every_scene():
    expected = ["LH1A", "1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C", "LH1B"]
    for proof in ("m7-sfi", "m7-sfj"):
        cases = json.loads((RUN / f"cases-{proof}.json").read_text())
        assert len(cases["groups"]) == 11
        assert [group["id"].split("-")[-1] for group in cases["groups"]] == expected
        assert all(group["samples"] == 3 and group["line_rule"] == "own_line" for group in cases["groups"])
    assert all("request_form" not in group for group in json.loads((RUN / "cases-m7-sfi.json").read_text())["groups"])
    sfj = json.loads((RUN / "cases-m7-sfj.json").read_text())["groups"]
    assert all(group["request_form"] == "screenplay" for group in sfj)
    assert sfj[3]["not_known_yet"] == ["The number under the hooded woman's hood."]
    assert all(group["not_known_yet"] == [] for group in sfj[:3] + sfj[4:])
    expected_hashes = {
        "m7-sfg": "a5da8a787e807de7f8502cda8ad083da108849ff8ed9e48e8901226c747fbcac",
        "m7-sfh": "2092fcb8c1bfb15672b0b8fd7a0c199609de75da1f9625c30b7838a50076d134",
        "m7-sfi": "f61f3da6e72c76dacefcbefe140287d4ba9dcd0b10e0ba74778049aec680bdc9",
        "m7-sfj": "b0fded006b49b8f601c8c8f5f6ac076129f7f3ada8395f35614ac9a39494fcb7",
    }
    for proof, digest in expected_hashes.items():
        assert hashlib.sha256((RUN / f"cases-{proof}.json").read_bytes()).hexdigest() == digest


def _rows(proof):
    return [json.loads(line) for line in (RUN / f"dry/{proof}/payloads.jsonl").read_text().splitlines() if line]


def test_driver_new_arms_caps_and_ceiling():
    assert trial_run.CAP_GROUPS["g"] == ("m7-sfg", "m7-sfh")
    assert trial_run.CAP_GROUPS["i"] == ("m7-sfi", "m7-sfj")
    assert trial_run.TRIAL_CEILING == (813, 0.96)
    assert trial_run.TRIAL_PROOFS[-9:] == (
        "m7-sfg",
        "m7-sfh",
        "m7-sfi",
        "m7-sfj",
        "m7-sfk",
        "m7-sfl",
        "m7-sfm",
        "m7-sfn",
        "m7-sfo",
    )


def test_run_cue_proof_groups_filter(tmp_path):
    source = json.loads((RUN / "cases-m7-sfg.json").read_text())
    selected = [group for group in source["groups"] if group["id"].endswith(("-C6", "-C4"))]
    for group in selected:
        group["samples"] = 1
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"proof": "m6", "groups": selected}))
    payloads = tmp_path / "payloads.jsonl"
    rows = _rows("m7-sfg")
    selected_ids = {group["id"] for group in selected}
    payloads.write_text(
        "".join(json.dumps(row) + "\n" for row in rows if row["case"] in selected_ids and row["sample"] == 1)
    )
    approval = tmp_path / "approval"
    approval.write_text("m7-sfg")

    def run(groups):
        live = tmp_path / ("live-" + ("none" if groups is None else "-".join(groups)))
        live.mkdir()
        (live / "smoke.json").write_text(json.dumps({"ok": True, "revision": "rev-1", "llama_model": PINNED_MODEL}))
        (live / "report-gate_s.json").write_text("{}")
        (live / "ledger-gate_s.jsonl").write_text("")
        (live / "lines-gate_s.jsonl").write_text(json.dumps({}) + "\n")
        return run_cue_proof(
            "m7-sfg",
            cases_path=cases,
            payloads_path=payloads,
            live_dir=live,
            transport_factory=_factory([]),
            approval_path=approval,
            groups=groups,
        )

    assert run(["C4"])["lines"] == 1
    with __import__("pytest").raises(RefusedToStart, match="^unknown group: C9$"):
        run(["C9"])
    assert run(["C6", "C4"])["lines"] == 2
    assert run(None)["lines"] == 2
