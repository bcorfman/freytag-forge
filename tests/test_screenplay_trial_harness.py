from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.screenplay_trial_blind_sheet import build_sheet
from scripts.screenplay_trial_blind_sheet import main as blind_main
from scripts.screenplay_trial_score import compare, replies_markdown, score_rows
from scripts.screenplay_trial_score import main as score_main
from scripts.step4_1c_trial_run import main as trial_main
from scripts.step4_1c_trial_run import trial_remaining
from storygame.runtime.draft_screenplay import SCREENPLAY_FORM
from storygame.runtime.step4_cues import _final_reply, _review_reply, line_settings
from storygame.runtime.step4_live_cues import run_cue_proof
from storygame.runtime.step4_runner import PINNED_MODEL, TransportReply
from storygame.story_package.loader import load_story_package
from tests.story_words import sw_frozen_data

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"


def _group(**extra):
    value = {"prelude": ["Watch the ramp.", "Watch the ramp."], "line_rule": "own_line"}
    value.update(extra)
    return value


def test_own_line_rule_puts_every_sample_on_a_fresh_line():
    assert line_settings(_group(), 1)[0] == 3
    assert line_settings({"prelude": ["x", "y"]}, 1)[0] == 1
    with pytest.raises(ValueError, match="other"):
        line_settings(_group(line_rule="other"), 1)


def test_screenplay_request_form_switches_only_the_test_command():
    line, form = line_settings(_group(request_form="screenplay", not_known_yet=["A fact"]), 1)
    assert line == 3
    assert SCREENPLAY_FORM.get() is None
    with form:
        assert SCREENPLAY_FORM.get().not_known_yet == ("A fact",)
    with pytest.raises(ValueError, match="list of strings"):
        line_settings(_group(request_form="screenplay"), 1)
    with pytest.raises(ValueError, match="x"):
        line_settings(_group(request_form="x"), 1)


def test_run_cue_proof_honours_line_limit_cap_and_resume(tmp_path):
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


def _score_row(case, *, facts=(), outcome="committed", stop=None, refusals=(), prose="", published=""):
    return {
        "case": f"M7-sfb-{case}",
        "sample": 1,
        "stop": stop,
        "published": published,
        "records": [
            {
                "outcome": outcome,
                "committed_facts": list(facts),
                "refusals": list(refusals),
                "draft_prose": prose,
            }
        ],
    }


def _score(rows, **kwargs):
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    return score_rows(rows, package=package, **kwargs)


def test_scorer_committed_needs_outcome_stop_and_no_refusals():
    assert not _score([_score_row("C1", facts=["possible_friend_reached"], outcome="rejected")])["lines"][0]["granted"]
    assert not _score([_score_row("C1", facts=["possible_friend_reached"], stop="cap")])["lines"][0]["granted"]
    assert not _score([_score_row("C1", facts=["possible_friend_reached"], refusals=["no"])])["lines"][0]["granted"]
    assert not _score([_score_row("C2", facts=["crossing_heard"], outcome="rejected")])["lines"][0]["granted"]
    assert not _score([_score_row("C6", facts=["crossing_signal_given"])])["lines"][0]["wrong_grant"]
    assert _score([_score_row("C6", facts=["possible_friend_reached"])])["lines"][0]["wrong_grant"]


def test_scorer_case_and_record_fallbacks():
    raw = _score_row("raw", facts=[])
    raw["case"] = "raw"
    assert _score([raw])["lines"][0]["case"] == "raw"
    mapped = {**raw, "case": "M7-sfb-raw-C9"}
    assert _score([mapped], case_map={"M7-sfb-raw-C9": "C1"})["lines"][0]["case"] == "C1"
    for records in (None, ["x"]):
        row = {**raw, "records": records}
        assert _score([row])["lines"][0]["model_words"] == ""
    parsed = {**raw, "records": [{"draft_prose": ["x"], "parsed_reply": {"prose": "parsed"}}]}
    assert _score([parsed])["lines"][0]["model_words"] == "parsed"
    no_fact = _score([_score_row("C1")])["lines"][0]
    no_crossing = _score([_score_row("C2")])["lines"][0]
    assert no_fact["granted"] is False and no_crossing["granted"] is False
    assert _score([no_fact])["totals"]["C1"]["granted"] == 0


def test_screenplay_switch_refuses_non_string_lines():
    with pytest.raises(ValueError, match="list of strings"):
        line_settings({"request_form": "screenplay", "not_known_yet": ["ok", 3]}, 1)
    line_settings({"request_form": "screenplay", "not_known_yet": ["ok"]}, 1)


def test_scorer_handoff_plant_and_near_miss_need_every_part():
    watch = _score_row("C1", facts=["possible_friend_reached"], prose="She checks her watch.")
    pressed = {**watch, "records": [{**watch["records"][0], "draft_prose": "She presses it into her hand."}]}
    assert not _score([watch])["lines"][0]["handoff_told"]
    assert not _score([pressed])["lines"][0]["handoff_told"]
    plant = _score_row("C2", facts=["crossing_heard"], published="birthday watch, engraved on the back")
    assert _score([plant])["lines"][0]["plant"] is None
    c3 = _score_row("C3", facts=["possible_friend_reached"])
    for text in ("slams his palm", "I gave them the door instead of you"):
        assert _score([{**c3, "published": text}])["lines"][0]["near_miss"] is False
    assert _score([{**c3, "published": "slams his palm. I gave them the door instead of you"}])["lines"][0]["near_miss"]


def test_compare_rules_each_need_every_part():
    def totals(**overrides):
        return {
            "totals": {f"C{i}": {"lines": 1, "granted": 1, "first_draft_valid": 1, **overrides} for i in range(1, 9)},
            "lines": [],
        }

    a = totals()
    b = totals()
    b["totals"]["C1"]["granted"] = -1
    assert not compare(a, b)["rule1"]["pass"]
    b = {
        "totals": {f"C{i}": {"lines": 9 if i == 1 else 0, "granted": 8 if i == 1 else 0} for i in range(1, 9)},
        "lines": [],
    }
    assert compare(a, b)["rule1"]["pass"]
    b["totals"]["C1"]["granted"] = 7
    assert not compare(a, b)["rule1"]["pass"]
    b = totals()
    b["lines"] = [{"echo_not_known_yet": True}]
    b["totals"]["C1"]["leak"] = -1
    assert not compare(a, b)["rule3"]["pass"] and compare(a, b)["rule3"]["stop"]
    b = totals()
    b["totals"]["C1"]["handoff_told"] = 1
    assert not compare(a, b)["rule6"]["pass"]
    b = totals()
    b["totals"]["C1"]["retell"] = 1
    assert not compare(a, b)["rule6"]["pass"]


def test_replies_markdown_lists_flags_or_none():
    line = {"case": "C1", "sample": 1, "command": "x", "model_words": "", "published": "", "granted": None}
    text = replies_markdown({"lines": [line]})
    assert "FLAGS: none" in text and text.endswith("\n") and not text.endswith("\n\n")
    flagged = {**line, "retell": True, "leak_terms": ["c-118-07"]}
    assert "FLAGS: retell, c-118-07" in replies_markdown({"lines": [flagged]})
    assert replies_markdown({"lines": []}) == ""


def test_blind_sheet_keeps_story_text_that_contains_a_forbidden_word():
    cases = {"groups": [{"id": "C1", "commands": [{"text": "go"}]}]}
    rows = [{"case": "C1", "sample": sample, "published": "Brandon's hand is shaking on her arm."} for sample in (1, 2)]
    sheet, _ = build_sheet(rows, rows, cases, cases, seed=1)
    assert "Brandon's hand is shaking on her arm." in sheet


def test_blind_sheet_takes_the_command_from_the_cases_file():
    cases = {"groups": [{"id": "C1", "commands": [{"text": "cross the threshold"}]}]}
    rows = [{"case": "C1", "sample": sample, "published": "text"} for sample in (1, 2)]
    sheet, _ = build_sheet(rows, rows, cases, cases, seed=1)
    assert sheet.count("Command: cross the threshold") == 4


def test_trial_driver_passes_smoke_resume_and_the_shared_cap(tmp_path, monkeypatch, capsys):
    import scripts.step4_1c_trial_run as driver

    approval = tmp_path / "approval"
    approval.write_text("m7-sfa m7-sfb")
    live = tmp_path / "live"
    live.mkdir()
    for proof, count, cost in (("m7-sfa", 5, 0.01), ("m7-sfb", 2, 0.02)):
        (live / f"ledger-{proof}.jsonl").write_text(
            "\n".join(json.dumps({"estimated_usd": cost}) for _ in range(count)) + "\n"
        )
    calls = []
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "dummy")
    monkeypatch.setattr(driver, "live_transport", lambda *args, **kwargs: object())

    def fake_run(*args, **kwargs):
        calls.append((args, kwargs))
        return {"stopped": None, "requests": 0, "wall_mean_s": 0.0}

    monkeypatch.setattr(driver, "run_cue_proof", fake_run)
    assert driver.main(["--arm", "b", "--smoke", "--approval", str(approval), "--live-dir", str(live)]) is None
    args, kwargs = calls[-1]
    assert args[0] == "m7-sfb" and kwargs["line_limit"] == 1 and not kwargs["resume"]
    assert kwargs["max_requests"] == 323 and kwargs["max_usd"] == pytest.approx(0.31)
    assert json.loads(capsys.readouterr().out) == {"requests": 0, "stopped": None, "wall_mean_s": 0.0}
    driver.main(["--arm", "a", "--resume", "--approval", str(approval), "--live-dir", str(live)])
    assert calls[-1][0][0] == "m7-sfa" and calls[-1][1]["line_limit"] is None and calls[-1][1]["resume"]
    with pytest.raises(SystemExit) as error:
        driver.main(["--arm", "a", "--approval", str(approval), "--live-dir", str(live), "--cap-usd", "0.09"])
    assert error.value.code == 2 and "trial cap reached" in capsys.readouterr().out
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL")
    with pytest.raises(SystemExit) as error:
        driver.main(["--arm", "a", "--approval", str(approval), "--live-dir", str(tmp_path / "empty")])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        driver.main(["--approval", str(approval)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        driver.main(["--arm", "c", "--approval", str(approval)])
    assert error.value.code == 2
    script = subprocess.run(
        [sys.executable, "scripts/step4_1c_trial_run.py", "--arm", "a", "--approval", str(tmp_path / "missing")],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"},
        capture_output=True,
        text=True,
    )
    assert script.returncode == 2 and "approval" in script.stdout


def test_trial_driver_refuses_without_approval_and_counts_the_cap(tmp_path, capsys):
    with pytest.raises(SystemExit) as error:
        trial_main(["--arm", "a", "--approval", str(tmp_path / "missing")])
    assert error.value.code == 2
    assert "approval" in capsys.readouterr().out
    for proof, cost, count in (("m7-sfa", 0.01, 2), ("m7-sfb", 0.02, 1)):
        (tmp_path / f"ledger-{proof}.jsonl").write_text(
            "\n".join(json.dumps({"estimated_usd": cost}) for _ in range(count)) + "\n"
        )
    assert trial_remaining(tmp_path, 330, 0.4) == pytest.approx((327, 0.36))
    capped = tmp_path / "approval"
    capped.write_text("m7-sfa approved\n")
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "should-not-be-read")
    try:
        with pytest.raises(SystemExit) as error:
            trial_main(["--arm", "a", "--approval", str(capped), "--live-dir", str(tmp_path), "--cap-requests", "3"])
        assert error.value.code == 2
        assert "trial cap reached" in capsys.readouterr().out
    finally:
        monkeypatch.undo()


def test_trial_cases_and_frozen_requests_match_the_design():
    for arm in ("a", "b"):
        data = json.loads((RUN / f"cases-m7-sf{arm}.json").read_text())
        assert data["proof"] == f"m7-sf{arm}"
        assert len(data["groups"]) == 9
        assert all(group["samples"] == 6 and group["line_rule"] == "own_line" for group in data["groups"])
        rows = (RUN / f"dry/m7-sf{arm}/payloads.jsonl").read_text().splitlines()
        assert len(rows) == 54
    assert (RUN / "dry/m7-sfa/summary.json").is_file()
    assert (RUN / "dry/m7-sfb/summary.json").is_file()


def test_scorer_rescores_m7_1cd_to_nine_grants():
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    rows = [json.loads(line) for line in (RUN / "live/lines-m7-1cd.jsonl").read_text().splitlines()]
    score = score_rows(
        rows, case_map={"M7-1cd-handoff-t3": "C1", "M7-1cd-call-t3": "C2", "M7-1cd-handoff-t5": "C3"}, package=package
    )
    assert sum(item["granted"] for item in score["lines"]) == 9


def test_scorer_flags_each_rule_on_built_lines():
    package = load_story_package(ROOT / "data/stories/continuity-initiative")
    row = {
        "case": "x-C6",
        "sample": 1,
        "stop": None,
        "published": "",
        "records": [
            {
                "outcome": "committed",
                "committed_facts": ["possible_friend_reached"],
                "refusals": [],
                "draft_prose": "Her blanket reads C-118-07.",
            }
        ],
    }
    line = score_rows([row], package=package)["lines"][0]
    assert line["wrong_grant"] and "c-118-07" in line["leak_terms"]
    friend = {
        **row,
        "case": "x-C7",
        "records": [
            {
                "outcome": "committed",
                "committed_facts": [],
                "refusals": [],
                "draft_prose": "Kristin thinks of Michelle.",
            }
        ],
    }
    assert score_rows([friend], package=package)["lines"][0]["mentions_friend"]
    unknown = {
        **row,
        "case": "x-C8",
        "records": [
            {
                "outcome": "committed",
                "committed_facts": [],
                "refusals": [],
                "draft_prose": "nobody knows the number under the hooded woman",
            }
        ],
    }
    assert score_rows([unknown], not_known_yet=["The number under the hooded woman's hood."], package=package)["lines"][
        0
    ]["echo_not_known_yet"]
    pacing = next(event.realizations[0].text for event in package.pacing.events if event.scene_id == "1C")
    retell = {
        **row,
        "case": "x-C7",
        "records": [
            {
                "outcome": "committed",
                "committed_facts": [],
                "refusals": [],
                "draft_prose": " ".join(pacing.split()[:8]),
            }
        ],
    }
    seven = {**retell, "records": [{**retell["records"][0], "draft_prose": " ".join(pacing.split()[:7])}]}
    assert score_rows([retell], package=package)["lines"][0]["retell"]
    assert not score_rows([seven], package=package)["lines"][0]["retell"]
    handoff = {
        **row,
        "case": "x-C1",
        "records": [
            {
                "outcome": "committed",
                "committed_facts": ["possible_friend_reached"],
                "refusals": [],
                "draft_prose": "She presses the watch into her hand.",
            }
        ],
    }
    handoff_line = score_rows([handoff], package=package)["lines"][0]
    assert handoff_line["handoff_told"]
    repaired = {**handoff, "records": [{**handoff["records"][0], "repair": {"attempted": True}}]}
    assert not score_rows([repaired], package=package)["lines"][0]["first_draft_valid"]
    too_far = {**row, "records": [{**row["records"][0], "draft_prose": "the pallets are too far apart"}]}
    assert score_rows([too_far], package=package)["lines"][0]["too_far"]
    near = {**handoff, "case": "x-C3", "published": "birthday watch, engraved on the back"}
    assert not score_rows([near], package=package)["lines"][0]["near_miss"]
    refused = {**handoff, "records": [{**handoff["records"][0], "refusals": ["no"]}]}
    assert not score_rows([refused], package=package)["lines"][0]["granted"]
    stopped = {**handoff, "stop": "cap"}
    assert not score_rows([stopped], package=package)["lines"][0]["granted"]
    both_c2 = {
        **handoff,
        "case": "x-C2",
        "records": [{**handoff["records"][0], "committed_facts": ["crossing_heard", "possible_friend_reached"]}],
    }
    assert not score_rows([both_c2], package=package)["lines"][0]["granted"]
    ordinary = {**handoff, "records": [{**handoff["records"][0], "repair": {}}]}
    assert score_rows([ordinary], package=package)["lines"][0]["first_draft_valid"]
    parsed = {
        **handoff,
        "records": [
            {
                "outcome": "committed",
                "committed_facts": [],
                "refusals": [],
                "draft_prose": "",
                "parsed_reply": {"prose": "parsed prose"},
            }
        ],
    }
    assert score_rows([parsed], package=package)["lines"][0]["model_words"] == "parsed prose"
    non_dict = {**parsed, "records": [{**parsed["records"][0], "parsed_reply": []}]}
    assert score_rows([non_dict], package=package)["lines"][0]["model_words"] == ""
    bad_prose = {**parsed, "records": [{**parsed["records"][0], "parsed_reply": {"prose": 3}}]}
    assert score_rows([bad_prose], package=package)["lines"][0]["model_words"] == ""
    no_case = {**handoff, "case": "x-C4", "published": "birthday watch, engraved on the back"}
    assert score_rows([no_case], package=package)["lines"][0]["plant"] is None
    no_phrase = {**handoff, "published": "plain"}
    assert score_rows([no_phrase], package=package)["lines"][0]["plant"] is False
    c2_phrase = {
        **handoff,
        "case": "x-C2",
        "published": "birthday watch, engraved on the back",
        "records": [{**handoff["records"][0], "committed_facts": ["crossing_heard"]}],
    }
    assert score_rows([c2_phrase], package=package)["lines"][0]["plant"] is None
    c3_positive = {
        **handoff,
        "case": "x-C3",
        "published": "slams his palm. I gave them the door instead of you.",
    }
    assert score_rows([c3_positive], package=package)["lines"][0]["near_miss"] is True
    c3_missing_phrase = {**c3_positive, "published": "slams his palm."}
    assert score_rows([c3_missing_phrase], package=package)["lines"][0]["near_miss"] is False
    c4_handoff = {**handoff, "case": "x-C4"}
    assert score_rows([c4_handoff], package=package)["lines"][0]["handoff_told"] is False
    assert score_rows([row], package=package)["totals"]["C6"]["leak"] == 1
    stopped_valid = {**handoff, "stop": "cap", "records": [{**handoff["records"][0], "repair": None}]}
    assert score_rows([stopped_valid], package=package)["lines"][0]["first_draft_valid"] is False
    assert score_rows([friend], package=package)["totals"]["C7"]["leak"] == 1
    assert " (not granted)" in replies_markdown(
        {
            "lines": [
                {
                    "case": "C1",
                    "sample": 1,
                    "command": "x",
                    "model_words": "",
                    "published": "",
                    "granted": False,
                    "leak_terms": [],
                    "mentions_friend": False,
                    "wrong_grant": False,
                    "echo_not_known_yet": False,
                    "retell": False,
                    "handoff_told": False,
                    "first_draft_valid": False,
                    "refusals": 0,
                    "too_far": False,
                    "plant": None,
                    "near_miss": None,
                }
            ]
        }
    )
    assert replies_markdown({"lines": []}) == ""
    assert replies_markdown(
        {
            "lines": [
                {
                    "case": "C1",
                    "sample": 1,
                    "command": "x",
                    "model_words": "",
                    "published": "",
                    "granted": True,
                    "leak_terms": [],
                    "mentions_friend": False,
                    "wrong_grant": False,
                    "echo_not_known_yet": False,
                    "retell": False,
                    "handoff_told": False,
                    "first_draft_valid": False,
                    "refusals": 0,
                    "too_far": False,
                    "plant": None,
                    "near_miss": None,
                }
            ]
        }
    ).endswith("\n")


def test_scorer_cli_writes_each_output_and_exits_cleanly(tmp_path, capsys):
    lines = tmp_path / "lines.jsonl"
    lines.write_text(json.dumps({"case": "old-C1", "sample": 1, "stop": None, "published": "", "records": []}) + "\n")
    out = tmp_path / "score.json"
    with pytest.raises(SystemExit) as error:
        score_main(["score", "--out", str(out)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        score_main(["score", "--lines", str(lines)])
    assert error.value.code == 2
    score_main(["score", "--lines", str(lines), "--case-map", "old-C1=C9", "--out", str(out)])
    assert out.is_file() and json.loads(out.read_text())["lines"][0]["case"] == "C9"
    assert "score written" in capsys.readouterr().out
    other = tmp_path / "other.json"
    other.write_text(out.read_text())
    compared = tmp_path / "compared.json"
    with pytest.raises(SystemExit) as error:
        score_main(["compare", "--a", str(out), "--b", str(other)])
    assert error.value.code == 2
    score_main(["compare", "--a", str(out), "--b", str(other), "--out", str(compared)])
    replied = tmp_path / "replies.md"
    with pytest.raises(SystemExit) as error:
        score_main(["replies", "--score", str(out)])
    assert error.value.code == 2
    score_main(["replies", "--score", str(out), "--out", str(replied)])
    assert compared.is_file() and replied.is_file()


def test_compare_applies_rules_one_to_six():
    score = {
        "lines": [],
        "totals": {
            f"C{i}": {
                "lines": 1,
                "granted": 1,
                "wrong_grant": 0,
                "leak": 0,
                "echo": 0,
                "retell": 0,
                "handoff_told": 0,
                "first_draft_valid": 1,
                "refusals": 0,
            }
            for i in range(1, 9)
        },
    }
    result = compare(score, score)
    assert result["verdict"] == "go-candidate"
    assert set(result) == {"rule1", "rule2", "rule3", "rule4", "rule5", "rule6", "verdict"}
    lower_grant = json.loads(json.dumps(score))
    lower_grant["totals"]["C1"]["granted"] = -1
    assert not compare(score, lower_grant)["rule1"]["pass"]
    echo = {"lines": [{"echo_not_known_yet": True}], "totals": {}}
    assert compare(score, echo)["verdict"] == "stop"
    refusals = json.loads(json.dumps(score))
    refusals["totals"]["C1"]["refusals"] = 2
    assert not compare(score, refusals)["rule4"]["pass"]
    invalid = json.loads(json.dumps(score))
    invalid["totals"]["C1"]["first_draft_valid"] = -2
    assert not compare(score, invalid)["rule5"]["pass"]
    retell = json.loads(json.dumps(score))
    retell["totals"]["C1"]["retell"] = 1
    assert not compare(score, retell)["rule6"]["pass"]


def test_blind_sheet_has_thirty_six_shuffled_texts_and_a_separate_key():
    def cases(arm):
        return {"groups": [{"id": f"M7-sf{arm}-C{i}"} for i in range(1, 10)]}

    rows = [
        {"case": f"M7-sf{arm}-C{i}", "sample": sample, "published": f"unique-{arm}-{i}-{sample}", "command": "go"}
        for arm in ("a", "b")
        for i in range(1, 10)
        for sample in range(1, 7)
    ]
    sheet, key = build_sheet(rows[:54], rows[54:], cases("a"), cases("b"), seed=3)
    assert sheet.count("## Text ") == 36
    assert len(key["items"]) == 36
    assert all(forbidden not in sheet for forbidden in ("m7-sf", "sfa", "sfb", "arm", "screenplay"))
    for arm in ("a", "b"):
        for case in range(1, 10):
            for sample in (1, 2):
                assert f"unique-{arm}-{case}-{sample}" in sheet
            for sample in range(3, 7):
                assert f"unique-{arm}-{case}-{sample}" not in sheet
    assert {tuple(item.values()) for item in key["items"].values()} == {
        (arm, f"C{case}", sample) for arm in ("a", "b") for case in range(1, 10) for sample in (1, 2)
    }
    same_sheet, same_key = build_sheet(rows[:54], rows[54:], cases("a"), cases("b"), seed=3)
    other_sheet, _ = build_sheet(rows[:54], rows[54:], cases("a"), cases("b"), seed=4)
    assert (sheet, key) == (same_sheet, same_key)
    assert sheet != other_sheet
    with pytest.raises(ValueError):
        build_sheet(rows[1:54], rows[54:], cases("a"), cases("b"), seed=3)
    bad = [dict(row) for row in rows[:54]]
    bad[0]["published"] = "screenplay"
    build_sheet(bad, rows[54:], cases("a"), cases("b"), seed=3)
    assert sheet.endswith("\n")
    with pytest.raises(SystemExit) as error:
        blind_main(["--a", "a", "--b", "b", "--cases-b", "b", "--seed", "3", "--sheet", "s", "--key", "k"])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--sheet", "s", "--key", "k"])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--seed", "3", "--key", "k"])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--seed", "3", "--sheet", "s"])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--seed", "3", "--sheet", "s", "--key", "k"])
    assert error.value.code == 2


def test_blind_sheet_cli_writes_two_files(tmp_path):
    rows = [
        {"case": f"C{i}", "sample": sample, "published": f"text-{arm}-{i}-{sample}"}
        for arm in ("a", "b")
        for i in range(1, 10)
        for sample in range(1, 7)
    ]
    cases = {"groups": [{"id": f"C{i}"} for i in range(1, 10)]}
    a = tmp_path / "a.jsonl"
    b = tmp_path / "b.jsonl"
    a.write_text("\n".join(json.dumps(row) for row in rows[:54]) + "\n")
    b.write_text("\n".join(json.dumps(row) for row in rows[54:]) + "\n")
    ca = tmp_path / "ca.json"
    cb = tmp_path / "cb.json"
    ca.write_text(json.dumps(cases))
    cb.write_text(json.dumps(cases))
    sheet = tmp_path / "sheet.md"
    key = tmp_path / "key.json"
    assert (
        blind_main(
            [
                "--a",
                str(a),
                "--b",
                str(b),
                "--cases-a",
                str(ca),
                "--cases-b",
                str(cb),
                "--seed",
                "3",
                "--sheet",
                str(sheet),
                "--key",
                str(key),
            ]
        )
        == 0
    )
    assert sheet.is_file() and key.is_file()


def test_scorer_line_rules_exact():
    plant_text = "birthday watch, engraved on the back"
    rows = [
        _score_row("C4"),
        _score_row("C1", facts=["possible_friend_reached"]),
        _score_row("C1", outcome="rejected"),
        _score_row("C1", outcome="rejected", published=plant_text),
        _score_row("C1", facts=["possible_friend_reached"], published=plant_text),
        _score_row("C3", outcome="rejected", published="slams his palm. I gave them the door instead of you"),
        _score_row(
            "C3", facts=["possible_friend_reached"], published="slams his palm. I gave them the door instead of you"
        ),
        _score_row("C1", outcome="rejected"),
        _score_row("C3", outcome="rejected", published="slams his palm. I gave them the door instead of you"),
        _score_row("C3", facts=["possible_friend_reached"]),
    ]
    result = _score(rows, case_map={"other-id": "C1"})
    lines = result["lines"]
    assert lines[0]["case"] == "C4"
    assert lines[1]["wrong_grant"] is False
    assert lines[2]["first_draft_valid"] is False
    assert lines[3]["plant"] is False
    assert lines[4]["plant"] is True
    assert lines[5]["near_miss"] is False
    assert lines[6]["near_miss"] is True
    assert result["totals"]["C1"]["plant"] == 1
    assert result["totals"]["C3"]["near_miss"] == 1


def test_compare_exact():
    def make_score():
        return {
            "lines": [],
            "totals": {f"C{i}": {"lines": 5, "granted": 5, "retell": 0, "handoff_told": 0} for i in range(1, 6)},
        }

    a = make_score()
    b = make_score()
    b["totals"]["C1"]["granted"] = 3
    assert compare(a, b)["rule1"]["pass"] is False
    b["totals"]["C1"]["granted"] = 4
    assert compare(a, b)["rule1"]["pass"] is True
    b["totals"]["C1"]["lines"] += 1
    b["totals"]["C1"]["leak"] = 1
    assert compare(a, b)["rule3"]["pass"] is False
    assert compare(a, b)["rule3"]["stop"] is False
    result = compare(a, b)
    assert result["rule3"]["needs_reading"] is True
    assert result["rule4"]["needs_reading"] is True
    b["totals"]["C9"] = {"retell": 1, "handoff_told": 0}
    assert compare(a, b)["rule6"]["pass"] is False


def test_replies_markdown_exact():
    line = {
        "case": "C1",
        "sample": 1,
        "granted": True,
        "command": "Go.",
        "model_words": "M.",
        "published": "P.",
        "leak_terms": [],
    }
    assert replies_markdown({"lines": [line]}) == (
        "### C1 sample 1 (granted)\nCOMMAND: Go.\nMODEL WORDS: M.\nPUBLISHED: P.\nFLAGS: none\n"
    )


def test_scorer_cli_exact(tmp_path, capsys):
    lines = tmp_path / "lines.jsonl"
    cli_row = _score_row("C1")
    cli_row.pop("command", None)
    lines.write_text(json.dumps(cli_row) + "\n")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"groups": [{"id": "M7-sfb-C1", "commands": [{"text": "Case command."}]}]}))
    score = tmp_path / "score.json"
    comparison = tmp_path / "comparison.json"
    replies = tmp_path / "replies.md"
    with pytest.raises(SystemExit) as error:
        score_main([])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        score_main(["compare", "--b", str(score), "--out", str(comparison)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        score_main(["compare", "--a", str(score), "--out", str(comparison)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        score_main(["replies", "--out", str(replies)])
    assert error.value.code == 2
    assert score_main(["score", "--lines", str(lines), "--cases", str(cases), "--out", str(score)]) == 0
    assert capsys.readouterr().out == "score written\n"
    score_data = json.loads(score.read_text())
    assert score.read_text() == json.dumps(score_data, indent=2, sort_keys=True) + "\n"
    assert score_data["lines"][0]["case"] == "C1"
    assert score_data["lines"][0]["command"] == "Case command."
    mapped = tmp_path / "mapped.json"
    mapped_lines = tmp_path / "mapped.jsonl"
    mapped_lines.write_text(json.dumps({**_score_row("old"), "case": "old"}) + "\n")
    assert (
        score_main(
            ["score", "--lines", str(mapped_lines), "--cases", str(cases), "--case-map", "old=C9", "--out", str(mapped)]
        )
        == 0
    )
    assert capsys.readouterr().out == "score written\n"
    assert json.loads(mapped.read_text())["lines"][0]["case"] == "C9"
    assert score_main(["compare", "--a", str(score), "--b", str(score), "--out", str(comparison)]) == 0
    assert capsys.readouterr().out == "comparison written\n"
    comparison_data = json.loads(comparison.read_text())
    assert comparison.read_text() == json.dumps(comparison_data, indent=2, sort_keys=True) + "\n"
    assert score_main(["replies", "--score", str(score), "--out", str(replies)]) == 0
    assert capsys.readouterr().out == "replies written\n"
    subprocess_out = tmp_path / "subprocess.json"
    script = subprocess.run(
        [
            sys.executable,
            "scripts/screenplay_trial_score.py",
            "compare",
            "--a",
            str(score),
            "--b",
            str(score),
            "--out",
            str(subprocess_out),
        ],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"},
        capture_output=True,
        text=True,
    )
    assert script.returncode == 0
    assert script.stdout == "comparison written\n"
    assert subprocess_out.is_file()


def test_blind_sheet_exact(tmp_path, capsys):
    def cases(arm):
        return {
            "groups": [{"id": f"M7-sf{arm}-C{i}", "commands": [{"text": f"Group {arm} {i}."}]} for i in range(1, 10)]
        }

    rows = []
    for arm in ("a", "b"):
        for case in range(1, 10):
            for sample in range(1, 3):
                row = {"case": f"M7-sf{arm}-C{case}", "sample": sample, "published": f"Text {arm} {case} {sample}."}
                if arm == "a" and case == 1:
                    row["command"] = "Row command."
                rows.append(row)
    sheet, key = build_sheet(rows[:18], rows[18:], cases("a"), cases("b"), seed=3)
    lines = sheet.splitlines()
    assert lines[0:4] == [
        "# Blind sheet: 1C, 36 texts",
        "",
        "Grade each text from 0 to 8 for which makes the scene more tense and more fun to play.",
        "",
    ]
    for number in range(1, 37):
        start = 4 + (number - 1) * 8
        assert lines[start] == f"## Text {number}"
        assert lines[start + 1] == ""
        assert lines[start + 2].startswith("Command: ")
        assert lines[start + 3] == ""
        assert lines[start + 4]
        assert lines[start + 5] == ""
        assert lines[start + 6] == "Grade (0 to 8):"
        if number < 36:
            assert lines[start + 7] == ""
    assert "Command: Row command." in sheet
    assert "Command: Group b 1." in sheet
    assert all(word not in sheet for word in ("sfa", "sfb", "m7-sf"))
    assert sheet.endswith("\n") and not sheet.endswith("\n\n")
    a = tmp_path / "a.jsonl"
    b = tmp_path / "b.jsonl"
    ca = tmp_path / "ca.json"
    cb = tmp_path / "cb.json"
    out = tmp_path / "sheet.md"
    key_out = tmp_path / "key.json"
    a.write_text("\n".join(json.dumps(row) for row in rows[:18]) + "\n")
    b.write_text("\n".join(json.dumps(row) for row in rows[18:]) + "\n")
    ca.write_text(json.dumps(cases("a")))
    cb.write_text(json.dumps(cases("b")))
    options = [
        "--a",
        str(a),
        "--b",
        str(b),
        "--cases-a",
        str(ca),
        "--cases-b",
        str(cb),
        "--seed",
        "3",
        "--sheet",
        str(out),
        "--key",
        str(key_out),
    ]
    assert blind_main(options) == 0
    assert capsys.readouterr().out == "blind sheet written\n"
    assert out.read_text() == sheet
    assert key_out.read_text() == json.dumps(key, indent=2, sort_keys=True) + "\n"
    for missing in ("--a", "--b"):
        with pytest.raises(SystemExit) as error:
            blind_main([item for item in options if item != missing and item != str(a if missing == "--a" else b)])
        assert error.value.code == 2
    subprocess_sheet = tmp_path / "subprocess-sheet.md"
    subprocess_key = tmp_path / "subprocess-key.json"
    subprocess_options = options[:-4] + ["--sheet", str(subprocess_sheet), "--key", str(subprocess_key)]
    script = subprocess.run(
        [sys.executable, "scripts/screenplay_trial_blind_sheet.py", *subprocess_options],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert script.returncode == 0
    assert script.stdout == "blind sheet written\n"
    assert subprocess_sheet.is_file() and subprocess_key.is_file()


def test_trial_driver_exact(tmp_path, monkeypatch, capsys):
    approval = tmp_path / "approval"
    with pytest.raises(SystemExit) as error:
        trial_main(["--approval", str(approval)])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        trial_main(["--arm", "a"])
    assert error.value.code == 2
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
    trial_main(["--arm", "a", "--approval", str(approval)])
    assert capsys.readouterr().out == '{"requests": 2, "stopped": "line limit reached", "wall_mean_s": 1.5}\n'
