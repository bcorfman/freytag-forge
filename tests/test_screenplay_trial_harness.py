from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.screenplay_trial_blind_sheet import build_sheet
from scripts.screenplay_trial_blind_sheet import main as blind_main
from scripts.screenplay_trial_score import compare, replies_markdown, score_rows
from scripts.screenplay_trial_score import main as score_main
from scripts.step4_1c_trial_run import main as trial_main
from scripts.step4_1c_trial_run import trial_remaining
from storygame.runtime.draft_screenplay import SCREENPLAY_FORM
from storygame.runtime.step4_cues import line_settings
from storygame.story_package.loader import load_story_package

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
    assert trial_remaining(tmp_path, 330, 0.4) == (330, 0.4)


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


def test_scorer_cli_requires_inputs_and_writes_each_output(tmp_path, capsys):
    lines = tmp_path / "lines.jsonl"
    lines.write_text(json.dumps({"case": "old-C1", "sample": 1, "stop": None, "published": "", "records": []}) + "\n")
    out = tmp_path / "score.json"
    with pytest.raises(SystemExit):
        score_main(["score", "--out", str(out)])
    with pytest.raises(SystemExit):
        score_main(["score", "--lines", str(lines)])
    score_main(["score", "--lines", str(lines), "--case-map", "old-C1=C9", "--out", str(out)])
    assert out.is_file() and json.loads(out.read_text())["lines"][0]["case"] == "C9"
    assert "score written" in capsys.readouterr().out
    other = tmp_path / "other.json"
    other.write_text(out.read_text())
    compared = tmp_path / "compared.json"
    with pytest.raises(SystemExit):
        score_main(["compare", "--a", str(out), "--b", str(other)])
    score_main(["compare", "--a", str(out), "--b", str(other), "--out", str(compared)])
    replied = tmp_path / "replies.md"
    with pytest.raises(SystemExit):
        score_main(["replies", "--score", str(out)])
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
    with pytest.raises(ValueError, match="screenplay"):
        bad = [dict(row) for row in rows[:54]]
        bad[0]["published"] = "screenplay"
        build_sheet(bad, rows[54:], cases("a"), cases("b"), seed=3)
    assert sheet.endswith("\n")
    with pytest.raises(SystemExit):
        blind_main(["--a", "a", "--b", "b", "--cases-b", "b", "--seed", "3", "--sheet", "s", "--key", "k"])
    with pytest.raises(SystemExit):
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--sheet", "s", "--key", "k"])
    with pytest.raises(SystemExit):
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--seed", "3", "--key", "k"])
    with pytest.raises(SystemExit):
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--cases-b", "b", "--seed", "3", "--sheet", "s"])
    with pytest.raises(SystemExit):
        blind_main(["--a", "a", "--b", "b", "--cases-a", "a", "--seed", "3", "--sheet", "s", "--key", "k"])


def test_blind_sheet_cli_writes_both_files(tmp_path):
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
