from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.screenplay_trial_score import compare, replies_markdown, score_rows
from scripts.screenplay_trial_score import main as score_main
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[1]


def _score_row(case, *, facts=(), outcome="committed", stop=None, refusals=(), prose="", published=""):
    return {
        "case": f"M7-sfp-{case}",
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
    from scripts.screenplay_trial_score import _last

    assert _last({"records": None}) == {}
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


def test_scorer_cli_exact(tmp_path, capsys, monkeypatch):
    import scripts.screenplay_trial_score as scorer

    lines = tmp_path / "lines.jsonl"
    cli_row = _score_row("C1")
    cli_row.pop("command", None)
    lines.write_text(json.dumps(cli_row) + "\n")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"groups": [{"id": "M7-sfp-C1", "commands": [{"text": "Case command."}]}]}))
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
    captured: dict[str, object] = {}
    original_score_rows = scorer.score_rows

    def capture_score_rows(rows, **kwargs):
        captured.update(kwargs)
        return original_score_rows(rows, **kwargs)

    monkeypatch.setattr(scorer, "score_rows", capture_score_rows)
    assert score_main(["score", "--lines", str(lines), "--cases", str(cases), "--out", str(score)]) == 0
    assert captured["case_map"] is None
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
