"""Strict, standalone parsing for draft and review replies."""

import json
import re
from collections.abc import Collection
from dataclasses import dataclass
from difflib import get_close_matches
from typing import Any, NamedTuple


class ReplyRefused(ValueError):
    def __init__(self, code: str, field: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.field = field


# Request sections that may be echoed at the top level of a draft reply.
ECHOED_REQUEST_KEYS = {
    "fields",
    "reply_format",
    "instructions",
    "command",
    "just_shown",
    "known",
    "opportunities",
    "outline",
    "repair",
    "scene",
    "earlier_in_line",
    "open_threads",
    "PLACES",
    "remembered",
}

REPLY_FIELDS = ("prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery")
ALLOWED_DAMAGE_VALUES = frozenset(("destroyed", "incapacitated"))


@dataclass(frozen=True)
class Person:
    part: str
    motivation: str


@dataclass(frozen=True)
class Addition:
    ref: str
    name: str
    kind: str
    parent: str
    under: bool
    fixed: bool
    description: str
    role: str
    points_to: str | None
    person: Person | None
    connects_to: tuple[str, ...]
    made_from: tuple[str, ...] = ()
    opens: str | None = None


@dataclass(frozen=True)
class Change:
    op: str
    thing: str
    by: str
    to: str | None
    under: bool | None
    value: str | None
    side: str | None = None


@dataclass(frozen=True)
class Commitment:
    kind: str
    by: str
    to: str | None
    about: tuple[str, ...]
    text: str


class Attempt(NamedTuple):
    about: tuple[str, ...]
    relocates: tuple[str, ...]


@dataclass(frozen=True)
class DraftReply:
    prose: str
    attempt: Attempt
    clarify: tuple[str, ...]
    additions: tuple[Addition, ...]
    changes: tuple[Change, ...]
    commitments: tuple[Commitment, ...]
    discovery: str | None


@dataclass(frozen=True)
class Conflict:
    caused_by: str
    draft_words: str
    fact: str | None
    uncertain: bool


@dataclass(frozen=True)
class ReviewReply:
    answers_command: str
    changes_match: str
    discovery_met: str | None
    conflicts: tuple[Conflict, ...]


class _Pairs(list):
    pass


def _refuse(code: str, field: str = "") -> None:
    raise ReplyRefused(code, field)


def _load(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw, object_pairs_hook=_Pairs, parse_constant=lambda _: _refuse("bad_json"))
    except ReplyRefused:
        raise
    except (TypeError, ValueError, json.JSONDecodeError):
        _refuse("bad_json")
    value = _materialize(parsed, "")
    if not isinstance(value, dict):
        _refuse("not_object")
    return value


def _review_json(raw: str) -> dict[str, Any]:
    start = raw.find("{")
    if start < 0 or "}" in raw[:start]:
        _refuse("bad_json")
    decoder = json.JSONDecoder(object_pairs_hook=_Pairs, parse_constant=lambda _: _refuse("bad_json"))
    transformed = _quote_review_bare_values(raw[start:])
    try:
        parsed, end = decoder.raw_decode(transformed, 0)
    except ReplyRefused:
        raise
    except (TypeError, ValueError, json.JSONDecodeError):
        _refuse("bad_json")
    suffix = transformed[end:]
    if "{" in suffix or "}" in suffix:
        _refuse("bad_json")
    value = _materialize(parsed, "")
    if not isinstance(value, dict):
        _refuse("not_object")
    return value


def _quote_review_bare_values(raw: str) -> str:
    allowed = {"answers_command", "changes_match", "discovery_met", "uncertain"}
    result: list[str] = []
    i = 0
    while i < len(raw):
        if raw[i] != '"':
            result.append(raw[i])
            i += 1
            continue
        try:
            token, end = json.JSONDecoder().raw_decode(raw, i)
        except (TypeError, ValueError, json.JSONDecodeError):
            result.append(raw[i:])
            break
        result.append(raw[i:end])
        i = end
        if not isinstance(token, str) or token not in allowed:
            continue
        colon = i
        while colon < len(raw) and raw[colon].isspace():
            colon += 1
        if colon >= len(raw) or raw[colon] != ":":
            continue
        value_start = colon + 1
        while value_start < len(raw) and raw[value_start].isspace():
            value_start += 1
        choices = r"yes|no|uncertain" if token != "uncertain" else r"true|false"
        match = re.match(rf"({choices})(?=\s*[,}}])", raw[value_start:])
        if match:
            result.append(raw[i:value_start])
            result.append(json.dumps(match.group(1)))
            i = value_start + len(match.group(1))
    return "".join(result)


def _materialize(value: Any, path: str) -> Any:
    if isinstance(value, _Pairs):
        result: dict[str, Any] = {}
        for key, child in value:
            child_path = f"{path}.{key}" if path else key
            if key in result:
                _refuse("duplicate_key", child_path)
            result[key] = _materialize(child, child_path)
        return result
    if isinstance(value, list):
        return [_materialize(child, f"{path}.{i}") for i, child in enumerate(value)]
    return value


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        _refuse("bad_type", field)
    return value


def _keys(value: dict[str, Any], allowed: set[str], field: str) -> None:
    for key in value:
        if key not in allowed:
            _refuse("unknown_field", f"{field}.{key}" if field else key)


def _required(value: dict[str, Any], required: set[str], field: str) -> None:
    for key in required:
        if key not in value:
            _refuse("missing_field", f"{field}.{key}" if field else key)


def _string(value: Any, field: str, *, nonempty: bool = False, limit: int | None = None) -> str:
    if not isinstance(value, str):
        _refuse("bad_type", field)
    if nonempty and not value:
        _refuse("bad_value", field)
    if limit is not None and len(value) > limit:
        _refuse("too_long", field)
    return value


def _list(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        _refuse("bad_type", field)
    return value


def read_changes(value: Any) -> list[Any]:
    if isinstance(value, dict):
        changes = []
        for op, items in value.items():
            if op not in {"place", "state", "damage"} or not isinstance(items, list):
                _refuse("bad_type", "changes")
            for item in items:
                if not isinstance(item, dict):
                    _refuse("bad_type", "changes")
                if "op" in item and item["op"] != op:
                    _refuse("bad_type", "changes")
                changes.append(item if "op" in item else {**item, "op": op})
        return changes
    return _list(value, "changes")


def _bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        _refuse("bad_type", field)
    return value


def _enum(value: Any, field: str, choices: set[str]) -> str:
    value = _string(value, field)
    if value not in choices:
        _refuse("bad_value", field)
    return value


def _yes_no(value: Any, field: str, choices: set[str]) -> str:
    """Read JSON true and false as the words yes and no; anything else must be one of the choices."""
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return _enum(value, field, choices)


def _attempt(value: Any) -> Attempt:
    obj = _object(value, "attempt")
    _keys(obj, {"about", "relocates"}, "attempt")
    _required(obj, {"about", "relocates"}, "attempt")
    result = []
    for key in ("about", "relocates"):
        items = _list(obj[key], f"attempt.{key}")
        result.append(
            tuple(_string(item, f"attempt.{key}.{i}", nonempty=True, limit=80) for i, item in enumerate(items))
        )
    return Attempt(*result)


def _addition(value: Any, index: int, refs: set[str]) -> Addition:
    field = f"additions.{index}"
    obj = _object(value, field)
    allowed = {
        "ref",
        "name",
        "kind",
        "parent",
        "under",
        "fixed",
        "description",
        "role",
        "points_to",
        "person",
        "connects_to",
        "made_from",
        "opens",
    }
    _keys(obj, allowed, field)
    _required(obj, {"ref", "name", "kind", "parent", "description"}, field)
    ref = _string(obj["ref"], f"{field}.ref")
    if not re.fullmatch(r"new\d+", ref):
        _refuse("bad_value", f"{field}.ref")
    if ref in refs:
        _refuse("duplicate_ref", f"{field}.ref")
    refs.add(ref)
    name = _string(obj["name"], f"{field}.name", nonempty=True, limit=80)
    kind = _enum(obj["kind"], f"{field}.kind", {"thing", "container", "supporter", "character", "group", "area"})
    parent = _string(obj["parent"], f"{field}.parent", nonempty=True, limit=80)
    description = _string(obj["description"], f"{field}.description", limit=300)
    under = _bool(obj.get("under", False), f"{field}.under")
    fixed = _bool(obj.get("fixed", False), f"{field}.fixed")
    role = _enum(obj.get("role", "scenery"), f"{field}.role", {"scenery", "lead", "obstacle"})
    points_to = obj.get("points_to") if isinstance(obj.get("points_to"), str) else None
    if kind == "character" and "person" not in obj:
        _refuse("missing_field", f"{field}.person")
    if kind != "character" and "person" in obj:
        _refuse("bad_value", f"{field}.person")
    person = None
    if "person" in obj:
        person_obj = _object(obj["person"], f"{field}.person")
        _keys(person_obj, {"part", "motivation"}, f"{field}.person")
        _required(person_obj, {"part", "motivation"}, f"{field}.person")
        person = Person(
            _string(person_obj["part"], f"{field}.person.part", limit=200),
            _string(person_obj["motivation"], f"{field}.person.motivation", limit=200),
        )
    if kind != "area" and "connects_to" in obj:
        _refuse("bad_value", f"{field}.connects_to")
    connects = tuple()
    if "connects_to" in obj:
        connects = tuple(
            _string(item, f"{field}.connects_to.{i}", nonempty=True, limit=80)
            for i, item in enumerate(_list(obj["connects_to"], f"{field}.connects_to"))
        )
    made_from = tuple(
        _string(item, f"{field}.made_from.{i}", nonempty=True, limit=80)
        for i, item in enumerate(_list(obj.get("made_from", []), f"{field}.made_from"))
    )
    if len(made_from) > 4:
        _refuse("too_many", f"{field}.made_from")
    opens = None
    if "opens" in obj:
        opens = _string(obj["opens"], f"{field}.opens", nonempty=True, limit=80)
        if kind not in {"thing", "container", "supporter"}:
            _refuse("bad_value", f"{field}.opens")
    return Addition(
        ref, name, kind, parent, under, fixed, description, role, points_to, person, connects, made_from, opens
    )


def _change(value: Any, index: int) -> Change:
    field = f"changes.{index}"
    obj = _object(value, field)
    _required(obj, {"op", "thing", "by"}, field)
    op = _enum(obj["op"], f"{field}.op", {"place", "state", "damage"})
    allowed = {"op", "thing", "by"} | ({"to", "under", "side"} if op == "place" else {"value"})
    _keys(obj, allowed, field)
    thing = _string(obj["thing"], f"{field}.thing", nonempty=True, limit=80)
    by = _string(obj["by"], f"{field}.by", nonempty=True, limit=80)
    if op == "place":
        if "to" not in obj:
            _refuse("missing_field", f"{field}.to")
        return Change(
            op,
            thing,
            by,
            _string(obj["to"], f"{field}.to", nonempty=True, limit=80),
            _bool(obj.get("under", False), f"{field}.under"),
            None,
            None if "side" not in obj else _string(obj["side"], f"{field}.side", nonempty=True, limit=80),
        )
    if "value" not in obj:
        _refuse("missing_field", f"{field}.value")
    value_text = _string(obj["value"], f"{field}.value", nonempty=True)
    if op == "damage" and value_text not in ALLOWED_DAMAGE_VALUES:
        _refuse("bad_value", f"{field}.value")
    return Change(op, thing, by, None, None, value_text)


def _commitment(value: Any, index: int) -> Commitment:
    field = f"commitments.{index}"
    obj = _object(value, field)
    _keys(obj, {"kind", "by", "to", "about", "text"}, field)
    _required(obj, {"kind", "by", "about", "text"}, field)
    kind = _enum(obj["kind"], f"{field}.kind", {"promise", "relationship"})
    by = _string(obj["by"], f"{field}.by", nonempty=True, limit=80)
    to = None if "to" not in obj or obj["to"] is None else _string(obj["to"], f"{field}.to", limit=80)
    about = tuple(
        _string(item, f"{field}.about.{i}", nonempty=True, limit=80)
        for i, item in enumerate(_list(obj["about"], f"{field}.about"))
    )
    if kind == "promise" and not about:
        _refuse("bad_value", f"{field}.about")
    return Commitment(kind, by, to, about, _string(obj["text"], f"{field}.text", nonempty=True, limit=300))


def parse_draft_reply(raw: str, *, opportunity_handles: Collection[str] = ()) -> DraftReply:
    obj = {key: value for key, value in _load(raw).items() if key not in ECHOED_REQUEST_KEYS}
    for key in tuple(obj):
        if key in REPLY_FIELDS:
            continue
        if key == "de" + "tour":
            _refuse("unknown_field", key)
        close = get_close_matches(key.lower(), REPLY_FIELDS, n=1, cutoff=0.6)
        if not close or close[0] in obj:
            del obj[key]
        else:
            _refuse("unknown_field", key)
    required = {"prose", "attempt", "clarify", "additions", "changes", "commitments", "discovery"}
    _keys(obj, required, "")
    _required(obj, required, "")
    clarify_items = _list(obj["clarify"], "clarify")
    clarify = tuple(_string(item, f"clarify.{i}", nonempty=True, limit=80) for i, item in enumerate(clarify_items))
    if len(clarify) == 1:
        clarify = ()
    additions = _list(obj["additions"], "additions")
    if len(additions) > 4:
        _refuse("too_many", "additions")
    changes = read_changes(obj["changes"])
    if len(changes) > 6:
        _refuse("too_many", "changes")
    commitments = _list(obj["commitments"], "commitments")
    if len(commitments) > 2:
        _refuse("too_many", "commitments")
    refs: set[str] = set()
    return DraftReply(
        _string(obj["prose"], "prose"),
        _attempt(obj["attempt"]),
        clarify,
        tuple(_addition(item, i, refs) for i, item in enumerate(additions)),
        tuple(_change(item, i) for i, item in enumerate(changes)),
        tuple(_commitment(item, i) for i, item in enumerate(commitments)),
        _discovery(obj["discovery"], opportunity_handles),
    )


def _discovery(value: Any, handles: Collection[str]) -> str | None:
    if value is None:
        return None
    value = _string(value, "discovery", nonempty=True, limit=80)
    if value not in handles:
        _refuse("unknown_handle", "discovery")
    return value


_REVIEW_BULLET = re.compile(r"^\s*[-*]\s+(?P<name>[^:]+):\s*(?P<value>.+?)\s*$")
_REVIEW_FIELDS = {"answers_command", "changes_match", "discovery_met", "conflicts"}


def _review_bullets(raw: str) -> dict[str, Any]:
    lines = raw.splitlines()
    field_indexes = []
    for index, line in enumerate(lines):
        match = _REVIEW_BULLET.fullmatch(line)
        if match is None:
            continue
        if _review_word(match.group("name")) in _REVIEW_FIELDS:
            field_indexes.append(index)
    first_field = field_indexes[0] if field_indexes else len(lines)
    intro = [line.strip() for line in lines[:first_field] if line.strip()]
    if len(intro) > 1 or (intro and not intro[0].endswith(":")):
        _refuse("bad_json")

    values: dict[str, str] = {}
    for line in lines[first_field:]:
        if not line.strip():
            continue
        match = _REVIEW_BULLET.fullmatch(line)
        if not match:
            if len(values) == len(_REVIEW_FIELDS) and not line.lstrip().startswith(("*", "-")):
                continue
            _refuse("bad_json")
        name = _review_word(match.group("name"))
        value = _review_word(match.group("value"))
        if name not in _REVIEW_FIELDS:
            _refuse("bad_json")
        if name in values:
            _refuse("bad_json")
        values[name] = value
    if any(name not in values for name in _REVIEW_FIELDS):
        _refuse("bad_json")
    answers = values["answers_command"].casefold()
    changes_match = values["changes_match"].casefold()
    discovery_met = values["discovery_met"].casefold()
    conflicts = values["conflicts"].casefold()
    if answers not in {"yes", "no"} or changes_match not in {"yes", "no"}:
        _refuse("bad_json")
    if discovery_met not in {"yes", "no", "uncertain", "null"}:
        _refuse("bad_json")
    if conflicts not in {"[]", "none"}:
        _refuse("bad_json")
    return {
        "answers_command": answers,
        "changes_match": changes_match,
        "discovery_met": None if discovery_met == "null" else discovery_met,
        "conflicts": [],
    }


def _review_word(value: str) -> str:
    value = value.strip()
    for wrapper in ("**", "`", '"'):
        if value.startswith(wrapper) and value.endswith(wrapper):
            return value[len(wrapper) : -len(wrapper)]
    return value


def parse_review_reply(raw: str, *, fact_handles: Collection[str] | None = ()) -> ReviewReply:
    obj = _review_bullets(raw) if "{" not in raw else _review_json(raw)
    required = {"answers_command", "changes_match", "discovery_met", "conflicts"}
    _keys(obj, required, "")
    _required(obj, required, "")
    answers = _yes_no(obj["answers_command"], "answers_command", {"yes", "no"})
    changes_match = _yes_no(obj["changes_match"], "changes_match", {"yes", "no"})
    discovery_met = (
        None
        if obj["discovery_met"] is None or obj["discovery_met"] == "null"
        else _yes_no(obj["discovery_met"], "discovery_met", {"yes", "no", "uncertain"})
    )
    conflicts_value = _list(obj["conflicts"], "conflicts")
    conflicts = []
    for i, value in enumerate(conflicts_value):
        field = f"conflicts.{i}"
        item = _object(value, field)
        _keys(item, {"caused_by", "draft_words", "fact", "fact_handle", "uncertain"}, field)
        _required(item, {"caused_by", "draft_words", "uncertain"}, field)
        if "fact" in item and "fact_handle" in item:
            _refuse("bad_value", f"{field}.fact")
        if "fact" not in item and "fact_handle" not in item:
            _refuse("missing_field", f"{field}.fact")
        caused_by = _enum(item["caused_by"], f"{field}.caused_by", {"command", "draft"})
        draft_words = _string(item["draft_words"], f"{field}.draft_words")
        fact_value = item.get("fact", item.get("fact_handle"))
        if fact_value is None or (isinstance(fact_value, str) and fact_value.casefold() in {"null", "none"}):
            fact = None
        else:
            fact = _string(fact_value, f"{field}.fact", nonempty=True, limit=80)
        if fact is not None and fact_handles is not None and fact not in fact_handles:
            _refuse("unknown_handle", f"{field}.fact")
        uncertain = item["uncertain"]
        if isinstance(uncertain, str) and uncertain in {"true", "false"}:
            uncertain = uncertain == "true"
        conflicts.append(Conflict(caused_by, draft_words, fact, _bool(uncertain, f"{field}.uncertain")))
    return ReviewReply(answers, changes_match, discovery_met, tuple(conflicts))
