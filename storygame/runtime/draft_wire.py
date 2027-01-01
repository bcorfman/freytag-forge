"""Plain-text wire rendering for draft and repair requests."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

EXAMPLE = {
    "prose": (
        "Priya drags the kite free of the sled. The wind catches its long tail at once and snaps it against her knees."
    ),
    "attempt": {"about": ["kite", "sled"], "relocates": ["kite"], "makes": []},
    "clarify": [],
    "additions": [],
    "changes": [{"op": "place", "thing": "kite", "to": "Priya", "by": "Priya"}],
    "commitments": [],
    "discovery": None,
}


def request_data(row: Mapping[str, Any]) -> dict[str, Any]:
    value = row.get("payload")
    if isinstance(value, dict):
        return value
    value = json.loads(row["user"])
    if not isinstance(value, dict):
        raise ValueError("saved draft request is not an object")
    return value


def _value(value: Any) -> str:
    if value is None or isinstance(value, (bool, dict)):
        raise ValueError(f"cannot render value {value!r}")
    if isinstance(value, list):
        return ", ".join(_value(item) for item in value)
    return str(value)


def _check(mapping: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = set(mapping) - allowed
    if unknown:
        raise ValueError(f"unknown key {sorted(unknown)[0]!r} in {where}")


def _row(row: Mapping[str, Any]) -> str:
    _check(
        row,
        {
            "name",
            "held_by",
            "place",
            "under",
            "earlier",
            "history",
            "placed",
            "conditions",
            "damage",
            "notes",
            "seats",
            "description",
            "bio",
        },
        "row",
    )
    line = f"- {_value(row['name'])}."
    if "history" in row:
        line += f" {_value(row['history'])}"
    if "held_by" in row:
        line += f" Held by: {_value(row['held_by'])}."
    if "place" in row:
        place_label = "Place now" if "history" in row else "Place"
        place_prefix = "under " if row.get("under") else ""
        line += f" {place_label}: {place_prefix}{_value(row['place'])}."
    elif "under" in row:
        raise ValueError("under requires place")
    if "earlier" in row:
        line += f" Earlier place: {_value(row['earlier'])}."
    if "placed" in row:
        line += f" It is {_value(row['placed'])}."
    for condition in row.get("conditions", []):
        _check(condition, {"now", "can_be"}, "condition")
        line += f" State: {_value(condition['now'])}."
        if "can_be" in condition:
            line += f" It can be: {_value(condition['can_be'])}."
    if "damage" in row:
        line += f" Damage: {_value(row['damage'])}."
    for note in row.get("notes", []):
        line += f" Note: {_value(note)}."
    seats = row.get("seats", [])
    if seats:
        for seat in seats:
            _check(seat, {"side", "taken_by"}, "seat")
        if len(seats) == 1 and "side" not in seats[0]:
            occupant = seats[0]["taken_by"]
            line += " It has one seat. " + ("Nobody is in it." if occupant is None else f"{_value(occupant)} is in it.")
        else:
            parts = []
            for seat in seats:
                side = _value(seat.get("side", "seat"))
                occupant = "free" if seat["taken_by"] is None else _value(seat["taken_by"])
                parts.append(f"{side}: {occupant}")
            line += f" Seats: {'; '.join(parts)}."
    if "description" in row:
        line += f" Description: {_value(row['description'])}"
    if "bio" in row:
        line += f" {_value(row['bio'])}"
    return line


def _format_rule(value: Any) -> str:
    if isinstance(value, list):
        return f"one of {_value(value)}."
    return _value(value)


def _format_shape(name: str, value: Any) -> list[str]:
    if isinstance(value, str):
        return [f"{name}: {_value(value)}"]
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a string or object")
    _check(
        value,
        {
            "max",
            "required",
            "optional",
            "kind",
            "ref",
            "name",
            "description",
            "parent",
            "under",
            "fixed",
            "role",
            "points_to",
            "made_from",
            "opens",
            "person",
            "connects_to",
            "to",
            "about",
            "text",
            "by",
            "value",
            "op",
        },
        name,
    )
    line = f"{name}: at most {_value(value['max'])}. Each needs: {_value(value['required'])}."
    if value.get("optional"):
        line += f" It may also have: {_value(value['optional'])}."
    lines = [line]
    for key in sorted(set(value) - {"max", "required", "optional"}):
        lines.append(f"- {key}: {_format_rule(value[key])}")
    return lines


def _reply_format(fmt: Mapping[str, Any]) -> list[str]:
    _check(
        fmt,
        {"fields", "prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"},
        "reply_format",
    )
    _check(fmt["attempt"], {"about", "relocates", "makes"}, "attempt")
    lines = [f"Fields: {_value(fmt['fields'])}.", f"prose: {_value(fmt['prose'])}"]
    for key in ("about", "relocates", "makes"):
        lines.append(f"attempt.{key}: {_value(fmt['attempt'][key])}")
    lines.append(f"clarify: {_value(fmt['clarify'])}")
    changes = fmt["changes"]
    _check(changes, {"max", "op", "place", "state", "damage"}, "changes")
    lines.append(f"changes: at most {_value(changes['max'])}. {_value(changes['op'])}")
    for op in ("place", "state", "damage"):
        if op not in changes:
            continue
        rule = changes[op]
        _check(rule, {"required", "optional", "by", "to", "under", "side", "thing", "value", "op"}, op)
        lines.append(
            f"- {op} needs: {_value(rule['required'])}."
            + (f" It may also have: {_value(rule['optional'])}." if rule.get("optional") else "")
        )
        for key in sorted(set(rule) - {"required", "optional"}):
            lines.append(f"  - {key}: {_format_rule(rule[key])}")
    lines.extend(_format_shape("additions", fmt["additions"]))
    lines.extend(_format_shape("commitments", fmt["commitments"]))
    lines.append(f"discovery: {'Null.' if fmt['discovery'] is None else _value(fmt['discovery'])}")
    return lines


def _screenplay_block(payload: Mapping[str, Any], key: str, heading: str) -> list[str]:
    if key not in payload:
        return []
    values = payload[key]
    if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
        raise ValueError(f"{key} must be a list of strings")
    return [heading, *(f"- {_value(item)}" for item in values)]


def render_draft(payload: dict[str, Any]) -> tuple[str, str]:
    _check(
        payload,
        {
            "instructions",
            "reply_format",
            "command",
            "scene",
            "outline",
            "PLACES",
            "opportunities",
            "open_threads",
            "remembered",
            "known",
            "earlier_in_line",
            "just_shown",
            "standing_facts",
            "already_shown",
            "not_known_yet",
            "repair",
            "moment",
        },
        "payload",
    )
    scene = payload["scene"]
    _check(scene, {"protagonist", "place", "people", "things", "custody"}, "scene")
    outline = payload.get("outline")
    if outline is not None:
        _check(outline, {"goal", "pressure"}, "outline")
    places = payload["PLACES"]
    _check(places, {"here", "reachable", "shut", "WITH"}, "PLACES")
    if not isinstance(payload["instructions"], list):
        raise ValueError("instructions must be a list")
    lines = [_value(item) for item in payload["instructions"]]
    lines.extend(
        [
            "",
            "Example reply:",
            json.dumps(EXAMPLE, ensure_ascii=False),
            "",
            "REPLY FORMAT:",
            *_reply_format(payload["reply_format"]),
        ]
    )
    user: list[str] = [
        "CHARACTERS:",
        *(_row(row) for row in scene["people"]),
        "",
        "SCENE:",
        f"- Place: {_value(scene['place'])}.",
    ]
    if outline is not None and "goal" in outline:
        user.append(f"- Outline goal: {_value(outline['goal'])}")
    if outline is not None and "pressure" in outline:
        user.append(f"- Pressure: {_value(outline['pressure'])}")
    if "just_shown" in payload:
        user.append(f"- Just shown: {_value(payload['just_shown'])}")
    user.extend(_screenplay_block(payload, "standing_facts", "STANDING FACTS:"))
    user.extend(f"- Known: {_value(item)}" for item in payload.get("known", []))
    for custody in scene["custody"]:
        _check(custody, {"thing", "holder"}, "custody")
        user.append(f"- {_value(custody['holder'])} has {_value(custody['thing'])}.")
    if "remembered" in payload:
        remembered = payload["remembered"]
        if "thing" in remembered:
            _check(remembered, {"thing", "description"}, "remembered thing")
            user.append(f"- Remembered: {_value(remembered['thing'])}. {_value(remembered['description'])}")
        else:
            _check(remembered, {"kind", "by", "text", "about"}, "remembered commitment")
            line = (
                f"- Remembered: {_value(remembered['by'])}. "
                f"{_value(remembered['text'])} Kind: {_value(remembered['kind'])}."
            )
            if remembered.get("about"):
                line += f" About: {_value(remembered['about'])}."
            user.append(line)
    user.extend(_screenplay_block(payload, "already_shown", "ALREADY SHOWN:"))
    user.extend(_screenplay_block(payload, "not_known_yet", "NOT KNOWN YET:"))
    user.extend(["", "THINGS:", *(_row(row) for row in scene["things"]), "", "PLACES:"])
    here = places["here"]
    _check(here, {"name", "description"}, "PLACES.here")
    user.append(
        f"- Here: {_value(here['name'])}." + (f" {_value(here['description'])}" if "description" in here else "")
    )
    for place in places["reachable"]:
        _check(place, {"name", "description", "people", "things"}, "PLACES.reachable")
        line = f"- Reachable: {_value(place['name'])}." + (
            f" {_value(place['description'])}" if "description" in place else ""
        )
        if place.get("people"):
            line += f" People: {_value(place['people'])}."
        if place.get("things"):
            line += f" Things: {_value(place['things'])}."
        user.append(line)
    for place in places["shut"]:
        _check(place, {"name", "note"}, "PLACES.shut")
        user.append(f"- Shut: {_value(place['name'])}: {_value(place['note'])}.")
    if places.get("WITH"):
        user.append(f"- WITH {_value(scene['protagonist'])}: {_value(places['WITH'])}.")
    for title, key, _body in (
        ("EARLIER IN THIS LINE:", "earlier_in_line", user),
        ("OPEN THREADS:", "open_threads", user),
        ("OPPORTUNITIES:", "opportunities", user),
    ):
        if not payload.get(key):
            continue
        user.extend(["", title])
        for row in payload[key]:
            if key == "earlier_in_line":
                _check(row, {"command", "about", "prose"}, key)
                user.append(f"- {_value(row['command'])}")
                if row.get("about"):
                    user.append(f"  About: {_value(row['about'])}.")
                user.append(f"  Shown: {_value(row['prose'])}")
            elif key == "open_threads":
                _check(row, {"handle", "kind", "thing", "promise", "points_to"}, key)
                line = f"- {_value(row['handle'])}: Kind: {_value(row['kind'])}. Thing: {_value(row['thing'])}."
                if "promise" in row and row["promise"] is not None:
                    line += f" Promise: {_value(row['promise'])}."
                if row.get("points_to") is not None:
                    line += f" Points to: {_value(row['points_to'])}."
                user.append(line)
            else:
                _check(row, {"handle", "earn_when"}, key)
                line = f"- {_value(row['handle'])}: {_value(row['earn_when'])}."
                user.append(line)
    if "repair" in payload:
        repair = payload["repair"]
        _check(repair, {"previous_reply", "problems"}, "repair")
        user.extend(["", "REPAIR:", f"- Your previous reply: {_value(repair['previous_reply'])}"])
        for problem in repair["problems"]:
            _check(problem, {"field", "problem", "fact", "draft_words"}, "repair problem")
            prefix = f" in {_value(problem['field'])}" if problem.get("field") else ""
            line = f"- Problem{prefix}: {_value(problem['problem'])}"
            if problem.get("fact") is not None:
                line += f" Fact: {_value(problem['fact'])}."
            if "draft_words" in problem:
                line += f" Draft words: {_value(problem['draft_words'])}."
            user.append(line)
    if "moment" in payload:
        moment = payload["moment"]
        _check(moment, {"if", "notes"}, "moment")
        if not isinstance(moment["notes"], list):
            raise ValueError("moment.notes must be a list")
        heading = (
            f"IF THE COMMAND {_value(moment['if'])}, notes for the prose, all of them, in order:"
            if "if" in moment
            else "THIS MOMENT, notes for the prose, all of them, in order:"
        )
        user.extend(["", heading, *(f"- {_value(note)}" for note in moment["notes"])])
    user.extend(
        [
            "",
            "PLAYER:",
            f"- {_value(scene['protagonist'])}. Place: {_value(scene['place'])}.",
            f"- {_value(payload['command'])}",
        ]
    )
    return "\n".join(lines), "\n".join(user)
