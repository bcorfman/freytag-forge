"""Replay the frozen Step 4 command-matching and M5 review requests."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from storygame.runtime.step4_jev import JEV_MODEL
from storygame.runtime.step4_live import (
    RefusedToStart,
    _p90,
    _row_cost,
    _rows,
    _write_json,
    check_approval,
    gate_s_allows_next,
    remaining,
)
from storygame.runtime.step4_matcher import matcher_verdict
from storygame.runtime.step4_runner import (
    PINNED_MODEL,
    RunnerTransportError,
    Step4Runner,
    StopRun,
    Transport,
)


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file's exact bytes."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _smoke(live_dir: Path) -> dict[str, Any]:
    path = live_dir / "smoke.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError) as error:
        raise RefusedToStart("smoke has not passed") from error
    if value.get("ok") is not True:
        raise RefusedToStart("smoke has not passed")
    return value


def _guard_common(
    *, scope: str, live_dir: Path, approval_path: Path, rerun: bool, model: str, revision_key: str, model_key: str
) -> dict[str, Any]:
    check_approval(approval_path, scope)
    smoke = _smoke(live_dir)
    if smoke.get(model_key) != model or not smoke.get(revision_key):
        raise RefusedToStart("smoke does not contain the pinned route")
    if not gate_s_allows_next(live_dir):
        raise RefusedToStart("gate S has not been run; stop and report")
    if _rows(live_dir / f"ledger-{scope}.jsonl") and not rerun:
        raise RefusedToStart(f"proof {scope} has already run")
    return smoke


def _pin_transport(transport: Transport, smoke: dict[str, Any], model: str) -> Transport:
    expected_revision = smoke.get("jev_revision" if model == JEV_MODEL else "revision")
    expected_model = smoke.get("jev_model" if model == JEV_MODEL else "llama_model")
    if not expected_revision:
        raise RefusedToStart("smoke is missing the pinned worker revision")
    drifted = False

    def wrapped(system: str, user: str, max_tokens: int):
        nonlocal drifted
        if drifted:
            raise StopRun("worker revision or model differs from the smoke")
        reply = transport(system, user, max_tokens)
        if reply.error is None and (reply.revision != expected_revision or reply.model != expected_model):
            drifted = True
        return reply

    return wrapped


def _timing_values(lines: list[dict[str, Any]]) -> dict[str, Any]:
    wall = [float(row["wall_s"]) for row in lines]
    transport = [float(row["transport_s"]) for row in lines]
    wall_mean = sum(wall) / len(wall) if wall else 0.0
    transport_mean = sum(transport) / len(transport) if transport else 0.0
    return {
        "wall_mean_s": wall_mean,
        "wall_p90_s": _p90(wall),
        "transport_mean_s": transport_mean,
        "transport_p90_s": _p90(transport),
        "time_rule_met": wall_mean <= 10.0,
    }


def _run_report(
    *,
    proof: str,
    lines: list[dict[str, Any]],
    ledger_before: list[dict[str, Any]],
    ledger_after: list[dict[str, Any]],
    stopped: str | None,
) -> dict[str, Any]:
    new_rows = ledger_after[len(ledger_before) :]
    report = {
        "proof": proof,
        "lines": len(lines),
        "requests": len(new_rows),
        "estimated_usd": sum(_row_cost(row) for row in new_rows),
        "stopped": stopped,
    }
    report.update(_timing_values(lines))
    return report


def _check_hash(path: Path, expected_sha256: str) -> None:
    if sha256_file(path) != expected_sha256:
        raise RefusedToStart("frozen payload hash does not match")


def run_c(
    *,
    cases_path: Path,
    payloads_path: Path,
    expected_sha256: str,
    live_dir: Path,
    jev_transport_: Transport,
    approval_path: Path,
    clock: Callable[[], float] = time.monotonic,
    rerun: bool = False,
) -> dict[str, Any]:
    smoke = _guard_common(
        scope="c",
        live_dir=live_dir,
        approval_path=approval_path,
        rerun=rerun,
        model=JEV_MODEL,
        revision_key="jev_revision",
        model_key="jev_model",
    )
    _check_hash(payloads_path, expected_sha256)
    cases = json.loads(cases_path.read_text(encoding="utf-8"))["c"]["commands"]
    by_id = {case["id"]: case for case in cases}
    ledger_path = live_dir / "ledger-c.jsonl"
    line_path = live_dir / "lines-c.jsonl"
    ledger_before = _rows(ledger_path)
    max_requests, max_usd = remaining(live_dir)
    runner = Step4Runner(
        _pin_transport(jev_transport_, smoke, JEV_MODEL),
        ledger_path,
        max_requests=max_requests,
        max_usd=max_usd,
        model=JEV_MODEL,
    )
    lines: list[dict[str, Any]] = []
    stopped: str | None = None
    for payload in _rows(payloads_path):
        started = clock()
        ledger_line_before = len(_rows(ledger_path))
        chosen = None
        score = None
        error = None
        try:
            narration = runner.send(
                proof="c",
                case=payload["case"],
                sample=int(payload["sample"]),
                system=payload["system"],
                user=payload["user"],
                max_tokens=int(payload["max_tokens"]),
                kind="jev",
            )
            answers = json.loads(narration)
            case = by_id[payload["case"]]
            chosen = matcher_verdict(answers, case["claim_id"])
            answer = answers.get(case["claim_id"])
            score = (
                answer.get("noul")
                if isinstance(answer, dict) and isinstance(answer.get("noul"), (int, float))
                else None
            )
        except RunnerTransportError as exc:
            error = str(exc)
        except StopRun as exc:
            stopped = str(exc)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            error = str(exc)
        finished = clock()
        ledger_rows = _rows(ledger_path)
        record = {
            "proof": "c",
            "case": payload["case"],
            "sample": int(payload["sample"]),
            "kind": by_id[payload["case"]]["kind"],
            "claim_id": by_id[payload["case"]]["claim_id"],
            "chosen": chosen,
            "score": score,
            "error": error,
            "wall_s": finished - started,
            "transport_s": sum(float(row.get("elapsed_s", 0.0)) for row in ledger_rows[ledger_line_before:]),
        }
        with line_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        lines.append(record)
        if stopped is not None:
            break
    report = _run_report(
        proof="c", lines=lines, ledger_before=ledger_before, ledger_after=_rows(ledger_path), stopped=stopped
    )
    earning = [row for row in lines if row["kind"] == "earning"]
    near_miss = [row for row in lines if row["kind"] == "near_miss"]
    report.update(
        {
            "earning_chosen": sum(row["chosen"] is True for row in earning),
            "earning_total": len(earning),
            "near_miss_chosen": sum(row["chosen"] is True for row in near_miss),
            "near_miss_total": len(near_miss),
        }
    )
    report["passed"] = (
        report["earning_chosen"] >= 8
        and report["near_miss_chosen"] <= 1
        and report["earning_total"] == 9
        and report["near_miss_total"] == 9
        and all(row["error"] is None for row in lines)
    )
    _write_json(live_dir / "report-c.json", report)
    return report


def run_m5_arm(
    arm: str,
    *,
    requests_path: Path,
    expected_sha256: str,
    live_dir: Path,
    transport: Transport,
    approval_path: Path,
    clock: Callable[[], float] = time.monotonic,
    rerun: bool = False,
) -> dict[str, Any]:
    if arm not in {"llama", "jev"}:
        raise ValueError("arm must be llama or jev")
    scope = f"m5_{arm}"
    model = PINNED_MODEL if arm == "llama" else JEV_MODEL
    smoke_model_key = "llama_model" if arm == "llama" else "jev_model"
    revision_key = "revision" if arm == "llama" else "jev_revision"
    smoke = _guard_common(
        scope=scope,
        live_dir=live_dir,
        approval_path=approval_path,
        rerun=rerun,
        model=model,
        revision_key=revision_key,
        model_key=smoke_model_key,
    )
    if not _rows(live_dir / "ledger-m3.jsonl") or not _rows(live_dir / "ledger-m4.jsonl"):
        raise RefusedToStart("saved m3 and m4 ledgers are required")
    _check_hash(requests_path, expected_sha256)
    ledger_path = live_dir / f"ledger-m5_{arm}.jsonl"
    line_path = live_dir / f"lines-m5_{arm}.jsonl"
    ledger_before = _rows(ledger_path)
    max_requests, max_usd = remaining(live_dir)
    runner = Step4Runner(
        _pin_transport(transport, smoke, model), ledger_path, max_requests=max_requests, max_usd=max_usd, model=model
    )
    lines: list[dict[str, Any]] = []
    stopped: str | None = None
    for request in (row for row in _rows(requests_path) if row.get("arm") == arm):
        started = clock()
        ledger_line_before = len(_rows(ledger_path))
        error = None
        status = "ok"
        try:
            runner.send(
                proof="m5",
                case=request["case"],
                sample=1,
                system=request["system"],
                user=request["user"],
                max_tokens=int(request["max_tokens"]),
                kind=f"m5_{arm}",
            )
        except RunnerTransportError as exc:
            status, error = "error", str(exc)
        except StopRun as exc:
            stopped = str(exc)
            status, error = "error", stopped
        finished = clock()
        ledger_rows = _rows(ledger_path)
        record = {
            "proof": "m5",
            "case": request["case"],
            "status": status,
            "error": error,
            "wall_s": finished - started,
            "transport_s": sum(float(row.get("elapsed_s", 0.0)) for row in ledger_rows[ledger_line_before:]),
        }
        with line_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        lines.append(record)
        if stopped is not None:
            break
    report = _run_report(
        proof="m5", lines=lines, ledger_before=ledger_before, ledger_after=_rows(ledger_path), stopped=stopped
    )
    _write_json(live_dir / f"report-m5_{arm}.json", report)
    return report


def main() -> None:
    # Keep live transport construction and environment access at the CLI
    # boundary.  The public replay functions are deterministic when supplied
    # an injected transport and never need credentials or network imports.
    import os

    from storygame.runtime.step4_jev import jev_transport
    from storygame.runtime.step4_runner import live_transport

    root = Path(__file__).resolve().parents[2]
    base = root / ".plans/new-game-plan/step4-run"
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    c_parser = sub.add_parser("c")
    c_parser.add_argument("--approval", type=Path, required=True)
    c_parser.add_argument("--live-dir", type=Path, required=True)
    c_parser.add_argument("--rerun", action="store_true")
    m5_parser = sub.add_parser("m5")
    m5_parser.add_argument("--arm", choices=("llama", "jev"), required=True)
    m5_parser.add_argument("--requests", type=Path, required=True)
    m5_parser.add_argument("--expected-sha256", required=True)
    m5_parser.add_argument("--approval", type=Path, required=True)
    m5_parser.add_argument("--live-dir", type=Path, required=True)
    m5_parser.add_argument("--rerun", action="store_true")
    args = parser.parse_args()
    try:
        check_approval(args.approval, "c" if args.command == "c" else f"m5_{args.arm}")
        url = os.environ.get("CLOUDFLARE_WORKER_URL")
        token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
        if not url:
            raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
        if args.command == "c" or args.arm == "jev":
            transport = jev_transport(url, token, approval_path=args.approval)
        else:
            transport = live_transport(url, token, approval_path=args.approval)
        if args.command == "c":
            frozen = base / "frozen-sha256.json"
            try:
                hashes = json.loads(frozen.read_text(encoding="utf-8"))
                payload_path = base / "dry/c/payloads.jsonl"
                keys = (
                    str(payload_path),
                    str(payload_path.relative_to(root)),
                    str(payload_path.relative_to(root).as_posix()),
                )
                expected = next(hashes[key] for key in keys if key in hashes)
            except (FileNotFoundError, OSError, json.JSONDecodeError, KeyError):
                raise RefusedToStart("hash is not recorded") from None
            except StopIteration:
                raise RefusedToStart("hash is not recorded") from None
            report = run_c(
                cases_path=base / "cases-c.json",
                payloads_path=base / "dry/c/payloads.jsonl",
                expected_sha256=expected,
                live_dir=args.live_dir,
                jev_transport_=transport,
                approval_path=args.approval,
                rerun=args.rerun,
            )
        else:
            report = run_m5_arm(
                args.arm,
                requests_path=args.requests,
                expected_sha256=args.expected_sha256,
                live_dir=args.live_dir,
                transport=transport,
                approval_path=args.approval,
                rerun=args.rerun,
            )
        summary = {
            key: report.get(key) for key in ("stopped", "requests", "wall_mean_s", "wall_p90_s", "time_rule_met")
        }
        if args.command == "c":
            summary.update(
                {key: report[key] for key in ("earning_chosen", "earning_total", "near_miss_chosen", "near_miss_total")}
            )
        print(json.dumps(summary, sort_keys=True))
    except RefusedToStart as error:
        print(error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    main()
