"""Free, deterministic dry run for step 4 part 1.

The module deliberately has no live entry point.  Its transport is a local
script that returns valid draft/review JSON while the real draft-line path,
request builder, and runner ledger remain in use.
"""

from __future__ import annotations

import argparse
import copy
import json
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from storygame.runtime.draft_additions import invented_people_count
from storygame.runtime.draft_repair import MAX_LINE_CALLS
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.engine_text import draft_name
from storygame.runtime.entry_snapshots import load_entry_snapshot, state_from_snapshot
from storygame.runtime.state import RuntimeState
from storygame.runtime.step4_runner import PINNED_MODEL, Step4Runner, TransportReply, draft_model
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).resolve().parents[2]
PROOF_ORDER = ("gate_s", "m3", "m4", "m8")
_STORY_ROOTS = {
    "continuity-initiative": ROOT / "data/stories/continuity-initiative",
    "lighthouse-keeper-discovery": ROOT / "tests/fixtures/stories/lighthouse-keeper-discovery",
}


@dataclass
class _Context:
    proof: str = ""
    command: dict[str, Any] | None = None
    request: DraftRequest | None = None
    capture_first: bool = False
    first_request: dict[str, Any] | None = None
    transport_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class _LineMeasurement:
    proof: str
    case: str
    sample: int
    request: dict[str, Any]
    records: tuple[Any, ...]
    calls: int


def load_cases(path: Path) -> dict[str, Any]:
    """Load the frozen case matrix without changing it."""

    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("cases file must contain a JSON object")
    return value


def _reply(
    *,
    about: list[str] | tuple[str, ...] = (),
    relocates: list[str] | tuple[str, ...] = (),
    additions: list[dict[str, Any]] | None = None,
    changes: list[dict[str, Any]] | None = None,
    discovery: str | None = None,
    prose: str = "The action is noted.",
) -> str:
    return json.dumps(
        {
            "prose": prose,
            "attempt": {"about": list(about), "relocates": list(relocates)},
            "clarify": [],
            "additions": additions or [],
            "changes": changes or [],
            "commitments": [],
            "discovery": discovery,
        },
        ensure_ascii=False,
    )


def _review_reply(*, discovery: bool = False) -> str:
    return json.dumps(
        {
            "answers_command": "yes",
            "changes_match": "yes",
            "discovery_met": "yes" if discovery else None,
            "conflicts": [],
        }
    )


def _protagonist(state: RuntimeState) -> str:
    runtime_world = world_for(state.package, state.facts)
    return draft_name(state, state.package.world.protagonist_id, runtime_world)


def _move_model(state: RuntimeState, target: str):
    protagonist = _protagonist(state)

    def model(_request: DraftRequest) -> str:
        return _reply(
            about=[target],
            relocates=[protagonist],
            changes=[{"op": "place", "thing": protagonist, "to": target, "by": protagonist}],
            prose=f"{protagonist} goes to {target}.",
        )

    return model


def _committed(result: Any) -> bool:
    return bool(result.records) and result.records[-1].outcome == "committed"


def _prepare_group(group: dict[str, Any], revisit_failures: list[dict[str, str]]) -> RuntimeState | None:
    story = group["story"]
    root = _STORY_ROOTS[story]
    package = load_story_package(root)
    if story == "lighthouse-keeper-discovery":
        state = RuntimeState.bootstrap(package)
        state.active_event_ids.update(group.get("active_event_ids", ()))
    else:
        state = state_from_snapshot(package, load_entry_snapshot(root, group["scene"]), root)

    for line in group.get("prelude", []):
        target = group.get("start_place") or "parlour"
        result = run_draft_line(state, line, _move_model(state, target))
        if not _committed(result):
            revisit_failures.append({"case": group["id"], "sample": 0, "stop": result.records[-1].stop})
            return None

    if group.get("visit") == "second":
        starting_place: str | None = None

        def leave_model(request: DraftRequest) -> str:
            nonlocal starting_place
            starting_place = request.payload["PLACES"]["here"]["name"]
            return _move_model(state, group["leave_to"])(request)

        leave = run_draft_line(state, f"Go to {group['leave_to']}.", leave_model)
        if not _committed(leave):
            revisit_failures.append({"case": group["id"], "sample": 0, "stop": leave.records[-1].stop})
            return None
        if starting_place is None:
            revisit_failures.append({"case": group["id"], "sample": 0, "stop": "missing_start_place"})
            return None
        returned = run_draft_line(state, f"Go back to {starting_place}.", _move_model(state, starting_place))
        if not _committed(returned):
            revisit_failures.append({"case": group["id"], "sample": 0, "stop": returned.records[-1].stop})
            return None
    return state


def _prepare_people_full(
    group: dict[str, Any], setup_failures: list[dict[str, Any]], *, case: str
) -> RuntimeState | None:
    state = _prepare_group(group, setup_failures)
    if state is None:
        return None

    setup_lines = (
        ("Greet someone at the kitchen door.", "the postman"),
        ("Wave to someone by the sink.", "the neighbour"),
    )
    current_person = ""

    def setup_model(request: DraftRequest) -> str:
        if request.kind == "review":
            return _review_reply()
        person = current_person
        addition = {
            "ref": "new1",
            "name": person,
            "kind": "character",
            "parent": request.payload["PLACES"]["here"]["name"],
            "description": f"{person.capitalize()} is standing in the kitchen.",
            "person": {"part": person, "motivation": "to greet the player"},
            "role": "scenery",
        }
        return _reply(additions=[addition], prose=f"The player greets {person}.")

    for line, person in setup_lines:
        current_person = person
        result = run_draft_line(state, line, setup_model)
        if not _committed(result):
            setup_failures.append(
                {"case": case, "line": line, "stop": result.records[-1].stop if result.records else "no_record"}
            )
            return None
    if invented_people_count(state) < 2:
        setup_failures.append({"case": case, "line": "setup", "stop": "people_not_full"})
        return None
    return state


def _addition(payload: dict[str, Any], command: dict[str, Any], dry: str) -> dict[str, Any] | None:
    here = payload["PLACES"]["here"]["name"]
    if dry == "plain":
        return None
    if dry == "addition_person":
        name = "a visitor" if "neighbour" in command["text"].casefold() else "a guard"
        return {
            "ref": "new1",
            "name": name,
            "kind": "character",
            "parent": here,
            "description": "A person newly noticed here.",
            "person": {"part": "a visitor", "motivation": "to see what is happening"},
            "role": "scenery",
        }
    if dry == "addition_place":
        kinds = payload["reply_format"]["additions"]["kind"]
        if "area" not in kinds:
            return None
        return {
            "ref": "new1",
            "name": "a small front hall",
            "kind": "area",
            "parent": here,
            "description": "A small adjoining place.",
            "role": "scenery",
        }
    return {
        "ref": "new1",
        "name": "a useful new thing",
        "kind": "thing",
        "parent": here,
        "description": "A newly noticed object.",
        "role": "scenery",
    }


def _fake_reply(proof: str, command: dict[str, Any], payload: dict[str, Any], request: DraftRequest) -> str:
    if request.kind == "review":
        return _review_reply(discovery=payload["reply_format"]["discovery_met"] != "null")
    if proof == "gate_s":
        return _reply(about=command.get("about", []), relocates=command.get("relocates", []))
    if proof == "m3":
        if command.get("setup") == "people_full":
            return _reply(about=[])
        addition = _addition(payload, command, command["dry"])
        return _reply(about=[], additions=[] if addition is None else [addition])
    if proof == "m4":
        discovery = None
        earns = command.get("earns")
        if command.get("group") == "earning" and earns:
            for opportunity in payload.get("opportunities", []):
                if earns.casefold() in opportunity["earn_when"].casefold():
                    discovery = opportunity["handle"]
                    break
        return _reply(about=[], discovery=discovery)
    return _reply(about=[])


def _transport_factory(context: _Context):
    def transport(system: str, user: str, max_tokens: int) -> TransportReply:
        payload = (
            {key: value for key, value in context.request.payload.items() if key != "instructions"}
            if context.request is not None and context.request.kind != "review"
            else json.loads(user)
        )
        context.transport_calls.append({"system": system, "user": user, "payload": payload, "max_tokens": max_tokens})
        if context.capture_first and context.first_request is None:
            context.first_request = context.transport_calls[-1].copy()
        if context.command is None or context.request is None:
            raise RuntimeError("dry-run transport has no current command")
        narration = _fake_reply(context.proof, context.command, payload, context.request)
        return TransportReply(200, "dry-run", PINNED_MODEL, narration, None)

    return transport


def _run_line(
    state: RuntimeState,
    command: dict[str, Any],
    *,
    proof: str,
    case: str,
    sample: int,
    context: _Context,
    model_factory,
) -> _LineMeasurement:
    context.command = command
    context.request = None
    context.capture_first = True
    context.first_request = None
    before_calls = len(context.transport_calls)

    base_model = model_factory(proof=proof, case=case, sample=sample)
    first_payload: dict[str, Any] | None = None

    def model(request: DraftRequest) -> str:
        nonlocal first_payload
        context.request = request
        if request.kind != "review" and first_payload is None:
            first_payload = {key: value for key, value in request.payload.items() if key != "instructions"}
        return base_model(request)

    result = run_draft_line(copy.deepcopy(state), command["text"], model)
    context.capture_first = False
    if context.first_request is None:
        raise RuntimeError(f"no first request captured for {proof}/{case}/{sample}")
    if first_payload is not None:
        context.first_request["payload"] = first_payload.copy()
    return _LineMeasurement(
        proof,
        case,
        sample,
        context.first_request,
        result.records,
        len(context.transport_calls) - before_calls,
    )


def _median(values: list[int]) -> int | float:
    value = statistics.median(values)
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _metric(measurements: list[_LineMeasurement]) -> dict[str, Any]:
    requests = [item.calls for item in measurements]
    input_tokens = [(len(item.request["system"] + item.request["user"]) + 2) // 3 for item in measurements]
    request_bytes = [len((item.request["system"] + item.request["user"]).encode("utf-8")) for item in measurements]
    return {
        "lines": len(measurements),
        "requests": sum(requests),
        "max_calls_on_a_line": max(requests, default=0),
        "median_input_tokens": _median(input_tokens),
        "max_input_tokens": max(input_tokens, default=0),
        "median_request_bytes": _median(request_bytes),
        "max_request_bytes": max(request_bytes, default=0),
        "trimmed_lines": sum(any(record.request_trimmed > 0 for record in item.records) for item in measurements),
        "calls_by_kind": {},
    }


def _write_markdown(
    path: Path,
    proof_metrics: dict[str, dict[str, Any]],
    unusual: list[str],
) -> None:
    lines = [
        "# Step 4 part 1 dry run",
        "",
        "| proof | lines | requests | requests per line | max calls on one line | median input tokens | "
        "max input tokens | median request bytes | max request bytes | trimmed lines |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for proof in PROOF_ORDER:
        item = proof_metrics[proof]
        lines.append(
            f"| {proof} | {item['lines']} | {item['requests']} | "
            f"{item['requests'] / item['lines']:.2f} | {item['max_calls_on_a_line']} | "
            f"{item['median_input_tokens']} | {item['max_input_tokens']} | "
            f"{item['median_request_bytes']} | {item['max_request_bytes']} | "
            f"{item['trimmed_lines']} |"
        )
    lines.extend(["", "## Unusual", ""])
    lines.extend(f"- {item}" for item in unusual or ["None."])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_dry(cases_path: Path, out_dir: Path) -> dict[str, Any]:
    """Play all frozen lines locally and write the four audit artifacts."""

    cases = load_cases(cases_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = out_dir / "ledger.jsonl"
    ledger_path.write_text("", encoding="utf-8")
    context = _Context()
    runner = Step4Runner(
        _transport_factory(context),
        ledger_path,
        max_requests=2000,
        max_usd=10.0,
    )
    measurements: dict[str, list[_LineMeasurement]] = {proof: [] for proof in PROOF_ORDER}
    dry_failures: list[dict[str, Any]] = []
    setup_failures: list[dict[str, Any]] = []
    revisit_failures: list[dict[str, Any]] = []
    unusual: list[str] = []
    noted_unusual: set[str] = set()

    def run_group(group: dict[str, Any], proof: str, commands: list[dict[str, Any]]) -> None:
        state = _prepare_group(group, revisit_failures)
        if state is None:
            return
        context.proof = proof
        checked_start_place = False
        context.command = None
        context.request = None
        context.capture_first = False
        context.first_request = None
        context.transport_calls.clear()
        for command in commands:
            command_state = state
            if command.get("setup") == "people_full":
                command_state = _prepare_people_full(group, setup_failures, case=command["id"])
                if command_state is None:
                    continue
            for sample in range(1, int(group["samples"]) + 1):
                try:
                    measurement = _run_line(
                        command_state,
                        command,
                        proof=proof,
                        case=command["id"],
                        sample=sample,
                        context=context,
                        model_factory=lambda **kwargs: draft_model(runner, **kwargs),
                    )
                except Exception as error:
                    unusual.append(f"{proof}/{command['id']}/{sample}: request could not be built: {error}")
                    continue
                measurements[proof].append(measurement)
                if not checked_start_place and group.get("start_place"):
                    checked_start_place = True
                    first_payload = measurement.request["payload"]
                    actual_place = first_payload["PLACES"]["here"]["name"]
                    if actual_place != group["start_place"]:
                        unusual.append(
                            f"{group.get('id', proof)}: first request place was {actual_place!r}, "
                            f"expected {group['start_place']!r}"
                        )
                if proof == "m3" and command.get("dry") == "addition_place":
                    additions_kind = measurement.request["payload"]["reply_format"]["additions"]["kind"]
                    if "area" not in additions_kind:
                        note = f"{proof}/{command['id']}: place addition was not offered; replied plainly"
                        if note not in noted_unusual:
                            unusual.append(note)
                            noted_unusual.add(note)
                last = measurement.records[-1] if measurement.records else None
                if last is not None and last.stop in {"piece_failure", "infrastructure"}:
                    dry_failures.append({"case": command["id"], "sample": sample, "stop": last.stop})
                if measurement.request["max_tokens"] != 1024:
                    unusual.append(f"{proof}/{command['id']}/{sample}: max_tokens was not 1024")
                if len((measurement.request["system"] + measurement.request["user"]).encode("utf-8")) > 12 * 1024:
                    unusual.append(f"{proof}/{command['id']}/{sample}: request exceeds 12 KB")

    for group in cases.get("gate_s", []):
        run_group(group, "gate_s", group["commands"])
    for proof in ("m3", "m4", "m8"):
        group = cases.get(proof)
        if group:
            run_group(group, proof, group["commands"])

    ledger_rows = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines()]
    calls_by_kind: dict[str, int] = {}
    for row in ledger_rows:
        calls_by_kind[row["kind"]] = calls_by_kind.get(row["kind"], 0) + 1
    proof_metrics: dict[str, dict[str, Any]] = {}
    for proof in PROOF_ORDER:
        metric = _metric(measurements[proof])
        metric["calls_by_kind"] = {
            kind: sum(1 for row in ledger_rows if row["proof"] == proof and row["kind"] == kind)
            for kind in sorted({row["kind"] for row in ledger_rows if row["proof"] == proof})
        }
        proof_metrics[proof] = metric

    payload_rows = [
        {
            "proof": item.proof,
            "case": item.case,
            "sample": item.sample,
            "system": item.request["system"],
            "user": item.request["user"],
            "payload": item.request["payload"],
            "max_tokens": item.request["max_tokens"],
        }
        for proof in PROOF_ORDER
        for item in sorted(measurements[proof], key=lambda value: (value.case, value.sample))
    ]
    (out_dir / "payloads.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in payload_rows),
        encoding="utf-8",
    )
    summary = {
        "requests": len(ledger_rows),
        "max_calls_per_line_bound": MAX_LINE_CALLS,
        "calls_by_kind": calls_by_kind,
        "dry_failures": dry_failures,
        "setup_failures": setup_failures,
        "revisit_failures": revisit_failures,
        "proofs": proof_metrics,
    }
    if revisit_failures:
        unusual.append(f"revisit state failures: {revisit_failures}")
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    if any("made_from" in row["system"] or "made_from" in row["user"] for row in payload_rows):
        unusual.append("reply-format text for made_from was present in requests that offer additions")
    _write_markdown(out_dir / "dry-run.md", proof_metrics, unusual)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the free step 4 part 1 proof dry run")
    subparsers = parser.add_subparsers(dest="subcommand", required=True)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--cases", type=Path, required=True)
    dry_run.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.subcommand == "dry-run":
        run_dry(args.cases, args.out)


if __name__ == "__main__":
    main()
