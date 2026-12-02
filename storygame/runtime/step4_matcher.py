"""Free, deterministic proof-C harness for the authored reveal matcher."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[2]
STORY_ROOT = ROOT / "data/stories/continuity-initiative"

_SETUPS: dict[str, tuple[tuple[str, ...], str]] = {
    "radio": (("josephine_warning_known",), "SL-1A-H"),
    "research": (("josephine_warning_known", "patrol_in_house"), "SL-1A-C"),
    "files": (("memory_card_recovered", "josephine_warning_known"), "SL-1A-D"),
}


class MatcherNotCalled(Exception):
    """Raised when the command did not reach the semantic matcher exactly once."""


def prepare_c_state(setup: str) -> RuntimeState:
    """Build a reachable 1A state for one of the proof-C claims."""

    try:
        fact_ids, storylet_id = _SETUPS[setup]
    except KeyError as error:
        raise ValueError(f"unknown proof-C setup: {setup}") from error
    package = load_story_package(STORY_ROOT)
    state = state_from_snapshot(package, load_entry_snapshot(STORY_ROOT, "1A"), STORY_ROOT)
    for fact_id in fact_ids:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.active_event_ids.add(storylet_id)
    return state


def build_matcher_request(state: RuntimeState, command_text: str) -> dict[str, Any]:
    """Run the provider's real prompt-preparation path and capture its Jev call."""

    captured: list[tuple[object, object]] = []

    def recording_ask(ask_state: object, questions: object) -> dict[str, object]:
        captured.append((ask_state, questions))
        return {}

    provider = CloudflareTurnProvider(
        worker_url="http://127.0.0.1:9",
        token="",
        state=copy.deepcopy(state),
        semantic_ask=recording_ask,
    )
    provider.assemble_turn_prompt(command_text)
    if len(captured) != 1:
        raise MatcherNotCalled(f"semantic matcher called {len(captured)} times")
    ask_state, questions = captured[0]
    return {"state": ask_state, "questions": questions}


def matcher_verdict(answers: dict[str, Any], claim_id: str) -> bool:
    """Return Jev's positive verdict only for a numeric score strictly above .5."""

    answer = answers.get(claim_id)
    score = answer.get("noul") if isinstance(answer, dict) else None
    return isinstance(score, (int, float)) and not isinstance(score, bool) and score > 0.5


def _load_cases(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("cases file must contain an object")
    return value


def _dry_run(cases_path: Path, out_dir: Path) -> None:
    cases = _load_cases(cases_path)["c"]
    rows: list[dict[str, Any]] = []
    not_called: list[str] = []
    for case in cases["commands"]:
        state = prepare_c_state(case["setup"])
        for sample in range(1, cases["samples"] + 1):
            try:
                request = build_matcher_request(state, case["text"])
            except MatcherNotCalled:
                not_called.append(case["id"])
                continue
            rows.append(
                {
                    "case": case["id"],
                    "proof": "c",
                    "sample": sample,
                    "system": "jev",
                    "user": json.dumps(request, ensure_ascii=False, sort_keys=True),
                    "max_tokens": 1024,
                }
            )
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "payloads.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    (out_dir / "summary.json").write_text(
        json.dumps({"lines": len(rows), "requests": len(rows), "not_called": sorted(set(not_called))}, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--cases", type=Path, required=True)
    dry_run.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "dry-run":
        _dry_run(args.cases, args.out)


if __name__ == "__main__":
    main()
