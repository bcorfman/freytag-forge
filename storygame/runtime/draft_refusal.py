"""Last-resort refusal lines, chosen by the kind of action the player tried.

Every line starts the action and stops before it takes effect, so it never says a thing is absent, never implies
partial success, and never changes the world. The engine owns the wording; it names the protagonist and one visible
thing only through the slots.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_LEADING = ("please", "i", "try to", "let me", "let's", "lets", "i try to", "i want to", "i will", "ill")

_VERBS = {
    "look": (
        "look",
        "search",
        "examine",
        "inspect",
        "feel",
        "check",
        "read",
        "study",
        "peek",
        "scan",
        "watch",
        "listen",
        "sniff",
        "reach",
        "probe",
        "run",
        "survey",
    ),
    "take": (
        "take",
        "grab",
        "pick",
        "carry",
        "pocket",
        "move",
        "give",
        "hand",
        "steal",
        "lift",
        "pull",
        "push",
        "drop",
        "put",
        "place",
        "hang",
        "bring",
        "fetch",
        "get",
        "retrieve",
        "hold",
    ),
    "use": (
        "use",
        "open",
        "close",
        "turn",
        "operate",
        "plug",
        "unlock",
        "press",
        "switch",
        "start",
        "activate",
        "insert",
        "connect",
        "power",
        "restore",
        "hit",
        "flip",
        "lock",
        "shut",
        "fix",
        "repair",
        "load",
    ),
    "force": ("force", "break", "smash", "kick", "pry", "bash", "ram", "shove", "slam", "wreck", "destroy", "cut"),
    "talk": ("talk", "ask", "tell", "say", "call", "shout", "speak", "yell", "whisper", "question", "greet", "warn"),
    "go": (
        "go",
        "walk",
        "climb",
        "enter",
        "leave",
        "follow",
        "hide",
        "head",
        "step",
        "cross",
        "descend",
        "ascend",
        "exit",
        "approach",
        "sneak",
        "crawl",
        "jump",
        "return",
        "board",
    ),
}
# "run" starts a movement when it is the first word; "run my hand" is a search. Words are checked in this order.
_FIRST_WORD_OVERRIDES = {"run": "go", "hit": "force", "push": "force", "shove": "force"}


@dataclass(frozen=True)
class RefusalLines:
    with_thing: tuple[str, ...]
    without_thing: str


REFUSAL_LINES: dict[str, RefusalLines] = {
    "look": RefusalLines(
        (
            "{name} starts to look closer, and {thing} pulls the eye back.",
            "{name} leans in for a better look, then glances at {thing} instead.",
        ),
        "{name} starts to look closer, then stops to listen.",
    ),
    "take": RefusalLines(
        (
            "{name} reaches out, then stops short. {Thing} is still in view.",
            "{name} thinks better of grabbing it yet and looks at {thing}.",
        ),
        "{name} reaches out, then stops short.",
    ),
    "use": RefusalLines(
        (
            "{name} starts to work at it, then pauses to think it through. {Thing} is right there.",
            "{name} weighs how to go about it, eyes on {thing}.",
        ),
        "{name} weighs how to go about it.",
    ),
    "force": RefusalLines(
        (
            "{name} braces to force it, then holds back. {Thing} is still in view.",
            "{name} sizes up the effort, and a glance at {thing} says to wait.",
        ),
        "{name} braces, then holds back.",
    ),
    "talk": RefusalLines(
        (
            "{name} starts to speak, then lets the words wait. {Thing} is still in view.",
            "The words do not come yet. {name} looks at {thing}.",
        ),
        "{name} starts to speak, then lets the words wait.",
    ),
    "go": RefusalLines(
        (
            "{name} starts that way, then turns back toward {thing}.",
            "{name} holds still a moment longer. {Thing} is still here.",
        ),
        "{name} starts that way, then holds still.",
    ),
    "generic": RefusalLines(
        (
            "{name} hesitates. {Thing} is still in view.",
            "{name} pauses, and {thing} holds the moment.",
        ),
        "{name} hesitates, and the moment passes.",
    ),
}

# Take and force lines read as menacing next to a person, so they use the line with no thing.
PERSON_UNSAFE = frozenset({"take", "force"})


def verb_class(command: str | None) -> str:
    """Return the refusal class for a command's first verb; anything unknown is generic."""
    words = re.findall(r"[a-z']+", (command or "").casefold().replace("\u2019", "'"))
    while words:
        for lead in sorted(_LEADING, key=lambda item: -len(item.split())):
            size = len(lead.split())
            if " ".join(words[:size]) == lead and len(words) > size:
                words = words[size:]
                break
        else:
            break
    if not words:
        return "generic"
    first = words[0]
    if first in _FIRST_WORD_OVERRIDES:
        return _FIRST_WORD_OVERRIDES[first]
    for name, verbs in _VERBS.items():
        if first in verbs:
            return name
    return "generic"


def refusal_line(name: str, command: str | None, thing: str | None, *, turn: int, thing_is_person: bool = False) -> str:
    """Render the class line for ``command``, rotating by ``turn`` so a repeat refusal reads differently."""
    verb = verb_class(command)
    lines = REFUSAL_LINES[verb]
    if thing is None or (thing_is_person and verb in PERSON_UNSAFE):
        return lines.without_thing.format(name=name)
    template = lines.with_thing[turn % len(lines.with_thing)]
    return template.format(name=name, thing=thing, Thing=thing[:1].upper() + thing[1:])


def names_a_thing(text: str, name: str) -> bool:
    """Return True when ``text`` is a refusal line built with the visible-thing slot."""
    for lines in REFUSAL_LINES.values():
        for template in lines.with_thing:
            pattern = re.escape(template).replace(r"\{name\}", re.escape(name))
            pattern = pattern.replace(r"\{thing\}", ".+").replace(r"\{Thing\}", ".+")
            if re.fullmatch(pattern, text):
                return True
    return False
