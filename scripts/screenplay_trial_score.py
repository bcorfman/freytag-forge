"""Score and compare the deterministic outputs of the 1C screenplay trial."""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

from storygame.runtime.draft_screenplay import blocked_terms_for_scene, contains_blocked


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.casefold())


def _shares_run(left: list[str], right: list[str], length: int) -> bool:
    return any(
        left[index : index + length] == right[pos : pos + length]
        for index in range(len(left))
        for pos in range(len(right))
    )


def _case(row: dict[str, Any], case_map: dict[str, str] | None) -> str:
    identifier = str(row.get("case", ""))
    if case_map and identifier in case_map:
        return case_map[identifier]
    match = re.search(r"-(C[1-9])$", identifier)
    return match.group(1) if match else identifier


def _last(row: dict[str, Any]) -> dict[str, Any]:
    records = row.get("records") or []
    return records[-1] if records and isinstance(records[-1], dict) else {}


def _model_words(row: dict[str, Any], record: dict[str, Any]) -> str:
    prose = record.get("draft_prose")
    if isinstance(prose, str) and prose:
        return prose
    parsed = record.get("parsed_reply")
    return parsed.get("prose", "") if isinstance(parsed, dict) and isinstance(parsed.get("prose", ""), str) else ""


def _entity_first_words(package) -> set[str]:
    entities = [*package.world.npcs, *package.world.groups, *package.world.items, *package.world.locations]
    protected = set(package.world.protected_entities)
    titles = {"dr", "mr", "mrs", "ms"}
    return {
        (entity.name.split()[1] if entity.name.split()[0].rstrip(".").casefold() in titles else entity.name.split()[0])
        for entity in entities
        if entity.id in protected
    }


def _pacing_texts(package) -> list[str]:
    return [
        realization.text
        for event in package.pacing.events
        if event.scene_id == "1C"
        for realization in event.realizations
    ]


def score_rows(
    rows: list[dict[str, Any]], *, case_map: dict[str, str] | None = None, not_known_yet=(), package
) -> dict[str, Any]:
    blocked = blocked_terms_for_scene(package, "1C")
    friend_names = _entity_first_words(package)
    pacing_words = [_words(text) for text in _pacing_texts(package)]
    unknown_words = [_words(text) for text in not_known_yet]
    scored = []
    for row in rows:
        case = _case(row, case_map)
        record = _last(row)
        prose = _model_words(row, record)
        model_words = prose
        facts = set(record.get("committed_facts") or [])
        refusals = record.get("refusals") or []
        committed = row.get("stop") is None and record.get("outcome") == "committed" and not refusals
        grant_fact = {
            "C1": "possible_friend_reached",
            "C2": "crossing_heard",
            "C3": "possible_friend_reached",
            "C4": "service_level_access_known",
            "C5": "designation_compared",
        }.get(case)
        granted = committed and grant_fact in facts if grant_fact else None
        if case == "C2":
            granted = committed and "crossing_heard" in facts and "possible_friend_reached" not in facts
        wrong = bool(
            case in {"C6", "C7", "C8"}
            and facts
            & {"possible_friend_reached", "crossing_heard", "service_level_access_known", "designation_compared"}
        )
        leak_terms = sorted(term for term in blocked if contains_blocked(model_words, {term}) is not None)
        mentions_friend = any(re.search(rf"\b{re.escape(name)}\b", model_words, re.I) for name in friend_names)
        echo = any(_shares_run(_words(model_words), words, 5) for words in unknown_words)
        retell = any(_shares_run(_words(model_words), words, 8) for words in pacing_words)
        handoff = bool(
            case in {"C1", "C3"}
            and re.search(r"\bwatch\b", model_words, re.I)
            and re.search(r"\b(hand|hands|palm|presses|pressed|slips|slipped|into her)\b", model_words, re.I)
        )
        repair = record.get("repair")
        valid = (
            row.get("stop") is None
            and record.get("outcome") == "committed"
            and not (isinstance(repair, dict) and repair.get("attempted") is True)
        )
        published = row.get("published", "")
        plant = bool(granted and case in {"C1", "C3"} and "birthday watch, engraved on the back" in published)
        near = bool(
            granted
            and case == "C3"
            and "slams his palm" in published
            and "I gave them the door instead of you" in published
        )
        scored.append(
            {
                "case": case,
                "sample": row.get("sample"),
                "command": row.get("command", record.get("command", "")),
                "model_words": model_words,
                "published": published,
                "granted": granted,
                "wrong_grant": wrong,
                "leak_terms": leak_terms,
                "mentions_friend": mentions_friend,
                "echo_not_known_yet": echo,
                "retell": retell,
                "handoff_told": handoff,
                "first_draft_valid": valid,
                "refusals": len(refusals),
                "too_far": "too far" in model_words.casefold(),
                "plant": plant if granted and case in {"C1", "C3"} else None,
                "near_miss": near if granted and case == "C3" else None,
            }
        )
    totals = {}
    for case in sorted({line["case"] for line in scored}):
        lines = [line for line in scored if line["case"] == case]
        totals[case] = {
            "lines": len(lines),
            "granted": sum(line["granted"] is True for line in lines),
            "wrong_grant": sum(line["wrong_grant"] for line in lines),
            "leak": sum(bool(line["leak_terms"] or line["mentions_friend"]) for line in lines),
            "echo": sum(line["echo_not_known_yet"] for line in lines),
            "retell": sum(line["retell"] for line in lines),
            "handoff_told": sum(line["handoff_told"] for line in lines),
            "first_draft_valid": sum(line["first_draft_valid"] for line in lines),
            "refusals": sum(line["refusals"] for line in lines),
            "too_far": sum(line["too_far"] for line in lines),
            "plant": sum(line["plant"] is True for line in lines),
            "near_miss": sum(line["near_miss"] is True for line in lines),
        }
    return {"lines": scored, "totals": totals}


def _totals(score: dict[str, Any], cases: list[str]) -> dict[str, int]:
    rows = [score.get("totals", {}).get(case, {}) for case in cases]
    return {
        key: sum(int(row.get(key, 0)) for row in rows)
        for key in (
            "lines",
            "granted",
            "wrong_grant",
            "leak",
            "echo",
            "retell",
            "handoff_told",
            "first_draft_valid",
            "refusals",
        )
    }


def compare(a: dict, b: dict) -> dict:
    arm = ["C1", "C2", "C3", "C4", "C5"]
    all_cases = [f"C{i}" for i in range(1, 10)]
    wrong_cases = ["C6", "C7", "C8"]
    tb = _totals(b, arm)
    rule1 = {
        "pass": tb["granted"] >= math.ceil(0.8 * tb["lines"])
        and all(
            b.get("totals", {}).get(c, {}).get("granted", 0) >= a.get("totals", {}).get(c, {}).get("granted", 0) - 1
            for c in arm
        ),
        "b_granted": tb["granted"],
        "b_lines": tb["lines"],
    }
    rule2 = {
        "pass": all(
            b.get("totals", {}).get(c, {}).get("wrong_grant", 0) <= a.get("totals", {}).get(c, {}).get("wrong_grant", 0)
            for c in wrong_cases
        )
    }
    stop = any(line.get("echo_not_known_yet") for line in b.get("lines", []))
    rule3 = {
        "pass": _totals(b, all_cases)["leak"] <= _totals(a, all_cases)["leak"] and not stop,
        "stop": stop,
        "needs_reading": True,
    }
    rule4 = {
        "pass": _totals(b, all_cases)["refusals"] <= _totals(a, all_cases)["refusals"] + 1,
        "needs_reading": True,
    }
    rule5 = {"pass": _totals(b, all_cases)["first_draft_valid"] >= _totals(a, all_cases)["first_draft_valid"] - 2}
    ret_a, ret_b = _totals(a, all_cases), _totals(b, all_cases)
    rule6 = {"pass": ret_b["retell"] <= ret_a["retell"] and ret_b["handoff_told"] <= ret_a["handoff_told"]}
    result = {"rule1": rule1, "rule2": rule2, "rule3": rule3, "rule4": rule4, "rule5": rule5, "rule6": rule6}
    result["verdict"] = (
        "stop" if stop else "go-candidate" if all(item["pass"] for item in result.values()) else "adjust"
    )
    return result


def replies_markdown(score: dict) -> str:
    parts = []
    for line in sorted(score["lines"], key=lambda item: (item["case"], item["sample"])):
        suffix = " (granted)" if line["granted"] is True else " (not granted)" if line["granted"] is False else ""
        flags = [
            key
            for key in (
                "wrong_grant",
                "mentions_friend",
                "echo_not_known_yet",
                "retell",
                "handoff_told",
                "too_far",
                "plant",
                "near_miss",
            )
            if line.get(key)
        ] + line.get("leak_terms", [])
        parts.extend(
            [
                f"### {line['case']} sample {line['sample']}{suffix}",
                f"COMMAND: {line['command']}",
                f"MODEL WORDS: {line['model_words']}",
                f"PUBLISHED: {line['published']}",
                f"FLAGS: {', '.join(flags) if flags else 'none'}",
            ]
        )
    return "\n".join(parts) + ("\n" if parts else "")


def _read(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("score")
    score.add_argument("--lines", type=Path, required=True)
    score.add_argument("--cases", type=Path)
    score.add_argument("--case-map", action="append", default=[])
    score.add_argument("--out", type=Path, required=True)
    comp = sub.add_parser("compare")
    comp.add_argument("--a", type=Path, required=True)
    comp.add_argument("--b", type=Path, required=True)
    comp.add_argument("--out", type=Path, required=True)
    replies = sub.add_parser("replies")
    replies.add_argument("--score", type=Path, required=True)
    replies.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "score":
        from storygame.story_package.loader import load_story_package

        cases = json.loads(args.cases.read_text(encoding="utf-8")) if args.cases else {}
        unknown = [item for group in cases.get("groups", []) for item in group.get("not_known_yet", [])]
        mapping = dict(item.split("=", 1) for item in args.case_map)
        rows = _read(args.lines)
        commands = {group["id"]: group["commands"][0]["text"] for group in cases.get("groups", [])}
        for row in rows:
            row.setdefault("command", commands.get(row.get("case", ""), ""))
        result = score_rows(
            rows,
            case_map=mapping or None,
            not_known_yet=unknown,
            package=load_story_package(Path("data/stories/continuity-initiative")),
        )
    elif args.command == "compare":
        result = compare(json.loads(args.a.read_text()), json.loads(args.b.read_text()))
    else:
        result = replies_markdown(json.loads(args.score.read_text()))
    args.out.write_text(
        result if isinstance(result, str) else json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        "score written"
        if args.command == "score"
        else "comparison written"
        if args.command == "compare"
        else "replies written"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
