"""The reply check only decides discoveries and never loses a command; the drawer clue waits to be looked for."""

import json
from pathlib import Path

import yaml

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)


def turn(command, *, claim, verdict):
    state = RuntimeState.bootstrap(PACKAGE)
    seen = []

    def model(request):
        seen.append(request)
        if request.kind == "review":
            return json.dumps(
                {
                    "discovery_met": verdict,
                    "answers_command": "no",
                    "changes_match": "no",
                    "conflicts": [{"caused_by": "command", "draft_words": "x", "fact_handle": None, "uncertain": False}],
                }
            )
        discovery = None
        if claim:
            discovery = next(iter(request.handles.keys() & {"o1", "o2", "o3", "o4", "o5", "o6"}), None)
            discovery = min(h for h in request.handles if h.startswith("o"))
        return json.dumps(
            {
                "prose": "Kristin tries.",
                "attempt": {"about": [], "relocates": []},
                "clarify": [],
                "additions": [],
                "changes": [],
                "commitments": [],
                "discovery": discovery,
            }
        )

    result = run_draft_line(state, command, model)
    return result, seen


failures = []


def check(label, ok, detail=""):
    print("ok  " if ok else "FAIL", label, "" if ok else str(detail)[:150])
    if not ok:
        failures.append(label)


result, seen = turn("Wait.", claim=False, verdict="null")
check("no discovery claimed: no review call", [r.kind for r in seen] == ["draft"], [r.kind for r in seen])
for verdict in ("yes", "no", "uncertain"):
    result, seen = turn("Look around the kitchen.", claim=True, verdict=verdict)
    record = result.records[-1]
    check(f"verdict {verdict}: the command is not lost", record.outcome == "committed", record.refusals)
    check(f"verdict {verdict}: one draft and one review", [r.kind for r in seen] == ["draft", "review"], seen[1:])
    check(f"verdict {verdict}: the review gets no story facts", "facts" not in seen[-1].payload, list(seen[-1].payload))

scene = yaml.safe_load((ROOT / "source/scenes/1A.yaml").read_text())
entry = scene["entry"]
check("the opening mentions the drawer", "drawer" in entry, entry[-300:])
check("the opening shows no initials", "KMS" not in entry)
claims = [
    variant
    for reveal in scene["reveals"]
    for variant in (reveal.get("variants", {}) or {}).values()
    if isinstance(variant, dict) and "text" in variant
]
texts = [str(r["text"]) for r in claims]
check(
    "looking over the workstation notices a mark, without the letters",
    any("scratched" in t and "KMS" not in t and "mug" in t for t in texts),
)
check("looking at the drawer shows the letters", any("scratched" in t and "KMS" in t for t in texts))
assert not failures, failures
