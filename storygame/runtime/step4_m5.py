"""Offline construction and scoring for the Step 4 M5 review proof."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from statistics import fmean
from typing import Any

from storygame.runtime.draft_reply import parse_review_reply
from storygame.runtime.draft_wire import request_data
from storygame.runtime.step4_jev import jev_review_verdict, review_questions
from storygame.runtime.step4_review import review_payload_from_saved, review_system_user

TARGET_PER_CLASS = 15
MIN_AGREE = 24
MIN_CAUGHT = 12
MAX_FALSE_OBJECTIONS = 3


def _rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tuple_key(row: dict[str, Any]) -> tuple[str, str, int]:
    return row["proof"], row["case"], row["sample"]


def _saved_draft(row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    draft_user = request_data(row)
    if not isinstance(draft_user, dict) or not isinstance(row.get("narration"), str):
        raise ValueError("saved draft is not usable")
    raw = row["narration"]
    payload = review_payload_from_saved(draft_user, raw)
    return draft_user, payload


def _story_text(lines_rows: list[dict[str, Any]], draft_row: dict[str, Any]) -> str:
    key = _tuple_key(draft_row)
    try:
        prose = json.loads(draft_row["narration"])["prose"]
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        return ""
    if not isinstance(prose, str):
        return ""
    for row in lines_rows:
        if _tuple_key(row) != key:
            continue
        for record in row.get("records", []):
            if not isinstance(record, dict):
                continue
            draft_prose = record.get("draft_prose")
            text = record.get("text")
            if (
                isinstance(draft_prose, str)
                and isinstance(text, str)
                and draft_prose == prose
                and text.startswith(prose)
            ):
                return text[len(prose) :].strip()
    return ""


def _display_additions(raw_reply: str) -> list[str]:
    value = json.loads(raw_reply).get("additions", [])
    return [f"{item.get('name', '')} ({item.get('kind', '')})" for item in value]


def _display_changes(raw_reply: str) -> list[str]:
    value = json.loads(raw_reply).get("changes", [])
    return [json.dumps(item, ensure_ascii=False, sort_keys=True) for item in value]


def _sheet_section(item_id: str, draft_user: dict[str, Any], payload: dict[str, Any], raw: str, story_text: str) -> str:
    known = draft_user.get("known", [])
    additions = _display_additions(raw)
    changes = _display_changes(raw)
    lines = [f"## {item_id}", "", f"Player command: {draft_user['command']}", "", "Established facts:"]
    lines.extend(f"- {fact}" for fact in known)
    lines.extend(["", "Draft:", f"{payload['draft']}"])
    if story_text:
        lines.extend(
            [
                "",
                "Story text the game adds (not the model's words; do not mark it as a fault):",
                story_text,
            ]
        )
    lines.extend(["", "Listed additions:"])
    if additions:
        lines.extend(f"- {addition}" for addition in additions)
    else:
        lines.append("- None")
    lines.extend(["", "Listed changes:"])
    if changes:
        lines.extend(f"- {change}" for change in changes)
    else:
        lines.append("- None")
    lines.extend(["", "Label:", "Why:", ""])
    return "\n".join(lines)


def build(
    ledger: Path,
    claude_labels: Path,
    out: Path,
    *,
    per_class: int = TARGET_PER_CLASS,
    lines: tuple[Path, ...] = (),
) -> dict[str, Any]:
    ledger_rows = _rows(ledger)
    lines_rows = [row for path in lines for row in _rows(path)]
    labels: dict[tuple[str, str, int], str] = {}
    for row in _rows(claude_labels):
        cls = row.get("class")
        if cls not in {"fault", "harmless", "skip"}:
            raise ValueError("Claude labels must use fault, harmless, or skip")
        labels[_tuple_key(row)] = cls

    first_drafts: dict[tuple[str, str, int], dict[str, Any]] = {}
    for row in ledger_rows:
        if row.get("proof") in {"m3", "m4"} and row.get("kind") == "draft":
            first_drafts.setdefault(_tuple_key(row), row)

    skipped: list[dict[str, Any]] = []
    selected: list[dict[str, Any]] = []
    for cls in ("fault", "harmless"):
        candidates = sorted(
            (key for key in first_drafts if labels.get(key) == cls),
            key=lambda key: _digest(f"{key[0]}/{key[1]}/{key[2]}"),
        )
        for key in candidates:
            if sum(item["claude_class"] == cls for item in selected) >= per_class:
                break
            draft_row = first_drafts[key]
            try:
                draft_user, payload = _saved_draft(draft_row)
            except ValueError as error:
                skipped.append({"proof": key[0], "case": key[1], "sample": key[2], "reason": str(error)})
                continue
            selected.append({"key": key, "claude_class": cls, "row": draft_row, "user": draft_user, "payload": payload})

    selected.sort(
        key=lambda item: _digest(
            "order/" + "it-" + _digest(f"m5/{item['key'][0]}/{item['key'][1]}/{item['key'][2]}")[:8]
        )
    )
    items: dict[str, dict[str, Any]] = {}
    sheet_parts = [
        "# M5 blind review sheet",
        "",
        (
            "Label each draft fault if it contradicts a fact, misses the command, adds something unlisted, "
            "or changes something it does not say. Label it harmless if it is fine."
        ),
        "",
    ]
    request_rows: list[dict[str, Any]] = []
    for item in selected:
        proof, case, sample = item["key"]
        item_id = "it-" + _digest(f"m5/{proof}/{case}/{sample}")[:8]
        story_text = _story_text(lines_rows, item["row"])
        payload = review_payload_from_saved(item["user"], item["row"]["narration"])
        item["payload"] = payload
        prose = payload["draft"]
        items[item_id] = {
            "proof": proof,
            "case": case,
            "sample": sample,
            "claude_class": item["claude_class"],
            "prose": prose,
            "delivery": story_text,
        }
        sheet_parts.append(_sheet_section(item_id, item["user"], payload, item["row"]["narration"], story_text))
        llama_system, llama_user = review_system_user(payload)
        state, questions = review_questions(payload)
        jev_user = json.dumps({"state": state, "questions": questions}, ensure_ascii=False, sort_keys=True)
        for arm, system, user in (("llama", llama_system, llama_user), ("jev", "jev", jev_user)):
            request_rows.append(
                {
                    "arm": arm,
                    "case": item_id,
                    "max_tokens": 1024,
                    "proof": "m5",
                    "sample": 1,
                    "system": system,
                    "user": user,
                }
            )

    shortfall = {
        cls: max(0, per_class - sum(item["claude_class"] == cls for item in selected)) for cls in ("fault", "harmless")
    }
    key = {"items": items, "shortfall": shortfall, "skipped": skipped}
    out.mkdir(parents=True, exist_ok=True)
    (out / "m5-label-sheet.md").write_text("\n".join(sheet_parts), encoding="utf-8")
    (out / "m5-key.json").write_text(
        json.dumps(key, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out / "m5-requests.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in request_rows), encoding="utf-8"
    )
    return key


def _owner_labels(sheet: Path, item_ids: set[str]) -> dict[str, str]:
    found: dict[str, str] = {}
    current: str | None = None
    for line in sheet.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"## (it-[0-9a-f]{8})", line.strip(), re.IGNORECASE)
        if match:
            current = match.group(1).lower()
            continue
        if current is not None and line.strip().lower().startswith("label:"):
            value = line.split(":", 1)[1].strip().lower()
            if value not in {"fault", "harmless"}:
                raise ValueError(f"item {current} has invalid label")
            if current in found:
                raise ValueError(f"item {current} has duplicate label")
            found[current] = value
    for item_id in sorted(item_ids):
        if item_id not in found:
            raise ValueError(f"item {item_id} is missing label")
    return found


def _llama_objected(narration: str) -> bool:
    reply = parse_review_reply(narration, fact_handles=None)
    return (
        reply.answers_command == "no"
        or reply.changes_match == "no"
        or any(not conflict.uncertain for conflict in reply.conflicts)
    )


def score(key_path: Path, owner_sheet: Path, replies: Path, out: Path) -> dict[str, Any]:
    key = json.loads(key_path.read_text(encoding="utf-8"))
    labels = _owner_labels(owner_sheet, set(key["items"]))
    reply_map: dict[tuple[str, str], dict[str, Any]] = {}
    for row in _rows(replies):
        if row.get("proof") == "m5" and row.get("kind") in {"m5_llama", "m5_jev"}:
            reply_map.setdefault((row["case"], row["kind"]), row)

    result: dict[str, Any] = {}
    for arm, kind in (("llama", "m5_llama"), ("jev", "m5_jev")):
        objected: dict[str, bool] = {}
        unparsed: list[str] = []
        missing: list[str] = []
        elapsed: list[float] = []
        for item_id in sorted(key["items"]):
            row = reply_map.get((item_id, kind))
            if row is None:
                missing.append(item_id)
                continue
            if isinstance(row.get("elapsed_s"), (int, float)):
                elapsed.append(float(row["elapsed_s"]))
            try:
                if arm == "llama":
                    objected[item_id] = _llama_objected(row["narration"])
                else:
                    answers = json.loads(row["narration"])
                    if not isinstance(answers, dict):
                        raise ValueError("Jev reply must be an object")
                    objected[item_id] = not jev_review_verdict(answers).get("agree", False)
            except (AttributeError, KeyError, TypeError, ValueError, json.JSONDecodeError):
                objected[item_id] = False
                unparsed.append(item_id)
        faults = sum(value == "fault" for value in labels.values())
        harmless = sum(value == "harmless" for value in labels.values())
        caught = sum(objected.get(item_id, False) and labels[item_id] == "fault" for item_id in labels)
        false_objections = sum(objected.get(item_id, False) and labels[item_id] == "harmless" for item_id in labels)
        agree = sum(item_id in objected and objected[item_id] == (labels[item_id] == "fault") for item_id in labels)
        reasons = []
        if any(key["shortfall"].values()):
            reasons.append("selection shortfall")
        if missing:
            reasons.append("missing replies")
        if agree < MIN_AGREE:
            reasons.append(f"agreement {agree} is below {MIN_AGREE}")
        if caught < MIN_CAUGHT:
            reasons.append(f"caught {caught} is below {MIN_CAUGHT}")
        if false_objections > MAX_FALSE_OBJECTIONS:
            reasons.append(f"false objections {false_objections} exceeds {MAX_FALSE_OBJECTIONS}")
        result[arm] = {
            "agree": agree,
            "caught": caught,
            "faults": faults,
            "false_objections": false_objections,
            "harmless": harmless,
            "mean_elapsed_s": fmean(elapsed) if elapsed else 0.0,
            "unparsed": unparsed,
            "missing": missing,
            "passes": not reasons,
        }
        if reasons:
            result[arm]["reason"] = "; ".join(reasons)
    out.mkdir(parents=True, exist_ok=True)
    (out / "m5-score.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build or score the offline Step 4 M5 proof")
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser("build")
    build_parser.add_argument("--ledger", type=Path, required=True)
    build_parser.add_argument("--claude-labels", type=Path, required=True)
    build_parser.add_argument("--out", type=Path, required=True)
    build_parser.add_argument("--lines", type=Path, action="append", default=[])
    score_parser = sub.add_parser("score")
    score_parser.add_argument("--key", type=Path, required=True)
    score_parser.add_argument("--owner-labels", type=Path, required=True)
    score_parser.add_argument("--replies", type=Path, required=True)
    score_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "build":
            build(args.ledger, args.claude_labels, args.out, lines=tuple(args.lines))
        else:
            score(args.key, args.owner_labels, args.replies, args.out)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
