import json
from pathlib import Path

import pytest

from scripts import screenplay_replay_audit as audit

ROOT = Path(__file__).parents[1]
LIVE = ROOT / ".plans/new-game-plan/step4-run/live"


def _record(outcome="committed", refusals=None, dropped_moves=None, text="text"):
    return {
        "outcome": outcome,
        "stop": None,
        "refusals": list(refusals or []),
        "dropped_moves": dropped_moves or [],
        "changes": [],
        "committed_facts": [],
        "text": text,
    }


def _row(status, file="f.jsonl", case="C1", sample=1, scene="1A", off=None, on=None):
    return {
        "file": file,
        "proof": "m7-sfa",
        "case": case,
        "sample": sample,
        "scene": scene,
        "status": status,
        "reason": "",
        "off": off or [],
        "on": on or [],
    }


def test_classify_rules():
    same = [_record()]
    assert audit.classify(same, same) == "same"
    dropped = [{"person": "Kristin"}]
    for code in ("name_not_available", "move_refused"):
        assert audit.classify([_record("rejected", [code])], [_record(dropped_moves=dropped)]) == "improved"
    assert audit.classify([_record("rejected", ["name_not_available"])], [_record()]) == "changed"
    assert (
        audit.classify([_record("rejected", ["name_not_available"])], [_record(refusals=["x"], dropped_moves=dropped)])
        == "changed"
    )
    assert (
        audit.classify([_record("rejected", ["name_not_available"])], [_record("rejected", dropped_moves=dropped)])
        == "changed"
    )
    assert audit.classify([_record("rejected", ["out_of_reach"])], [_record(dropped_moves=dropped)]) == "changed"
    assert (
        audit.classify(
            [_record("rejected", ["move_refused"]), _record()],
            [_record(), _record(dropped_moves=dropped)],
        )
        == "improved"
    )


def test_replay_of_the_c6_lines(tmp_path):
    paths = []
    for arm in "abcd":
        source = LIVE / f"lines-m7-sf{arm}.jsonl"
        rows = [row for row in source.read_text().splitlines() if json.loads(row)["case"].endswith("-C6")]
        path = tmp_path / source.name
        path.write_text("\n".join(rows) + "\n")
        paths.append(path)
    rows = [row for row in audit.replay_rows(paths) if row["case"].endswith("-C6")]
    assert len(rows) == 24
    expected_improved = {
        ("a", "6"),
        *{("b", str(i)) for i in range(1, 7)},
        *{("c", str(i)) for i in range(1, 7)},
        ("d", "1"),
        ("d", "3"),
        ("d", "5"),
    }
    improved = {(row["case"].split("-")[1][-1], str(row["sample"])) for row in rows if row["status"] == "improved"}
    assert improved == expected_improved
    assert {(row["case"].split("-")[1][-1], str(row["sample"])) for row in rows if row["status"] == "same"} == {
        ("a", str(i)) for i in range(1, 6)
    } | {("d", "2"), ("d", "4"), ("d", "6")}
    for row in rows:
        if row["status"] == "improved":
            moves = [move for record in row["on"] for move in record["dropped_moves"]]
            assert len(moves) == 1
            assert moves[0]["person"] == "Kristin"


def test_replay_sources_and_statuses(tmp_path):
    probe = {"proof": "probe", "case": "x", "sample": 1, "records": []}
    probe_path = tmp_path / "probe.jsonl"
    probe_path.write_text(json.dumps(probe) + "\n")
    assert audit.replay_rows([probe_path])[0]["status"] == "skipped"
    assert audit.replay_rows([probe_path])[0]["reason"] == "not a replayable proof"

    cue = {"proof": "m7-sfa", "case": "unknown", "sample": 1, "records": []}
    cue_path = tmp_path / "cue.jsonl"
    cue_path.write_text(json.dumps(cue) + "\n")
    assert audit.replay_rows([cue_path])[0]["status"] == "stale"
    assert audit.replay_rows([cue_path])[0]["reason"] == "no case"

    source = json.loads((LIVE / "lines-m7-sfd.jsonl").read_text().splitlines()[0])
    source["records"] = []
    empty_path = tmp_path / "empty.jsonl"
    empty_path.write_text(json.dumps(source) + "\n")
    assert audit.replay_rows([empty_path])[0]["status"] == "diverged"

    gate_path = tmp_path / "lines-gate_s.jsonl"
    gate_path.write_text((LIVE / "lines-gate_s.jsonl").read_text().splitlines()[0] + "\n")
    gate = audit.replay_rows([gate_path])[0]
    assert gate["status"] in {"same", "improved"}
    assert audit._cases_path("m7-before-rename").name == "cases-m7.json"
    assert audit._cases_path("m6-1-before-audit").name == "cases-m6.json"


def test_render_and_main(tmp_path, capsys, monkeypatch):
    improved = _row(
        "improved",
        case="C1",
        off=[_record("rejected", ["move_refused"], text="off text")],
        on=[_record(dropped_moves=[{"person": "Kristin"}], text="on text")],
    )
    same = _row("same", case="C2", sample=2)
    expected = """# Replay of recorded replies with the unplaceable-move rule on and off

replay: 2 rows, 1 same, 1 improved, 0 changed, 0 diverged, 0 stale, 0 skipped

| scene | same | improved | changed | diverged | stale |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1A | 1 | 1 | 0 | 0 | 0 |

## improved: f.jsonl C1 sample 1

off:
[
 {
  "changes": [],
  "committed_facts": [],
  "dropped_moves": [],
  "outcome": "rejected",
  "refusals": [
   "move_refused"
  ],
  "stop": null,
  "text": "off text"
 }
]
off text

on:
[
 {
  "changes": [],
  "committed_facts": [],
  "dropped_moves": [
   {
    "person": "Kristin"
   }
  ],
  "outcome": "committed",
  "refusals": [],
  "stop": null,
  "text": "on text"
 }
]
on text
"""
    assert audit.render_markdown([improved, same]) == expected
    path = LIVE / "lines-m7-sfd.jsonl"
    assert audit.main(["--out", str(tmp_path / "report.md"), "--files", str(path)]) == 0
    output = capsys.readouterr().out
    assert output == "replay: 6 rows, 3 same, 3 improved, 0 changed, 0 diverged, 0 stale, 0 skipped\n"
    rows = audit.replay_rows([path])
    assert (tmp_path / "report.md").read_text() == audit.render_markdown(rows)
    with pytest.raises(SystemExit) as error:
        audit.main([])
    assert error.value.code == 2
    monkeypatch.setattr(audit, "classify", lambda off, on: "changed")
    assert audit.main(["--out", str(tmp_path / "changed.md"), "--files", str(path)]) == 1
