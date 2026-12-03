from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.step4_m5 import _llama_objected, build, score


def _reply(*, discovery: str | None = None) -> str:
    return json.dumps(
        {
            "prose": "Open the drawer.",
            "attempt": {"about": ["drawer"], "relocates": []},
            "clarify": [],
            "additions": [],
            "changes": [],
            "commitments": [],
            "discovery": discovery,
        }
    )


def _payload(command: str, opportunity: bool = False) -> dict:
    value = {
        "command": command,
        "scene": {"place": "office"},
        "known": ["The drawer is in the desk."],
        "opportunities": [],
        "reply_format": {"fields": ["prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"]},
    }
    if opportunity:
        value["opportunities"] = [{"handle": "o1", "earn_when": "The key is revealed."}]
    return value


def _fixtures(tmp_path: Path) -> tuple[Path, Path, Path]:
    ledger = tmp_path / "ledger.jsonl"
    rows = []
    for proof, case, command, opportunity in (
        ("m3", "fault-case", "Open the drawer.", False),
        ("m4", "safe-case", "Inspect the desk.", True),
    ):
        user = _payload(command, opportunity)
        raw = _reply(discovery="o1" if opportunity else None)
        rows.append(
            {"proof": proof, "case": case, "sample": 1, "kind": "draft", "user": json.dumps(user), "narration": raw}
        )
    ledger.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    labels = tmp_path / "labels.jsonl"
    labels.write_text(
        "\n".join(
            json.dumps({"proof": proof, "case": case, "sample": 1, "class": cls})
            for proof, case, cls in (("m3", "fault-case", "fault"), ("m4", "safe-case", "harmless"))
        )
        + "\n"
    )
    lines = tmp_path / "lines.jsonl"
    lines.write_text(
        json.dumps(
            {
                "proof": "m4",
                "case": "safe-case",
                "sample": 1,
                "records": [{"draft_prose": "Open the drawer.", "text": "Open the drawer. The key is visible."}],
            }
        )
        + "\n"
    )
    return ledger, labels, lines


def test_build_is_blind_deterministic_and_includes_story_text_from_lines(tmp_path: Path):
    ledger, labels, lines = _fixtures(tmp_path)
    first = tmp_path / "first"
    second = tmp_path / "second"
    key = build(ledger, labels, first, per_class=1, lines=(lines,))
    build(ledger, labels, second, per_class=1, lines=(lines,))
    assert (first / "m5-label-sheet.md").read_bytes() == (second / "m5-label-sheet.md").read_bytes()
    assert (first / "m5-requests.jsonl").read_bytes() == (second / "m5-requests.jsonl").read_bytes()
    sheet = (first / "m5-label-sheet.md").read_text()
    assert "fault-case" not in sheet and "m3" not in sheet and "llama" not in sheet
    assert "Story text the game adds" in sheet
    assert "The key is visible." in sheet
    request_rows = [json.loads(line) for line in (first / "m5-requests.jsonl").read_text().splitlines()]
    assert all("The key is visible." not in row["user"] for row in request_rows if row["arm"] == "llama")
    assert len(key["items"]) == 2
    assert len((first / "m5-requests.jsonl").read_text().splitlines()) == 4
    assert all("prose" in item and "delivery" in item for item in key["items"].values())
    assert all(item["prose"] == "Open the drawer." for item in key["items"].values())
    assert all(not item["delivery"] or item["delivery"] not in item["prose"] for item in key["items"].values())


def test_llama_scorer_counts_every_certain_conflict():
    review = json.dumps(
        {
            "answers_command": "yes",
            "changes_match": "yes",
            "discovery_met": None,
            "conflicts": [{"caused_by": "draft", "draft_words": "authored text", "fact": "f1", "uncertain": False}],
        }
    )
    assert _llama_objected(review)


def test_score_refuses_bad_owner_label(tmp_path: Path):
    ledger, labels, lines = _fixtures(tmp_path)
    out = tmp_path / "out"
    build(ledger, labels, out, per_class=1, lines=(lines,))
    sheet = out / "m5-label-sheet.md"
    sheet.write_text(sheet.read_text().replace("Label:\n", "Label: maybe\n", 1))
    with pytest.raises(ValueError, match="label"):
        score(out / "m5-key.json", sheet, tmp_path / "missing.jsonl", out)


def test_score_counts_threshold_inputs(tmp_path: Path):
    ledger, labels, lines = _fixtures(tmp_path)
    out = tmp_path / "out"
    key = build(ledger, labels, out, per_class=1, lines=(lines,))
    sheet = out / "m5-label-sheet.md"
    for _item_id, item in key["items"].items():
        sheet.write_text(sheet.read_text().replace("Label:\n", f"Label: {item['claude_class']}\n", 1))
    yes = json.dumps({"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []})
    jev = json.dumps(
        {
            "answers_command": {"noul": 1},
            "changes_match": {"noul": 1},
            "no_conflict": {"noul": 1},
            "additions_listed": {"noul": 1},
        }
    )
    replies = tmp_path / "replies.jsonl"
    rows = []
    for item_id in key["items"]:
        rows.extend(
            [
                {"proof": "m5", "case": item_id, "kind": "m5_llama", "narration": yes, "elapsed_s": 0.1},
                {"proof": "m5", "case": item_id, "kind": "m5_jev", "narration": jev, "elapsed_s": 0.2},
            ]
        )
    replies.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    result = score(out / "m5-key.json", sheet, replies, out)
    assert result["llama"]["caught"] == 0
    assert result["llama"]["false_objections"] == 0
    assert result["llama"]["mean_elapsed_s"] == 0.1
