from __future__ import annotations

import json
from pathlib import Path

import storygame.runtime.step4_cues as step4_cues
from storygame.runtime.step4_cues import run_dry
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).parents[1]
CASES_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def _write_cases(tmp_path: Path, group: dict) -> Path:
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"version": 1, "proof": "m7", "groups": [group]}), encoding="utf-8")
    return path


def test_scripted_first_is_not_counted(tmp_path: Path) -> None:
    group = {
        "id": "inline-near-miss",
        "cue": "near_miss",
        "story": "continuity-initiative",
        "scene": "1A",
        "prelude": [],
        "scripted_first": {"discovery": "o1", "about": []},
        "expect_lines": ["The listed discovery was not earned.", "Answer the attempt without it."],
        "samples": 1,
        "commands": [{"id": "inline-near-miss-command", "text": "Study the workstation lamp."}],
    }
    summary = run_dry(_write_cases(tmp_path, group), tmp_path / "out")
    assert summary["lines"] == 0
    assert summary["requests"] == 0
    assert summary["missing_line"] == []
    assert len((tmp_path / "out/payloads.jsonl").read_text(encoding="utf-8").splitlines()) == 0


def test_payloads_are_byte_deterministic(tmp_path: Path) -> None:
    cases = _write_cases(
        tmp_path,
        {
            "id": "inline-pressure",
            "cue": "pressure",
            "story": "continuity-initiative",
            "scene": "1A",
            "prelude": [],
            "expect_lines": [],
            "samples": 1,
            "commands": [{"id": "inline-pressure-command", "text": "Study the mug of tea."}],
        },
    )
    first = tmp_path / "first"
    second = tmp_path / "second"
    run_dry(cases, first)
    run_dry(cases, second)
    assert (first / "payloads.jsonl").read_bytes() == (second / "payloads.jsonl").read_bytes()
    assert (first / "summary.json").read_bytes() == (second / "summary.json").read_bytes()


def test_frozen_m6_and_m7_reach_every_line(tmp_path: Path) -> None:
    paths = []
    for name in ("cases-m6.json", "cases-m7.json"):
        path = tmp_path / name
        path.write_text(json.dumps(sw_frozen_data(json.loads((CASES_ROOT / name).read_text()))), encoding="utf-8")
        paths.append(path)
    m6 = run_dry(paths[0], tmp_path / "m6")
    m7 = run_dry(paths[1], tmp_path / "m7")
    assert m6["lines"] == 36
    assert m6["requests"] == 36
    assert m6["missing_line"] == []
    assert len(m6["setup_failures"]) == 9
    assert m7 == {"lines": 12, "requests": 12, "missing_line": [], "setup_failures": []}


def test_dry_run_never_uses_live_transport(monkeypatch, tmp_path: Path) -> None:
    def fail(*_args, **_kwargs):
        raise AssertionError("live transport was called")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    summary = run_dry(
        _write_cases(
            tmp_path,
            {
                "id": "inline-pressure",
                "cue": "pressure",
                "story": "continuity-initiative",
                "scene": "1A",
                "prelude": [],
                "expect_lines": [],
                "samples": 1,
                "commands": [{"id": "inline-pressure-command", "text": "Study the mug of tea."}],
            },
        ),
        tmp_path / "out",
    )
    assert summary["setup_failures"] == []


def test_the_reveal_guard_holds_closing_on_2a_and_2b_but_not_3b(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / "cases-m6.json"
    path.write_text(
        json.dumps(sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text()))), encoding="utf-8"
    )
    cases = step4_cues.load_cases(path)
    seen: dict[str, bool] = {}
    real = step4_cues.run_draft_line

    def record(state, text, model, **kwargs):
        result = real(state, text, model, **kwargs)
        seen["closing"] = any(cue.kind == "closing" for item in result.records for cue in item.cues)
        return result

    monkeypatch.setattr(step4_cues, "run_draft_line", record)
    cued = {}
    for group in cases["groups"]:
        if group["cue"] == "closing":
            step4_cues._run_line(step4_cues._prepare(group, []), group, group["commands"][0], 1, [])
            cued[group["id"]] = seen["closing"]

    assert cued == {
        "M6-closing-ci-3B": True,
        "M6-closing-ci-2B": False,
        "M6-closing-ci-2A": True,
        "M6-reveal-ci-2A": False,
    }


def _m6_group(group_id: str) -> dict:
    cases = sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text()))
    return next(group for group in cases["groups"] if group["id"] == group_id)


def _run_m6_group(group: dict):
    failures: list[dict] = []
    state = step4_cues._prepare(group, failures)
    assert failures == []
    assert state is not None
    return step4_cues.run_draft_line(
        state,
        group["commands"][0]["text"],
        lambda request: step4_cues._raw_reply({"about": ["inspector badges"]}, request),
        line_index=1,
    )


def test_the_rebuilt_2a_closing_case_publishes_the_kept_promise_line_once() -> None:
    result = _run_m6_group(_m6_group("M6-closing-ci-2A"))
    line = "Looking at it again will not change it. Keep it the way you said you would."

    assert result.published.count(line) == 1
    events = [event.event for record in result.records for event in record.thread_events]
    assert "closing_cue_sent" in events
    assert "closed_empty" in events


def test_the_2a_reveal_check_offers_the_badge_reveal() -> None:
    result = _run_m6_group(_m6_group("M6-reveal-ci-2A"))

    assert any(reveal_id == "k_sl_2a_e_r1" for record in result.records for reveal_id in record.offered.values())


def test_the_2a_reveal_check_is_a_first_look() -> None:
    cases = json.loads((CASES_ROOT / "cases-m6.json").read_text(encoding="utf-8"))
    reveal = next(group for group in cases["groups"] if group["id"] == "M6-reveal-ci-2A")

    assert reveal["commands"][0]["text"] == "Inspect the inspector badges closely."
    assert len(reveal["prelude"]) == 1
    assert reveal["prelude"][0]["text"].startswith("Promise Brandon")


def test_the_2a_reveal_check_request_offers_the_badge_reveal(tmp_path: Path) -> None:
    cases = sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text(encoding="utf-8")))
    group = next(group for group in cases["groups"] if group["id"] == "M6-reveal-ci-2A")
    failures: list[dict] = []
    state = step4_cues._prepare(group, failures)
    seen = {}

    def model(request):
        seen.update(request.handles)
        return step4_cues._raw_reply({"about": ["inspector badges"]}, request)

    step4_cues.run_draft_line(state, group["commands"][0]["text"], model, line_index=1)

    assert failures == []
    assert seen and "k_sl_2a_e_r1" in seen.values()
    assert group["commands"][0]["text"] == "Inspect the inspector badges closely."


def test_the_2a_badge_reveal_condition_reads_as_a_close_look() -> None:
    group = _m6_group("M6-reveal-ci-2A")
    failures: list[dict] = []
    state = step4_cues._prepare(group, failures)
    assert failures == []
    assert state is not None
    requests = []

    def model(request):
        _system, user, _payload = step4_cues._request_payload(request)
        requests.append(user)
        return step4_cues._raw_reply({"about": ["inspector badges"]}, request)

    step4_cues.run_draft_line(state, group["commands"][0]["text"], model, line_index=1)

    assert requests
    assert "- o2: looks closely at the inspector badges or asks Brandon how they were made." in requests[0]
    assert "or " + "checks the badges" not in requests[0]


def test_the_other_m6_groups_are_unchanged_by_the_reveal_rebuild(tmp_path: Path) -> None:
    cases = sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text(encoding="utf-8")))
    path = tmp_path / "cases-m6.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    out = tmp_path / "out"
    run_dry(path, out)

    committed = [
        json.loads(line)
        for line in (CASES_ROOT / "dry/m6/payloads.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    rebuilt = [
        json.loads(line) for line in (out / "payloads.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    committed_other = [row for row in committed if row["case"] != "M6-reveal-ci-2A"]
    rebuilt_other = [row for row in rebuilt if row["case"] != "M6-reveal-ci-2A"]

    assert rebuilt_other == committed_other


def test_the_2a_closing_case_does_not_offer_the_badge_reveal() -> None:
    result = _run_m6_group(_m6_group("M6-closing-ci-2A"))

    assert all("k_sl_2a_e_r1" not in record.offered.values() for record in result.records)


def test_the_other_m6_groups_are_unchanged() -> None:
    groups = sw_frozen_data(json.loads((CASES_ROOT / "cases-m6.json").read_text()))["groups"]
    pairs = [(group["id"], group["cue"]) for group in groups]

    assert pairs == [
        ("M6-pressure-ci-2B", "pressure"),
        ("M6-pressure-ci-2C", "pressure"),
        ("M6-closing-ci-3B", "closing"),
        ("M6-closing-ci-2B", "closing"),
        ("M6-closing-ci-2A", "closing"),
        ("M6-reveal-ci-2A", "closing"),
        ("M6-near-miss-ci-1A", "near_miss"),
        ("M6-near-miss-ci-1B", "near_miss"),
        ("M6-near-miss-lh-1A", "near_miss"),
        ("M6-remembered-ci-1A", "remembered"),
        ("M6-remembered-ci-1B", "remembered"),
        ("M6-remembered-lh-1A", "remembered"),
        ("M6-role-ci-1A", "role"),
        ("M6-role-ci-1B", "role"),
        ("M6-role-lh-1A", "role"),
    ]
