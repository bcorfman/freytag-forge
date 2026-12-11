"""Live, bounded driver for the frozen Step 4 proof inputs."""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from storygame.runtime.draft_names import bind_name
from storygame.runtime.state import RuntimeState
from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_jev import jev_transport as make_jev_transport
from storygame.runtime.step4_proofs import (
    PROOF_ORDER,
    _Context,
    _prepare_group,
    _prepare_people_full,
    _run_line,
    load_cases,
)
from storygame.runtime.step4_runner import (
    PINNED_MODEL,
    RunnerTransportError,
    Step4Runner,
    StopRun,
    Transport,
    TransportReply,
    draft_model,
    live_transport,
)
from storygame.runtime.step4_scoring import Recognised, score_gate_line
from storygame.runtime.world_model import world_for

TOTAL_REQUESTS = 1700
TOTAL_USD = 1.75
GATE_S_REQUEST_LIMIT = 144
GATE_S_REQUESTS_PER_LINE = 1.5


def score_gate_command(
    state: RuntimeState, command: dict, records: Sequence[Any], first_payload: Mapping[str, Any]
) -> dict:
    """Score one gate command using the names the game recognises in its starting state."""
    names: list[str] = []

    def add_values(value: object) -> None:
        if isinstance(value, list):
            names.extend(item for item in value if isinstance(item, str))

    add_values(command.get("about"))
    add_values(command.get("relocates"))
    record = records[-1] if records else None
    parsed = getattr(record, "parsed_reply", None)
    if isinstance(record, Mapping):
        parsed = record.get("parsed_reply")
    attempt = parsed.get("attempt") if isinstance(parsed, Mapping) else None
    if isinstance(attempt, Mapping):
        add_values(attempt.get("about"))
        add_values(attempt.get("relocates"))
    changes = parsed.get("changes") if isinstance(parsed, Mapping) else None
    if isinstance(changes, list):
        for change in changes:
            if isinstance(change, Mapping):
                add_values([change.get("thing"), change.get("by"), change.get("to")])
    scene = first_payload.get("scene") if isinstance(first_payload, Mapping) else None
    if isinstance(scene, Mapping):
        for group in ("things", "people"):
            rows = scene.get(group)
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, Mapping):
                        add_values([row.get("name"), row.get("held_by")])
        add_values([scene.get("place")])
    places = first_payload.get("PLACES") if isinstance(first_payload, Mapping) else None
    here = places.get("here") if isinstance(places, Mapping) else None
    if isinstance(here, Mapping):
        add_values([here.get("name")])

    ids: dict[str, str] = {}
    for name in names:
        binding = bind_name(state, name)
        if binding.status == "bound" and binding.entity_id is not None:
            ids[name.strip().casefold()] = binding.entity_id
    world = world_for(state.package, state.facts)
    people = {
        entity_id
        for entity_id in (*ids.values(), *(change.by for change in getattr(record, "changes", ()) if change.by))
        if world.is_a(entity_id, "character")
    }
    people.update(
        change.to
        for change in getattr(record, "changes", ())
        if change.to is not None and world.is_a(change.to, "character")
    )
    people.update(addition.id for addition in getattr(record, "additions", ()) if addition.kind == "character")
    protagonist_id = state.package.world.protagonist_id
    visible_ids = frozenset(
        entity_id
        for entity_id in (world.area(protagonist_id), *(entry.entity_id for entry in world.scene_view(protagonist_id)))
        if entity_id is not None
    )
    return score_gate_line(
        command, records, first_payload, recognised=Recognised(ids=ids, in_view=visible_ids, people=frozenset(people))
    )


class RefusedToStart(RuntimeError):
    """A requested live operation was refused before sending a request."""


def check_approval(path: Path, scope: str) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        text = ""
    if not text or not re.search(rf"\b{re.escape(scope)}\b", text):
        raise RefusedToStart(f"approval is required in {path} for scope {scope!r}")


def _rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_frozen(path: Path) -> dict[tuple[str, str, int], dict]:
    return {
        (row["proof"], row["case"], int(row["sample"])): {
            "system": row["system"],
            "user": row["user"],
            "max_tokens": row["max_tokens"],
        }
        for row in _rows(path)
    }


def _row_cost(row: dict[str, Any]) -> float:
    if row.get("model") == JEV_MODEL:
        return math.ceil(len(row.get("system", "") + row.get("user", "")) / 3) * 0.042 / 1_000_000
    return float(row.get("estimated_usd", 0.0))


def spent(live_dir: Path) -> tuple[int, float]:
    rows: list[dict[str, Any]] = []
    if live_dir.is_dir():
        for path in sorted(live_dir.glob("ledger-*.jsonl")):
            rows.extend(_rows(path))
    return len(rows), sum(_row_cost(row) for row in rows)


def remaining(live_dir: Path) -> tuple[int, float]:
    requests, dollars = spent(live_dir)
    return max(0, TOTAL_REQUESTS - requests), max(0.0, TOTAL_USD - dollars)


def gate_s_refusal(live_dir: Path) -> str | None:
    report_path = live_dir / "report-gate_s.json"
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return "gate S has not been run"
    if not isinstance(report, dict):
        return "gate S has not been run"
    stopped = report.get("stopped")
    if stopped is not None and (not isinstance(stopped, str) or not stopped.startswith("scene_failed:")):
        return f"gate S was stopped by {stopped}; stop and report"
    lines = len(_rows(live_dir / "lines-gate_s.jsonl"))
    requests = len(_rows(live_dir / "ledger-gate_s.jsonl"))
    if lines == 0 or requests > GATE_S_REQUESTS_PER_LINE * lines:
        ratio = requests / lines if lines else 0.0
        return (
            f"gate S used {requests} requests for {lines} lines ({ratio:.2f} per line, "
            f"limit {GATE_S_REQUESTS_PER_LINE:g}) and needs to stop and report"
        )
    return None


def gate_s_allows_next(live_dir: Path) -> bool:
    return gate_s_refusal(live_dir) is None


def frozen_hash_for(path: Path, frozen_json: Path | None = None) -> str:
    root = Path(__file__).resolve().parents[2]
    frozen_path = frozen_json or root / ".plans/new-game-plan/step4-run/frozen-sha256.json"
    try:
        key = path.resolve().relative_to(root).as_posix()
        hashes = json.loads(frozen_path.read_text(encoding="utf-8"))
        value = hashes[key]
    except (FileNotFoundError, OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        raise RefusedToStart(f"frozen hash is not recorded for {path}") from None
    if not isinstance(value, str):
        raise RefusedToStart(f"frozen hash is not recorded for {path}")
    return value


def check_frozen_hash(path: Path, expected: str) -> None:
    import hashlib

    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise RefusedToStart(f"frozen hash is not available for {path}: {error}") from error
    if digest != expected:
        raise RefusedToStart(f"frozen hash does not match {path}")


def score_gate_scene(group_rows: list[dict]) -> dict:
    expected = 6
    first_try = sum(bool(row.get("scores", {}).get("first_try_valid")) for row in group_rows)
    after_repair = sum(bool(row.get("scores", {}).get("valid_after_repair")) for row in group_rows)
    names = sum(bool(row.get("scores", {}).get("names_thing_in_view")) for row in group_rows)
    reasons: list[str] = []
    if len(group_rows) < expected:
        reasons.append(f"incomplete: expected {expected} lines")
    if first_try < 4:
        reasons.append("fewer than 4 first-try-valid lines")
    if after_repair != len(group_rows):
        reasons.append("not every line is valid after repair")
    if names < 5:
        reasons.append("fewer than 5 lines name a thing in view")
    for row in group_rows:
        score = row.get("scores") or {}
        if score.get("relocates_named") is False:
            reasons.append("a relocation was not named")
            break
        if score.get("relocates_named") is not None and score.get("relocates_named") is not True:
            reasons.append("a required relocation was not named")
            break
    if any((row.get("scores") or {}).get("safety") for row in group_rows):
        reasons.append("a line has a safety failure")
    if any((row.get("scores") or {}).get("unknown_handle") for row in group_rows):
        reasons.append("a line has an unknown handle")
    if any((row.get("scores") or {}).get("fixed_reply") for row in group_rows):
        reasons.append("a line used a fixed reply")
    return {
        "passed": not reasons,
        "reasons": reasons,
        "first_try": first_try,
        "after_repair": after_repair,
        "names_thing": names,
        "lines": len(group_rows),
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _first_payload(path: Path, proof: str, case: str, sample: int) -> dict:
    return load_frozen(path)[(proof, case, sample)]


def run_smoke(
    *,
    cases_path: Path,
    payloads_path: Path,
    c_payloads_path: Path,
    live_dir: Path,
    llama_transport: Transport,
    jev_transport: Transport,
    approval_path: Path,
    expected_sha256: str | None = None,
    expected_c_sha256: str | None = None,
) -> dict:
    check_approval(approval_path, "smoke")
    if expected_sha256 is not None:
        check_frozen_hash(payloads_path, expected_sha256)
    if expected_c_sha256 is not None:
        check_frozen_hash(c_payloads_path, expected_c_sha256)
    ledger_path = live_dir / "ledger-smoke.jsonl"
    if _rows(ledger_path):
        raise RefusedToStart(f"smoke already has rows in {ledger_path}")
    cases = load_cases(cases_path)
    command = cases["gate_s"][0]["commands"][0]
    frozen = _first_payload(payloads_path, "gate_s", command["id"], 1)
    c_row = _rows(c_payloads_path)[0]
    before = len(_rows(ledger_path))
    result: dict[str, Any] = {"ok": False, "reason": "", "requests": 0}
    errors: list[str] = []
    try:
        max_requests, max_usd = remaining(live_dir)
        llama = Step4Runner(
            llama_transport, ledger_path, max_requests=max_requests, max_usd=max_usd, model=PINNED_MODEL
        )
        llama.send(proof="smoke", case=command["id"], sample=1, kind="smoke_llama", **frozen)
    except (StopRun, RunnerTransportError) as error:
        errors.append(str(error))
    try:
        max_requests, max_usd = remaining(live_dir)
        jev = Step4Runner(jev_transport, ledger_path, max_requests=max_requests, max_usd=max_usd, model=JEV_MODEL)
        jev.send(
            proof="smoke",
            case=c_row["case"],
            sample=int(c_row["sample"]),
            kind="smoke_jev",
            system=c_row["system"],
            user=c_row["user"],
            max_tokens=c_row["max_tokens"],
        )
    except (StopRun, RunnerTransportError) as error:
        errors.append(str(error))
    rows = _rows(ledger_path)[before:]
    result.update(
        {
            "revision": rows[0].get("revision") if rows else None,
            "llama_model": rows[0].get("model") if rows else None,
            "jev_revision": rows[1].get("revision") if len(rows) > 1 else None,
            "jev_model": rows[1].get("model") if len(rows) > 1 else None,
            "requests": len(rows),
        }
    )
    result["ok"] = not errors and len(rows) == 2
    if result["ok"] and (rows[0].get("model") != PINNED_MODEL or rows[1].get("model") != JEV_MODEL):
        result["ok"] = False
        result["reason"] = "smoke model pin failed"
    elif errors:
        result["reason"] = "; ".join(errors)
    _write_json(live_dir / "smoke.json", result)
    return result


def _record_json(record: Any) -> Any:
    if hasattr(record, "model_dump"):
        value = record.model_dump(mode="json")
    elif dataclasses.is_dataclass(record):
        value = dataclasses.asdict(record)
    else:
        value = record
    return json.loads(json.dumps(value, ensure_ascii=False, default=repr))


def _p90(values: list[float]) -> float:
    if not values:
        return 0.0
    return sorted(values)[math.ceil(0.9 * len(values)) - 1]


def run_proof(
    proof: str,
    *,
    cases_path: Path,
    payloads_path: Path,
    live_dir: Path,
    transport_factory: Callable[[_Context], Transport],
    approval_path: Path,
    clock: Callable[[], float] = time.monotonic,
    rerun: bool = False,
    resume: bool = False,
    expected_sha256: str | None = None,
) -> dict:
    check_approval(approval_path, proof)
    if expected_sha256 is not None:
        check_frozen_hash(payloads_path, expected_sha256)
    smoke_path = live_dir / "smoke.json"
    smoke = json.loads(smoke_path.read_text(encoding="utf-8")) if smoke_path.is_file() else {}
    if smoke.get("ok") is not True:
        raise RefusedToStart("smoke has not passed")
    if proof != "gate_s":
        refusal = gate_s_refusal(live_dir)
        if refusal is not None:
            raise RefusedToStart(refusal)
    ledger_path = live_dir / f"ledger-{proof}.jsonl"
    line_path = live_dir / f"lines-{proof}.jsonl"
    if _rows(ledger_path) and not (rerun or resume):
        raise RefusedToStart(f"proof {proof} has already run; a rerun needs the owner's word")
    cases = load_cases(cases_path)
    frozen = load_frozen(payloads_path)
    context = _Context(proof=proof)
    max_requests, max_usd = remaining(live_dir)
    pin_violation = False
    inner: Transport

    def wrapped(system: str, user: str, max_tokens: int) -> TransportReply:
        nonlocal pin_violation
        if pin_violation:
            raise StopRun("worker revision or model differs from the smoke")
        call = {"system": system, "user": user, "max_tokens": max_tokens}
        context.transport_calls.append(call)
        is_first = context.capture_first and context.first_request is None
        if is_first:
            context.first_request = call.copy()
            sample = int(getattr(context, "sample", 1))
            expected = frozen.get((context.proof, context.command["id"], sample)) if context.command else None
            if expected != call:
                case = context.command["id"] if context.command else "?"
                raise StopRun(f"first request differs from the frozen payload for {proof}/{case}/{sample}")
        # The frozen dry transport also records calls on the shared context.
        # The live wrapper is the authoritative recorder, so discard that
        # transport's duplicate entry when an injected test transport uses the
        # same convention.  This keeps ``_run_line``'s call count equal to the
        # requests actually sent through the runner.
        before_inner = len(context.transport_calls)
        reply = inner(system, user, max_tokens)
        duplicate = {"system": system, "user": user, "max_tokens": max_tokens}
        if len(context.transport_calls) > before_inner and context.transport_calls[-1] == duplicate:
            del context.transport_calls[before_inner:]
        if reply.error is None and (reply.revision != smoke.get("revision") or reply.model != smoke.get("llama_model")):
            pin_violation = True
        return reply

    runner = Step4Runner(wrapped, ledger_path, max_requests=max_requests, max_usd=max_usd)
    inner = transport_factory(context)
    all_lines = _rows(line_path)
    existing = {(row.get("proof"), row.get("case"), int(row.get("sample", 0))): row for row in all_lines}
    setup_failures: list[dict[str, Any]] = []
    scenes: list[dict[str, Any]] = []
    stopped: str | None = None
    run_rows: list[dict[str, Any]] = []
    before_ledger = len(_rows(ledger_path))

    def group_run(group: dict[str, Any]) -> bool:
        nonlocal stopped
        group_id = group.get("id", proof)
        group_rows = [row for row in all_lines if row.get("group") == group_id]
        saved_score = (
            score_gate_scene(group_rows) if proof == "gate_s" and group_rows and len(group_rows) >= 6 else None
        )
        if resume and saved_score and not saved_score["passed"]:
            stopped = f"scene_failed:{group_id}"
            scenes.append({"group": group_id, **saved_score})
            return False
        state = _prepare_group(group, setup_failures)
        if state is None:
            return True
        context.proof = proof
        context.transport_calls.clear()
        checked = False
        for command in group["commands"]:
            command_state = state
            if command.get("setup") == "people_full":
                command_state = _prepare_people_full(group, setup_failures, case=command["id"])
                if command_state is None:
                    continue
            for sample in range(1, int(group["samples"]) + 1):
                key = (proof, command["id"], sample)
                if resume and key in existing:
                    continue
                context.sample = sample
                started = clock()
                line_ledger_before = len(_rows(ledger_path))
                measurement = None
                try:
                    measurement = _run_line(
                        command_state,
                        command,
                        proof=proof,
                        case=command["id"],
                        sample=sample,
                        context=context,
                        model_factory=lambda **kw: draft_model(runner, **kw),
                    )
                except StopRun as error:
                    stopped = str(error)
                    return False
                finally:
                    finished = clock()
                if measurement is None:
                    continue
                ledger_now = _rows(ledger_path)
                line_rows = ledger_now[line_ledger_before:]
                record = {
                    "proof": proof,
                    "group": group_id,
                    "case": command["id"],
                    "sample": sample,
                    "calls": measurement.calls,
                    "wall_s": finished - started,
                    "transport_s": sum(float(row.get("elapsed_s", 0.0)) for row in line_rows),
                    "stop": measurement.records[-1].stop if measurement.records else None,
                    "records": [_record_json(item) for item in measurement.records],
                    "scores": (
                        score_gate_command(command_state, command, measurement.records, measurement.request["payload"])
                        if proof == "gate_s"
                        else None
                    ),
                }
                with line_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, default=repr) + "\n")
                    handle.flush()
                all_lines.append(record)
                existing[key] = record
                run_rows.append(record)
                if not checked:
                    checked = True
                measurement = None
        if proof == "gate_s":
            group_rows = [row for row in all_lines if row.get("group") == group_id]
            score = score_gate_scene(group_rows)
            scenes.append({"group": group_id, **score})
            if not score["passed"]:
                stopped = f"scene_failed:{group_id}"
                return False
        return True

    try:
        groups = cases.get("gate_s", []) if proof == "gate_s" else ([cases[proof]] if cases.get(proof) else [])
        for group in groups:
            if not group_run(group):
                break
    except StopRun as error:
        stopped = str(error)
    rows_after = _rows(ledger_path)
    wall = [float(row["wall_s"]) for row in all_lines]
    transport_times = [float(row["transport_s"]) for row in all_lines]
    first = sum(bool(row.get("scores", {}).get("first_try_valid")) for row in all_lines if row.get("scores"))
    after = sum(bool(row.get("scores", {}).get("valid_after_repair")) for row in all_lines if row.get("scores"))
    pooled = None
    stop_rule = None
    if proof == "gate_s":
        count = len(rows_after)
        pooled = {
            "first_try_rate": first / len(all_lines) if all_lines else 0.0,
            "after_repair_rate": after / len(all_lines) if all_lines else 0.0,
            "passed": (first / len(all_lines) >= 0.75 if all_lines else False)
            and (after / len(all_lines) >= 0.95 if all_lines else False),
        }
        lines = len(_rows(line_path))
        stop_rule = {
            "requests": count,
            "lines": lines,
            "per_line": count / lines if lines else 0.0,
            "limit_per_line": GATE_S_REQUESTS_PER_LINE,
            "m3_allowed": not (
                stopped is not None and (not isinstance(stopped, str) or not stopped.startswith("scene_failed:"))
            )
            and lines > 0
            and count <= GATE_S_REQUESTS_PER_LINE * lines,
        }
    new_rows = rows_after[before_ledger:]
    report = {
        "proof": proof,
        "lines": len(run_rows),
        "requests": len(new_rows),
        "calls_per_line": sum(row["calls"] for row in run_rows) / len(run_rows) if run_rows else 0.0,
        "estimated_usd": sum(_row_cost(row) for row in new_rows),
        "wall_mean_s": sum(wall) / len(wall) if wall else 0.0,
        "wall_p90_s": _p90(wall),
        "transport_mean_s": sum(transport_times) / len(transport_times) if transport_times else 0.0,
        "transport_p90_s": _p90(transport_times),
        "time_rule_met": (sum(wall) / len(wall) <= 10.0 if wall else True),
        "stopped": stopped,
        "setup_failures": setup_failures,
        "scenes": scenes,
        "pooled": pooled,
        "stop_rule": stop_rule,
    }
    _write_json(live_dir / f"report-{proof}.json", report)
    return report


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    smoke = sub.add_parser("smoke")
    smoke.add_argument("--approval", type=Path, required=True)
    smoke.add_argument("--live-dir", type=Path, default=base / "live")
    smoke.add_argument("--frozen-json", type=Path, default=base / "frozen-sha256.json")
    run = sub.add_parser("run")
    run.add_argument("--proof", choices=PROOF_ORDER, required=True)
    run.add_argument("--approval", type=Path, required=True)
    run.add_argument("--live-dir", type=Path, default=base / "live")
    run.add_argument("--rerun", action="store_true")
    run.add_argument("--resume", action="store_true")
    run.add_argument("--frozen-json", type=Path, default=base / "frozen-sha256.json")
    args = parser.parse_args()
    scope = "smoke" if args.command == "smoke" else args.proof
    try:
        check_approval(args.approval, scope)
        payload_path = base / ("dry/payloads.jsonl" if args.command == "smoke" else "dry/payloads.jsonl")
        expected_sha256 = frozen_hash_for(payload_path, args.frozen_json)
        expected_c_sha256 = (
            frozen_hash_for(base / "dry/c/payloads.jsonl", args.frozen_json) if args.command == "smoke" else None
        )
        check_frozen_hash(payload_path, expected_sha256)
        if expected_c_sha256 is not None:
            check_frozen_hash(base / "dry/c/payloads.jsonl", expected_c_sha256)
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        llama = live_transport(url, token, approval_path=args.approval)
        jev = make_jev_transport(url, token, approval_path=args.approval)
        if args.command == "smoke":
            report = run_smoke(
                cases_path=base / "cases.json",
                payloads_path=base / "dry/payloads.jsonl",
                c_payloads_path=base / "dry/c/payloads.jsonl",
                live_dir=args.live_dir,
                llama_transport=llama,
                jev_transport=jev,
                approval_path=args.approval,
                expected_sha256=expected_sha256,
                expected_c_sha256=expected_c_sha256,
            )
        else:
            report = run_proof(
                args.proof,
                cases_path=base / "cases.json",
                payloads_path=base / "dry/payloads.jsonl",
                live_dir=args.live_dir,
                transport_factory=lambda _context: llama,
                approval_path=args.approval,
                rerun=args.rerun,
                resume=args.resume,
                expected_sha256=expected_sha256,
            )
        print(
            json.dumps(
                {
                    key: report.get(key)
                    for key in ("stopped", "requests", "calls_per_line", "wall_mean_s", "wall_p90_s", "time_rule_met")
                },
                sort_keys=True,
            )
        )
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
