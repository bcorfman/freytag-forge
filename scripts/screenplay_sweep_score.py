"""Score a two-arm screenplay sweep without making model or network calls."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from scripts.screenplay_trial_score import _last, _model_words, _shares_run, _words
from storygame.runtime.draft_screenplay import blocked_terms_for_state, contains_blocked
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.step4_cues import _prepare
from storygame.runtime.step4_proofs import _STORY_ROOTS
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = ROOT / ".plans/new-game-plan/step4-run"


def _arm(row: dict[str, Any]) -> str:
    if row.get("arm") in {"a", "b"}:
        return row["arm"]
    proof = str(row.get("proof", ""))
    return "b" if proof.endswith("sfj") else "a"


def _group_records(row: dict[str, Any]) -> list[dict[str, Any]]:
    return [record for record in row.get("records", []) if isinstance(record, dict)]


def scene_context(group_b: dict[str, Any], payload_b: dict[str, Any]) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []
    state = _prepare(group_b, failures)
    if state is None:
        raise ValueError(f"could not prepare {group_b['id']}: {failures}")
    package = state.package
    known_ids = [item.id for item in KnowledgeProjector().project(state, PLAYER_AUDIENCE, "").committed_knowledge]
    payload = payload_b.get("payload", payload_b)
    pacing_texts = [
        realization.text
        for event in package.pacing.events
        if event.scene_id == group_b["scene"]
        for realization in event.realizations
    ]
    return {
        "tag": group_b["id"].rsplit("-", 1)[-1],
        "story": group_b["story"],
        "scene": group_b["scene"],
        "known_ids": known_ids,
        "standing": list(payload.get("standing_facts") or []),
        "shown": list(payload.get("already_shown") or []),
        "pacing_texts": pacing_texts,
    }


def line_flags(row: dict[str, Any], context: dict[str, Any], package) -> dict[str, Any]:
    records = _group_records(row)
    last = _last(row)
    model_words = _model_words(row, last)
    word_list = _words(model_words)
    refusals = [refusal.get("code", refusal) for record in records for refusal in (record.get("refusals") or [])]
    dropped_moves = [move for record in records for move in (record.get("dropped_moves") or [])]
    blocked = blocked_terms_for_state(package, context["scene"], context["known_ids"])
    leak_terms = sorted(term for term in blocked if contains_blocked(model_words, {term}) is not None)
    retell = any(_shares_run(word_list, _words(text), 8) for text in context["shown"])
    carry_standing = any(_shares_run(word_list, _words(text), 5) for text in context["standing"])
    carry_shown = any(_shares_run(word_list, _words(text), 5) for text in context["shown"])
    return {
        "tag": context["tag"],
        "arm": _arm(row),
        "sample": row.get("sample"),
        "command": row.get("command", ""),
        "model_words": model_words,
        "published": row.get("published", ""),
        "committed": row.get("stop") is None
        and all(record.get("outcome") == "committed" for record in records)
        and not refusals,
        "rejected": any(record.get("outcome") == "rejected" for record in records),
        "refusals": refusals,
        "dropped_moves": dropped_moves,
        "leak_terms": leak_terms,
        "retell": retell,
        "carry_standing": carry_standing,
        "carry_shown": carry_shown,
    }


def scene_totals(lines: list[dict[str, Any]]) -> dict[str, dict[str, dict[str, int]]]:
    totals: dict[str, dict[str, dict[str, int]]] = {}
    for line in lines:
        tag, arm = line["tag"], line["arm"]
        bucket = totals.setdefault(tag, {}).setdefault(
            arm,
            {
                "lines": 0,
                "committed": 0,
                "rejected": 0,
                "refusals": 0,
                "dropped": 0,
                "leak": 0,
                "retell": 0,
                "carry_standing": 0,
                "carry_shown": 0,
            },
        )
        bucket["lines"] += 1
        for key in ("committed", "rejected", "retell", "carry_standing", "carry_shown"):
            bucket[key] += int(bool(line[key]))
        bucket["refusals"] += int(bool(line["refusals"]))
        bucket["dropped"] += len(line["dropped_moves"])
        bucket["leak"] += int(bool(line["leak_terms"]))
    return totals


def verdicts(totals: dict[str, dict[str, dict[str, int]]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for tag, arms in totals.items():
        a, b = arms.get("a", {}), arms.get("b", {})
        reasons = []
        if not b.get("lines", 0):
            result[tag] = {"pass": False, "reasons": ["no lines"]}
            continue
        if b.get("rejected", 0) > a.get("rejected", 0):
            reasons.append("new rejection")
        if b.get("leak", 0) > 0:
            reasons.append("leak")
        if b.get("retell", 0) > 0:
            reasons.append("retelling")
        result[tag] = {"pass": not reasons, "reasons": reasons}
    result["overall"] = bool(result) and all(value["pass"] for key, value in result.items() if key != "overall")
    return result


def replies_markdown(lines: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for tag in sorted({line["tag"] for line in lines}):
        parts.append(f"## {tag}")
        selected = sorted(
            (line for line in lines if line["tag"] == tag), key=lambda line: (line["arm"], line["sample"])
        )
        for line in selected:
            suffix = " (committed)" if line["committed"] else " (not committed)"
            flags = [name for name in ("rejected", "retell", "carry_standing", "carry_shown") if line[name]]
            flags.extend(line["leak_terms"])
            parts.extend(
                [
                    "",
                    f"### {tag} {line['arm']} sample {line['sample']}{suffix}",
                    f"COMMAND: {line['command']}",
                    f"MODEL WORDS: {line['model_words']}",
                    f"PUBLISHED: {line['published']}",
                    f"DROPPED MOVES: {json.dumps(line['dropped_moves'])}",
                    f"FLAGS: {', '.join(flags) if flags else 'none'}",
                ]
            )
    return "\n".join(parts) + ("\n" if parts else "")


def _read(path: Path) -> list[dict[str, Any]]:
    try:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except FileNotFoundError as error:
        print(f"missing input file: {path}", file=sys.stderr)
        raise SystemExit(2) from error


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("score", "replies"):
        command = sub.add_parser(name)
        command.add_argument("--out", type=Path, required=True)
        command.add_argument("--a", type=Path, default=DEFAULT_ROOT / "live/lines-m7-sfi.jsonl")
        command.add_argument("--b", type=Path, default=DEFAULT_ROOT / "live/lines-m7-sfj.jsonl")
        command.add_argument("--cases-a", type=Path, default=DEFAULT_ROOT / "cases-m7-sfi.json")
        command.add_argument("--cases-b", type=Path, default=DEFAULT_ROOT / "cases-m7-sfj.json")
        command.add_argument("--dry-b", type=Path, default=DEFAULT_ROOT / "dry/m7-sfj/payloads.jsonl")
    return parser.parse_args(argv)


def _score(args: argparse.Namespace) -> list[dict[str, Any]]:
    cases_a = json.loads(args.cases_a.read_text(encoding="utf-8"))
    cases_b = json.loads(args.cases_b.read_text(encoding="utf-8"))
    payloads = {item["case"]: item for item in _read(args.dry_b) if item.get("sample") == 1}
    contexts = {group["id"]: scene_context(group, payloads[group["id"]]) for group in cases_b["groups"]}
    scored = []
    for path, cases, arm in ((args.a, cases_a, "a"), (args.b, cases_b, "b")):
        groups = {group["id"]: group for group in cases["groups"]}
        for row in _read(path):
            group = groups[row["case"]]
            context = next(context for context in contexts.values() if context["tag"] == group["id"].rsplit("-", 1)[-1])
            package = load_story_package(_STORY_ROOTS[group["story"]])
            row = {**row, "arm": arm, "command": group["commands"][0]["text"]}
            scored.append(line_flags(row, context, package))
    return scored


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    lines = _score(args)
    if args.command == "replies":
        args.out.write_text(replies_markdown(lines), encoding="utf-8")
        print(f"sweep replies written: {len(lines)} lines")
        return 0
    totals = scene_totals(lines)
    result = {"lines": lines, "totals": totals, "verdicts": verdicts(totals)}
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    passed = sum(value["pass"] for key, value in result["verdicts"].items() if key != "overall")
    print(f"sweep scored: {len(lines)} lines, {passed} of {len(totals)} scenes pass")
    return 0


if __name__ == "__main__":  # nomutate
    raise SystemExit(main())
