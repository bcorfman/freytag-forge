"""Audit screenplay-form additions against the ordinary step-four request."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

from storygame.runtime.draft_request import REQUEST_LIMIT_BYTES, blocked_terms_for_state
from storygame.runtime.draft_screenplay import BRIEFING_LINES, contains_blocked, screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.step4_cues import _final_reply, _prepare
from storygame.runtime.step4_proofs import _review_reply

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / ".plans/new-game-plan/step4-run/cases.json"
PLAYER_AUDIENCE = "player"
BRIEFING_LINES_FLAT = tuple(line for lines in BRIEFING_LINES.values() for line in lines)


def audit_groups() -> list[dict]:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    groups = [
        {
            **group,
            "cue": "nudge_follow",
            "prelude": [*group["prelude"], group["commands"][0]["text"]],
            "expect_lines": [],
            "samples": 1,
            "commands": [{"id": group["id"] + "-audit", "text": group["commands"][1]["text"]}],
        }
        for group in cases["gate_s"]
    ]
    groups.append(
        {
            "id": "S-LH1B-entry",
            "story": "lighthouse-keeper-discovery",
            "scene": "1B",
            "visit": "first",
            "cue": "nudge_follow",
            "prelude": [],
            "expect_lines": [],
            "samples": 1,
            "commands": [{"id": "S-LH1B-entry-audit", "text": "Look around the lamp room."}],
        }
    )
    return groups


def not_known_yet_for(story: str, scene: str) -> list[str]:
    if (story, scene) == ("continuity-initiative", "1C"):
        return ["The number under the hooded woman's hood."]
    return []


def flags_for(
    standing_facts: list[str],
    already_shown: list[str],
    not_known_yet: list[str],
    situation: str,
    blocked,
    a_size: int,
    b_size: int,
    a_trimmed: int,
    b_trimmed: int,
) -> list[str]:
    flags: list[str] = []
    if any(item != situation for item in standing_facts):
        flags.append("sub-position")
    if any('"' in item or "“" in item or "”" in item for item in already_shown):
        flags.append("quoted-line")
    if any(contains_blocked(item, blocked) is not None for item in (*standing_facts, *already_shown, *not_known_yet)):
        flags.append("leak")
    if b_size > REQUEST_LIMIT_BYTES or b_trimmed > a_trimmed:
        flags.append("size")
    if not not_known_yet:
        flags.append("no-not-known")
    return flags


def _run(state, text: str, group: dict, form_lines: list[str] | None):
    captured: list[dict[str, Any]] = []

    def model(request: DraftRequest) -> str:
        if request.kind == "review":
            return _review_reply()
        captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, group)

    context = screenplay_form(form_lines) if form_lines is not None else None
    if context is None:
        run_draft_line(state, text, model)
    else:
        with context:
            run_draft_line(state, text, model)
    if not captured:
        raise RuntimeError(f"no draft request captured for {group['id']}")
    payload = captured[-1]
    system, user = render_draft(payload)
    trimmed = state.draft_log[-1].get("request_trimmed", 0)
    return payload, system, user, trimmed


def audit_row(group) -> dict:
    command = group["commands"][0]["text"]
    failures: list[dict[str, Any]] = []
    state = _prepare(group, failures)
    if state is None:
        raise RuntimeError(f"could not prepare {group['id']}: {failures}")
    state_a = copy.deepcopy(state)
    state_b = copy.deepcopy(state)
    a_payload, a_system, a_user, a_trimmed = _run(state_a, command, group, None)
    standing: list[str] = []
    shown: list[str] = []
    unknown = not_known_yet_for(group["story"], group["scene"])
    error = None
    try:
        b_payload, b_system, b_user, b_trimmed = _run(state_b, command, group, unknown)
        standing = b_payload.get("standing_facts", [])
        shown = b_payload.get("already_shown", [])
        unknown = b_payload.get("not_known_yet", [])
        projection = KnowledgeProjector().project(state_b, PLAYER_AUDIENCE, command)
        blocked = blocked_terms_for_state(
            state_b.package, state_b.current_scene_id, [item.id for item in projection.committed_knowledge]
        )
        situation = standing[0] if standing else ""
        flags = flags_for(
            standing,
            shown,
            unknown,
            situation,
            blocked,
            len(json.dumps(a_payload)),
            len(json.dumps(b_payload)),
            a_trimmed,
            b_trimmed,
        )
    except ValueError as caught:
        error = str(caught)
        b_system = b_user = ""
        flags = ["error"]
    return {
        "id": group["id"],
        "story": group["story"],
        "scene": group["scene"],
        "visit": group["visit"],
        "command": command,
        "a_user": a_user,
        "b_user": b_user,
        "a_system": a_system,
        "b_system": b_system,
        "standing_facts": standing,
        "already_shown": shown,
        "not_known_yet": unknown,
        "flags": flags,
        "error": error,
    }


def render_markdown(rows) -> str:
    lines = [
        "# Screenplay form audit: every scene",
        "",
        "| id | story | scene | visit | command | standing | shown | not known | flags |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        flags = ", ".join(row["flags"]) or "none"
        lines.append(
            f"| {row['id']} | {row['story']} | {row['scene']} | {row['visit']} | {row['command']} | "
            f"{len(row['standing_facts'])} | {len(row['already_shown'])} | {len(row['not_known_yet'])} | {flags} |"
        )
    lines.append("")
    for row in rows:
        lines.extend([f"## {row['id']}", "", f"COMMAND: {row['command']}", ""])
        if row["error"] is not None:
            lines.extend([f"ERROR: {row['error']}", ""])
            continue
        for heading, key in (
            ("STANDING FACTS:", "standing_facts"),
            ("ALREADY SHOWN:", "already_shown"),
            ("NOT KNOWN YET:", "not_known_yet"),
        ):
            lines.extend([heading, *(f"- {item}" for item in row[key]), ""])
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = []
    errors = 0
    for group in audit_groups():
        try:
            row = audit_row(group)
        except ValueError as error:
            row = {
                "id": group["id"],
                "story": group["story"],
                "scene": group["scene"],
                "visit": group["visit"],
                "command": group["commands"][0]["text"],
                "a_user": "",
                "b_user": "",
                "a_system": "",
                "b_system": "",
                "standing_facts": [],
                "already_shown": [],
                "not_known_yet": [],
                "flags": ["error"],
                "error": str(error),
            }
        errors += row["error"] is not None
        rows.append(row)
    args.out.write_text(render_markdown(rows), encoding="utf-8")
    print(f"audit written: {len(rows)} rows, {errors} errors")
    return int(errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())  # nomutate
