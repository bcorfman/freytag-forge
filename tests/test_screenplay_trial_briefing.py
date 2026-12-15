from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

import scripts.step4_1c_trial_run as trial_run
from storygame.runtime.draft_screenplay import BRIEFING_LINES, SCREENPLAY_FORM, screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_cues import _final_reply, _prepare, line_settings

ROOT = Path(__file__).parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"
NK = ["The number under the hooded woman's hood."]
DROPPED = ["Do not let any character guess it.", "If the player asks, the answer stays unclear."]
GROUP = {
    "id": "briefing",
    "cue": "nudge_follow",
    "story": "continuity-initiative",
    "scene": "1C",
    "prelude": ["Watch the ramp.", "Watch the ramp."],
    "expect_lines": [],
    "samples": 1,
    "line_rule": "own_line",
    "commands": [{"id": "command", "text": "Compare the number on the blanket with Josephine's number sequence."}],
}


def _request(briefing_omit=()):
    state = _prepare(GROUP, [])
    assert state is not None
    captured = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, GROUP)

    with screenplay_form(NK, briefing_omit=briefing_omit):
        run_draft_line(copy.deepcopy(state), GROUP["commands"][0]["text"], model)
    payload = captured[-1]
    return payload, render_draft(payload)


def _without_section(lines, heading, item_count):
    result = []
    index = 0
    while index < len(lines):
        if lines[index] == heading:
            index += item_count + 1
            continue
        result.append(lines[index])
        index += 1
    return result


def test_briefing_omit_drops_only_named_lines():
    full, _ = _request()
    dropped, _ = _request(DROPPED)
    assert dropped["instructions"] == [line for line in full["instructions"] if line not in DROPPED]
    for key in ("not_known_yet", "standing_facts", "already_shown"):
        assert dropped[key] == full[key]
    assert _request([])[0] == full
    all_lines, _ = _request([line for lines in BRIEFING_LINES.values() for line in lines])
    assert all_lines["not_known_yet"] == full["not_known_yet"]
    assert all_lines["standing_facts"] == full["standing_facts"]
    assert all_lines["already_shown"] == full["already_shown"]
    assert not any(line in all_lines["instructions"] for lines in BRIEFING_LINES.values() for line in lines)


def test_briefing_omit_validation():
    with (
        pytest.raises(ValueError, match="unknown briefing line: 'Say nothing.'"),
        screenplay_form(NK, briefing_omit=["Say nothing."]),
    ):
        pass
    assert SCREENPLAY_FORM.get() is None
    with screenplay_form(NK):
        assert SCREENPLAY_FORM.get().briefing_omit == frozenset()
        with pytest.raises(FrozenInstanceError):
            SCREENPLAY_FORM.get().briefing_omit = frozenset({DROPPED[0]})
    _, form = line_settings({"request_form": "screenplay", "not_known_yet": NK, "briefing_omit": [DROPPED[0]]}, 1)
    with form:
        assert SCREENPLAY_FORM.get().briefing_omit == frozenset({DROPPED[0]})
    for value in ("x", [3]):
        with pytest.raises(ValueError, match="screenplay briefing_omit must be a list of strings"):
            line_settings({"request_form": "screenplay", "not_known_yet": NK, "briefing_omit": value}, 1)
    with pytest.raises(ValueError, match="unknown briefing line: 'Say nothing.'"):
        line_settings({"request_form": "screenplay", "not_known_yet": NK, "briefing_omit": ["Say nothing."]}, 1)


def test_diagnostic_requests_are_b2_minus_the_named_lines():
    def rows(proof):
        return [json.loads(line) for line in (RUN / f"dry/{proof}/payloads.jsonl").read_text().splitlines() if line]

    baseline = rows("m7-sfh")
    sfh = {(row["case"].split("-")[-1], row["sample"]): row for row in baseline}
    for proof in ("m7-sfk", "m7-sfl"):
        assert len(rows(proof)) == 24
    for proof in ("m7-sfk", "m7-sfl"):
        current = {(row["case"].split("-")[-1], row["sample"]): row for row in rows(proof)}
        for key, row in current.items():
            base = sfh[key]
            if proof == "m7-sfk":
                assert row["user"].splitlines() == _without_section(
                    base["user"].splitlines(), "NOT KNOWN YET:", len(base["payload"]["not_known_yet"])
                )
                assert row["system"].splitlines() == [
                    line for line in base["system"].splitlines() if line not in BRIEFING_LINES["not_known_yet"]
                ]
            else:
                assert row["user"] == base["user"]
                assert row["system"].splitlines() == [
                    line for line in base["system"].splitlines() if line not in DROPPED
                ]
    expected = {
        "m7-sfk": "d853d84f2eea7891adcea3a76d99c24812ed6b57b3189da6b5bebaa6ca139b70",
        "m7-sfl": "8ff91ce4ba422c5b9fd6fcbb8ff0fb5428033b296b31abb2b069f467c45f26a7",
    }
    for proof, digest in expected.items():
        assert hashlib.sha256((RUN / f"cases-{proof}.json").read_bytes()).hexdigest() == digest
        assert [group["id"] for group in json.loads((RUN / f"cases-{proof}.json").read_text())["groups"]] == [
            f"M7-sf{proof[-1]}-{suffix}" for suffix in ("C5", "C8", "C1", "C2")
        ]


def test_driver_arms_k_and_l(monkeypatch, tmp_path, capsys):
    approval = tmp_path / "approval"
    approval.write_text(
        "Owner approval for the 1C NOT KNOWN YET diagnostic (2026-12-15): proofs m7-sfk and m7-sfl "
        "(cases C5, C8, C1 and C2, 6 samples each, 48 lines, cap 100 requests / $0.10), inside the shared "
        "ceiling of 813 requests / $0.96 across every m7-sf proof."
    )
    live = tmp_path / "live"
    live.mkdir()
    calls = []
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://dummy")
    monkeypatch.setattr(trial_run, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        trial_run,
        "run_cue_proof",
        lambda proof, **kwargs: calls.append((proof, kwargs)) or {"stopped": None, "requests": 0, "wall_mean_s": 0.0},
    )
    (live / "ledger-m7-sfk.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(10)))
    trial_run.main(["--arm", "k", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfk"
    assert calls[-1][1]["max_requests"] == 90
    assert calls[-1][1]["max_usd"] == pytest.approx(0.09)
    trial_run.main(["--arm", "l", "--groups", "C5", "--resume", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfl"
    assert calls[-1][1]["groups"] == ["C5"]
    assert calls[-1][1]["resume"] is True
    capsys.readouterr()
    (live / "ledger-m7-sfg.jsonl").write_text("".join('{"estimated_usd": 0.001}\n' for _ in range(803)))
    with pytest.raises(SystemExit, match="2"):
        trial_run.main(["--arm", "k", "--approval", str(approval), "--live-dir", str(live)])
    assert capsys.readouterr().out == "trial cap reached\n"
