"""Bounded live driver for the frozen M6 and M7 cue proofs."""

from __future__ import annotations

import argparse
import copy
import dataclasses
import json
import os
import time
from collections.abc import Callable, Collection
from pathlib import Path
from typing import Any

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.step4_cues import _prepare, _raw_reply, line_settings
from storygame.runtime.step4_live import (
    PINNED_MODEL,
    RefusedToStart,
    StopRun,
    Transport,
    TransportReply,
    _p90,
    _record_json,
    _row_cost,
    _rows,
    check_approval,
    check_frozen_hash,
    frozen_hash_for,
    gate_s_refusal,
    load_frozen,
    remaining,
)
from storygame.runtime.step4_runner import Step4Runner, draft_model, live_transport


@dataclasses.dataclass
class CueContext:
    proof: str
    group: dict[str, Any] | None = None
    command: dict[str, Any] | None = None
    sample: int = 0
    request: DraftRequest | None = None
    transport_calls: list[dict[str, Any]] = dataclasses.field(default_factory=list)
    capture_first: bool = False
    first_request: dict[str, Any] | None = None
    no_draft_request: bool = False


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _line_model(
    group: dict[str, Any],
    context: CueContext,
    runner: Step4Runner,
) -> Callable[[DraftRequest], str]:
    scripted = group.get("scripted_first") if group.get("cue") == "near_miss" else None
    base_model = draft_model(runner, proof=context.proof, case=group["id"], sample=context.sample)

    def model(request: DraftRequest) -> str:
        nonlocal scripted
        context.request = request
        if scripted is not None:
            value = scripted
            scripted = None
            return _raw_reply(value, request)
        return base_model(request)

    return model


def _run_line(
    state: Any,
    group: dict[str, Any],
    command: dict[str, Any],
    sample: int,
    context: CueContext,
    runner: Step4Runner,
) -> Any:
    context.group = group
    context.command = command
    context.sample = sample
    context.request = None
    context.capture_first = True
    context.first_request = None
    context.no_draft_request = False
    line_index, form = line_settings(group, sample)
    with form:
        result = run_draft_line(
            copy.deepcopy(state), command["text"], _line_model(group, context, runner), line_index=line_index
        )
    context.capture_first = False
    if context.first_request is None:
        context.no_draft_request = True
    return result


def run_cue_proof(
    proof: str,
    *,
    cases_path: Path,
    payloads_path: Path,
    live_dir: Path,
    transport_factory: Callable[[CueContext], Transport],
    approval_path: Path,
    clock: Callable[[], float] = time.monotonic,
    rerun: bool = False,
    resume: bool = False,
    expected_sha256: str | None = None,
    max_requests: int | None = None,
    max_usd: float | None = None,
    line_limit: int | None = None,
    groups: Collection[str] | None = None,
) -> dict:
    if proof.split("-")[0] not in {"m6", "m7"}:
        raise ValueError("cue proof must be m6 or m7")
    check_approval(approval_path, proof)
    if expected_sha256 is not None:
        check_frozen_hash(payloads_path, expected_sha256)
    smoke_path = live_dir / "smoke.json"
    try:
        smoke = json.loads(smoke_path.read_text(encoding="utf-8")) if smoke_path.is_file() else {}
    except (OSError, TypeError, ValueError) as error:
        raise RefusedToStart(f"smoke could not be read: {error}") from error
    if not isinstance(smoke, dict) or smoke.get("ok") is not True:
        raise RefusedToStart("smoke has not passed")
    refusal = gate_s_refusal(live_dir)
    if refusal is not None:
        raise RefusedToStart(refusal)

    ledger_path = live_dir / f"ledger-{proof}.jsonl"
    line_path = live_dir / f"lines-{proof}.jsonl"
    if _rows(ledger_path) and not (rerun or resume):
        raise RefusedToStart(f"proof {proof} has already run; a rerun needs the owner's word")

    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    case_groups = cases.get("groups", [])
    if groups is not None:
        requested_groups = set(groups)
        known_groups = {group["id"].rsplit("-", 1)[-1] for group in case_groups}
        for name in requested_groups:
            if name not in known_groups:
                raise RefusedToStart(f"unknown group: {name}")
        case_groups = [group for group in case_groups if group["id"].rsplit("-", 1)[-1] in requested_groups]
    frozen = load_frozen(payloads_path)
    context = CueContext(proof=proof)
    remaining_requests, remaining_usd = remaining(live_dir)
    max_requests = remaining_requests if max_requests is None else min(max_requests, remaining_requests)
    max_usd = remaining_usd if max_usd is None else min(max_usd, remaining_usd)
    pin_drift = False
    inner: Transport

    def wrapped(system: str, user: str, max_tokens: int) -> TransportReply:
        nonlocal pin_drift
        if pin_drift:
            raise StopRun("worker revision or model differs from the smoke")
        call = {"system": system, "user": user, "max_tokens": max_tokens}
        context.transport_calls.append(call)
        if (
            context.capture_first
            and context.request
            and context.request.kind != "review"
            and context.first_request is None
        ):
            context.first_request = call.copy()
            key = (proof, context.group["id"], context.sample)
            if frozen.get(key) != call:
                raise StopRun(
                    f"first request differs from the frozen payload for {proof}/{context.group['id']}/{context.sample}"
                )
        before_inner = len(context.transport_calls)
        reply = inner(system, user, max_tokens)
        if len(context.transport_calls) > before_inner and context.transport_calls[-1] == call:
            del context.transport_calls[before_inner:]
        if reply.revision != smoke.get("revision") or reply.model != smoke.get("llama_model"):
            pin_drift = True
        return reply

    runner = Step4Runner(
        wrapped,
        ledger_path,
        max_requests=max_requests,
        max_usd=max_usd,
        model=PINNED_MODEL,
    )
    inner = transport_factory(context)
    existing = {(row.get("proof"), row.get("case"), int(row.get("sample", 0))): row for row in _rows(line_path)}
    all_lines = list(existing.values())
    setup_failures: list[dict[str, Any]] = []
    run_rows: list[dict[str, Any]] = []
    stopped: str | None = None
    before_ledger = len(_rows(ledger_path))

    try:
        for group in case_groups:
            state = _prepare(group, setup_failures)
            if state is None:
                continue
            command = group["commands"][0]
            for sample in range(1, int(group["samples"]) + 1):
                if line_limit is not None and len(run_rows) >= line_limit:
                    stopped = "line limit reached"
                    break
                key = (proof, group["id"], sample)
                if resume and key in existing:
                    continue
                started = clock()
                ledger_before = len(_rows(ledger_path))
                try:
                    result = _run_line(state, group, command, sample, context, runner)
                except StopRun as error:
                    stopped = str(error)
                    break
                finally:
                    finished = clock()
                ledger_rows = _rows(ledger_path)[ledger_before:]
                record = {
                    "proof": proof,
                    "group": group["id"],
                    "case": group["id"],
                    "cue": group["cue"],
                    "sample": sample,
                    "calls": len(ledger_rows),
                    "wall_s": finished - started,
                    "transport_s": sum(float(row.get("elapsed_s", 0.0)) for row in ledger_rows),
                    "stop": result.records[-1].stop if result.records else None,
                    "published": result.published,
                    "records": [_record_json(item) for item in result.records],
                }
                if context.no_draft_request:
                    record["no_draft_request"] = True
                with line_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, default=repr) + "\n")
                    handle.flush()
                existing[key] = record
                all_lines.append(record)
                run_rows.append(record)
            if stopped:
                break
    except StopRun as error:
        stopped = str(error)

    rows_after = _rows(ledger_path)
    new_rows = rows_after[before_ledger:]
    wall = [float(row["wall_s"]) for row in all_lines]
    transport_times = [float(row["transport_s"]) for row in all_lines]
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
        "time_rule_met": sum(wall) / len(wall) <= 10.0 if wall else True,
        "setup_failures": setup_failures,
        "stopped": stopped,
    }
    _write_json(live_dir / f"report-{proof}.json", report)
    return report


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--proof", choices=("m6", "m7"), required=True)
    run.add_argument("--approval", type=Path, required=True)
    run.add_argument("--live-dir", type=Path, default=base / "live")
    run.add_argument("--rerun", action="store_true")
    run.add_argument("--resume", action="store_true")
    run.add_argument("--frozen-json", type=Path, default=base / "frozen-sha256.json")
    args = parser.parse_args()
    try:
        check_approval(args.approval, args.proof)
        payloads_path = base / f"dry/{args.proof}/payloads.jsonl"
        expected_sha256 = frozen_hash_for(payloads_path, args.frozen_json)
        check_frozen_hash(payloads_path, expected_sha256)
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        transport = live_transport(url, token, approval_path=args.approval)
        report = run_cue_proof(
            args.proof,
            cases_path=base / f"cases-{args.proof}.json",
            payloads_path=base / f"dry/{args.proof}/payloads.jsonl",
            live_dir=args.live_dir,
            transport_factory=lambda _context: transport,
            approval_path=args.approval,
            expected_sha256=expected_sha256,
            rerun=args.rerun,
            resume=args.resume,
        )
        print(json.dumps({key: report.get(key) for key in ("stopped", "requests", "wall_mean_s")}, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
