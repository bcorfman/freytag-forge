from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

import scripts.step4_1c_trial_run as trial_run
import storygame.runtime.draft_request as draft_request
from storygame.runtime.draft_screenplay import BRIEFING_LINES, SCREENPLAY_FORM, screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_cues import _final_reply, _prepare, line_settings

ROOT = Path(__file__).parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"
NK = ["The number under the hooded woman's hood."]
GROUP = {
    "id": "omit",
    "cue": "nudge_follow",
    "story": "continuity-initiative",
    "scene": "1C",
    "prelude": ["Watch the ramp.", "Watch the ramp."],
    "expect_lines": [],
    "samples": 1,
    "commands": [{"id": "command", "text": "Creep along the pallets to the last one."}],
}


def _request(omit=(), not_known_yet=NK):
    state = _prepare(GROUP, [])
    assert state is not None
    captured = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, GROUP)

    if omit is None:
        run_draft_line(copy.deepcopy(state), GROUP["commands"][0]["text"], model)
    else:
        with screenplay_form(not_known_yet, omit=omit):
            run_draft_line(copy.deepcopy(state), GROUP["commands"][0]["text"], model)
    return captured[-1], render_draft(captured[-1])


def _without_section(lines, heading, item_count):
    result = []
    index = 0
    while index < len(lines):
        if lines[index] == heading:
            index += 1
            for _ in range(item_count):
                assert lines[index].startswith("- ")
                index += 1
            continue
        result.append(lines[index])
        index += 1
    return result


def test_omit_drops_exactly_one_list_and_its_briefing():
    full, (full_system, full_user) = _request()
    for name in ("standing_facts", "already_shown", "not_known_yet"):
        payload, (system, user) = _request([name])
        expected = {key: value for key, value in full.items() if key != name}
        expected["instructions"] = [line for line in full["instructions"] if line not in BRIEFING_LINES[name]]
        assert payload == expected
        for key in ("standing_facts", "already_shown", "not_known_yet"):
            assert (key in payload) is (key != name)
            if key != name:
                assert payload[key] == full[key]
        assert system.splitlines() == [line for line in full_system.splitlines() if line not in BRIEFING_LINES[name]]
        assert user.splitlines() == _without_section(
            full_user.splitlines(), f"{name.replace('_', ' ').upper()}:", len(full[name])
        )

    empty, (empty_system, empty_user) = _request(["standing_facts", "already_shown", "not_known_yet"])
    switched_off, switched_off_rendered = _request(None)
    assert not {"standing_facts", "already_shown", "not_known_yet"} & empty.keys()
    assert not any(line in empty_system for lines in BRIEFING_LINES.values() for line in lines)
    assert not any(f"{name.upper()}:" in empty_user for name in ("standing_facts", "already_shown", "not_known_yet"))
    assert empty == switched_off and (empty_system, empty_user) == switched_off_rendered


def test_omit_default_is_byte_identical():
    default, _ = _request()
    empty_tuple, _ = _request(())
    empty_frozen, _ = _request(frozenset())
    assert default == empty_tuple == empty_frozen
    with screenplay_form(NK):
        assert SCREENPLAY_FORM.get().omit == frozenset()
        with pytest.raises(FrozenInstanceError):
            SCREENPLAY_FORM.get().omit = frozenset({"standing_facts"})


def test_omit_rejects_unknown_names_and_keeps_blocked_checks(monkeypatch):
    with pytest.raises(ValueError, match="unknown screenplay list: 'outline'"), screenplay_form(NK, omit=["outline"]):
        pass
    assert SCREENPLAY_FORM.get() is None
    with pytest.raises(ValueError, match="numbers run in order"):
        _request(["not_known_yet"], ["Whether the blanket numbers run in order."])
    monkeypatch.setattr(draft_request, "blocked_terms_for_scene", lambda _package, _scene: frozenset({"water pallets"}))
    with pytest.raises(ValueError, match="standing fact contains a blocked term: 'water pallets'"):
        _request(["standing_facts"])


def test_line_settings_passes_omit_through():
    group = {"request_form": "screenplay", "not_known_yet": NK, "omit": ["standing_facts"]}
    _, form = line_settings(group, 1)
    with form:
        assert SCREENPLAY_FORM.get().omit == frozenset({"standing_facts"})
        assert SCREENPLAY_FORM.get().not_known_yet == tuple(NK)
    _, form = line_settings({"request_form": "screenplay", "not_known_yet": NK}, 1)
    with form:
        assert SCREENPLAY_FORM.get().omit == frozenset()
    for omit in ("standing_facts", [3]):
        with pytest.raises(ValueError, match="screenplay omit must be a list of strings"):
            line_settings({"request_form": "screenplay", "not_known_yet": NK, "omit": omit}, 1)
    with pytest.raises(ValueError, match="unknown screenplay list: 'x'"):
        line_settings({"request_form": "screenplay", "not_known_yet": NK, "omit": ["x"]}, 1)
    _, form = line_settings({"omit": ["x"]}, 1)
    with form:
        assert SCREENPLAY_FORM.get() is None


def test_diagnostic_requests_are_b_minus_one_list():
    def rows(path, case, samples):
        return {
            row["sample"]: row
            for row in (json.loads(line) for line in path.read_text().splitlines())
            if row["case"] == case and row["sample"] in samples
        }

    baseline = rows(RUN / "dry/m7-sfb/payloads.jsonl", "M7-sfb-C6", {1})[1]
    sfc = rows(RUN / "dry/m7-sfc/payloads.jsonl", "M7-sfc-C6", set(range(1, 7)))
    sfd = rows(RUN / "dry/m7-sfd/payloads.jsonl", "M7-sfd-C6", set(range(1, 7)))
    for row in sfc.values():
        assert row["user"].splitlines() == _without_section(
            baseline["user"].splitlines(), "STANDING FACTS:", len(baseline["payload"]["standing_facts"])
        )
        assert row["system"].splitlines() == [
            line for line in baseline["system"].splitlines() if line not in BRIEFING_LINES["standing_facts"]
        ]
    for row in sfd.values():
        assert row["user"].splitlines() == _without_section(
            baseline["user"].splitlines(), "ALREADY SHOWN:", len(baseline["payload"]["already_shown"])
        )
        assert row["system"].splitlines() == [
            line for line in baseline["system"].splitlines() if line not in BRIEFING_LINES["already_shown"]
        ]
    expected_hashes = {
        "m7-sfc": ("cases-m7-sfc.json", "445c30f0a33a0f35361bf33167a6fb76f279b2eb9feb192836fa5a08c77c1c8f"),
        "m7-sfd": ("cases-m7-sfd.json", "8f578de216d6df74ae7847db1ed353b5c499bc5aee915f4d8f7f70898aedb698"),
    }
    frozen = json.loads((RUN / "frozen-sha256.json").read_text())
    from storygame.runtime import sync_derived

    for proof, (case_name, case_hash) in expected_hashes.items():
        case_path = RUN / case_name
        payload_path = f".plans/new-game-plan/step4-run/dry/{proof}/payloads.jsonl"
        assert hashlib.sha256(case_path.read_bytes()).hexdigest() == case_hash
        assert payload_path in sync_derived.PROOF_RECORDS
        assert frozen[payload_path] == hashlib.sha256((ROOT / payload_path).read_bytes()).hexdigest()


def test_driver_diagnostic_arms_and_cap_groups(monkeypatch, tmp_path, capsys):
    assert trial_run.CAP_GROUPS == {
        "a": ("m7-sfa", "m7-sfb"),
        "b": ("m7-sfa", "m7-sfb"),
        "c": ("m7-sfc", "m7-sfd"),
        "d": ("m7-sfc", "m7-sfd"),
        "g": ("m7-sfg", "m7-sfh"),
        "h": ("m7-sfg", "m7-sfh"),
        "i": ("m7-sfi", "m7-sfj"),
        "j": ("m7-sfi", "m7-sfj"),
        "k": ("m7-sfk", "m7-sfl"),
        "l": ("m7-sfk", "m7-sfl"),
        "m": ("m7-sfm",),
        "n": ("m7-sfn",),
        "o": ("m7-sfo",),
    }
    assert trial_run.CAP_DEFAULTS == {
        "a": (330, 0.40),
        "b": (330, 0.40),
        "c": (40, 0.05),
        "d": (40, 0.05),
        "g": (243, 0.24),
        "h": (243, 0.24),
        "i": (149, 0.15),
        "j": (149, 0.15),
        "k": (100, 0.10),
        "l": (100, 0.10),
        "m": (130, 0.13),
        "n": (60, 0.06),
        "o": (60, 0.06),
    }
    calls = []
    approval = tmp_path / "approval"
    approval.write_text("m7-sfa m7-sfb m7-sfc m7-sfd")
    live = tmp_path / "live"
    live.mkdir()
    for proof, count, cost in (("m7-sfa", 100, 0.001), ("m7-sfb", 94, 0.001), ("m7-sfc", 5, 0.002)):
        (live / f"ledger-{proof}.jsonl").write_text(
            "".join(json.dumps({"estimated_usd": cost}) + "\n" for _ in range(count))
        )
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://dummy")
    monkeypatch.setattr(trial_run, "live_transport", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        trial_run,
        "run_cue_proof",
        lambda proof, **kwargs: calls.append((proof, kwargs)) or {"stopped": None, "requests": 0, "wall_mean_s": 0.0},
    )
    trial_run.main(["--arm", "c", "--smoke", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0] == "m7-sfc" and calls[-1][1]["line_limit"] == 1
    assert calls[-1][1]["max_requests"] == 35 and calls[-1][1]["max_usd"] == pytest.approx(0.04)
    assert str(calls[-1][1]["cases_path"]).endswith("cases-m7-sfc.json")
    trial_run.main(
        [
            "--arm",
            "d",
            "--resume",
            "--approval",
            str(approval),
            "--live-dir",
            str(live),
            "--cap-requests",
            "6",
            "--cap-usd",
            "0.02",
        ]
    )
    assert calls[-1][0] == "m7-sfd" and calls[-1][1]["resume"] and calls[-1][1]["line_limit"] is None
    assert calls[-1][1]["max_requests"] == 1 and calls[-1][1]["max_usd"] == pytest.approx(0.01)
    trial_run.main(["--arm", "a", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][1]["max_requests"] == 136 and calls[-1][1]["max_usd"] == pytest.approx(0.206)
    capsys.readouterr()
    with pytest.raises(SystemExit) as error:
        trial_run.main(["--arm", "d", "--approval", str(approval), "--live-dir", str(live), "--cap-requests", "5"])
    assert error.value.code == 2 and capsys.readouterr().out.strip() == "trial cap reached"
    assert trial_run.trial_remaining(live, 40, 0.05, ("m7-sfc", "m7-sfd")) == (35, pytest.approx(0.04))
    assert trial_run.trial_remaining(live, 330, 0.4) == (136, pytest.approx(0.206))
    short_approval = tmp_path / "short"
    short_approval.write_text("m7-sfa m7-sfb")
    with pytest.raises(SystemExit):
        trial_run.main(["--arm", "c", "--approval", str(short_approval), "--live-dir", str(live)])
    assert "m7-sfc" in capsys.readouterr().out
