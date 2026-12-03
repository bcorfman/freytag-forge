"""One-off, guarded prompt comparison for the frozen second gate-S scene."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
# Imports below depend on the repository-local path bootstrap.
# ruff: noqa: E402
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packages/worldkeeper/src"))

from storygame.runtime.draft_history import records_from_log
from storygame.runtime.draft_judge import finish_review, judge_draft
from storygame.runtime.draft_line import pieces_for_line
from storygame.runtime.draft_turn import _prepare_piece, _transport_result
from storygame.runtime.draft_types import PendingReview
from storygame.runtime.step4_live import (
    RefusedToStart,
    check_approval,
    check_frozen_hash,
    frozen_hash_for,
    load_frozen,
    remaining,
)
from storygame.runtime.step4_proofs import _prepare_group, load_cases
from storygame.runtime.step4_runner import (
    RunnerTransportError,
    Step4Runner,
    StopRun,
    Transport,
    TransportReply,
    live_transport,
)
from storygame.runtime.step4_scoring import score_gate_line


def _rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _json_request(payload: dict[str, Any]) -> tuple[str, str]:
    return "\n".join(payload["instructions"]), json.dumps(
        {key: value for key, value in payload.items() if key != "instructions"},
        ensure_ascii=False,
        sort_keys=True,
    )


def _refusals(record: Any) -> list[dict[str, Any]]:
    return [item.model_dump(exclude_none=True) for item in record.refusals]


def _discovery(record: Any) -> dict[str, Any] | None:
    return record.discovery.model_dump(exclude_none=True) if record.discovery is not None else None


def _draft_object(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _draft_additions(raw: str | None) -> list[str]:
    additions = _draft_object(raw).get("additions")
    if not isinstance(additions, list):
        return []
    return [item["name"] for item in additions if isinstance(item, dict) and isinstance(item.get("name"), str)]


def _draft_prose(raw: str | None) -> str:
    prose = _draft_object(raw).get("prose")
    return prose if isinstance(prose, str) else ""


def _line_row(
    *,
    arm: str,
    case: str,
    sample: int,
    command: dict[str, Any],
    raw: str | None,
    review_request: str | None,
    review_raw: str | None,
    published: str,
    record: Any | None,
    error: str | None,
    first_payload: dict[str, Any],
) -> dict[str, Any]:
    additions = _draft_additions(raw)
    story_text = published
    if record is not None and record.draft_prose and story_text.startswith(record.draft_prose):
        story_text = story_text[len(record.draft_prose) :].strip()
    scores = score_gate_line(command, (record,), json.loads(first_payload["user"])) if record else {}
    if error:
        scores = {**scores, "first_try_valid": False}
    return {
        "arm": arm,
        "case": case,
        "sample": sample,
        "command": command["text"],
        "draft_reply": raw,
        "review_request": review_request,
        "review_reply": review_raw,
        "published": published,
        "story_text": story_text if published else "",
        "outcome": record.outcome if record is not None else None,
        "refusals": _refusals(record) if record is not None else [],
        "scores": scores,
        "additions": additions,
        "discovery": _discovery(record) if record is not None else None,
        "error": error,
    }


def _control_check(arms_path: Path, payloads_path: Path) -> list[dict[str, Any]]:
    arms = _rows(arms_path)
    frozen = load_frozen(payloads_path)
    controls = [row for row in arms if row.get("arm") == "control"]
    for row in controls:
        key = ("gate_s", row["case"], 1)
        expected = frozen.get(key)
        if expected is None or any(row.get(field) != expected.get(field) for field in ("system", "user", "max_tokens")):
            raise RefusedToStart(f"control row does not match frozen payload for {row['case']}")
    return arms


def _smoke_ok(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        raise RefusedToStart(f"smoke proof is missing or invalid: {path}") from None
    if not isinstance(value, dict) or value.get("ok") is not True:
        raise RefusedToStart(f"smoke proof is not ok: {path}")
    return value


def _prepare_cases(
    cases_path: Path, arms: list[dict[str, Any]], wanted: set[tuple[str, str]]
) -> dict[str, dict[str, Any]]:
    groups = {group["id"]: group for group in load_cases(cases_path).get("gate_s", [])}
    result: dict[str, dict[str, Any]] = {}
    failures: list[dict[str, str]] = []
    for case in sorted({case for _arm, case in wanted}):
        group = groups.get("S-1A-second")
        if group is None or case not in {item["id"] for item in group["commands"]}:
            raise RefusedToStart(f"case is not in S-1A-second: {case}")
        state = _prepare_group(group, failures)
        if state is None:
            raise RefusedToStart(f"could not prepare case {case}")
        command = next(item for item in group["commands"] if item["id"] == case)
        earlier = records_from_log(state.draft_log)
        line_index = max((record.line_index for record in earlier), default=0) + 1
        pieces = pieces_for_line(state, command["text"])
        if len(pieces) != 1:
            raise RefusedToStart(f"case {case} did not produce exactly one piece")
        prepared = _prepare_piece(
            copy.deepcopy(state),
            pieces[0],
            earlier=earlier,
            line_index=line_index,
            piece_index=1,
            pacing_earlier=earlier,
            include_cue=True,
        )
        payload = dict(prepared.request.payload)
        system, user = _json_request(payload)
        control = next((row for row in arms if row.get("arm") == "control" and row.get("case") == case), None)
        if control is None or system != control["system"] or user != control["user"]:
            raise RefusedToStart(f"engine request differs from control for {case}")
        result[case] = {
            "state": state,
            "prepared": prepared,
            "earlier": earlier,
            "command": command,
            "system": system,
            "user": user,
        }
    return result


def _summary(rows: list[dict[str, Any]], stopped: str | None, ledger: Path) -> dict[str, Any]:
    requests = _rows(ledger)
    arms: dict[str, dict[str, Any]] = {}
    for arm in sorted({row["arm"] for row in rows}):
        cases: dict[str, dict[str, Any]] = {}
        for case in sorted({row["case"] for row in rows if row["arm"] == arm}):
            selected = [row for row in rows if row["arm"] == arm and row["case"] == case]
            refusal_counts = Counter(item["code"] for row in selected for item in row["refusals"])
            control_opportunities: dict[int, list[dict[str, str]]] = {}
            for row in selected:
                try:
                    payload = json.loads(
                        next(
                            item["user"]
                            for item in _rows(ledger)
                            if item["case"] == f"control:{case}"
                            and item["sample"] == row["sample"]
                            and item["kind"] == "draft"
                        )
                    )
                    if isinstance(payload, dict) and isinstance(payload.get("opportunities"), list):
                        control_opportunities[row["sample"]] = [
                            opportunity
                            for opportunity in payload["opportunities"]
                            if isinstance(opportunity, dict) and isinstance(opportunity.get("earn_when"), str)
                        ]
                except (StopIteration, TypeError, json.JSONDecodeError):
                    pass
            total = {
                "n": len(selected),
                "first_try_valid": sum(bool(row["scores"].get("first_try_valid")) for row in selected),
                "refusals": dict(sorted(refusal_counts.items())),
                "added_anything": sum(bool(row["additions"]) for row in selected),
                "added_hand_or_pocket": sum(
                    any(
                        any(word in str(name).casefold().split() for word in ("hand", "hands", "pocket", "pockets"))
                        for name in row["additions"]
                    )
                    for row in selected
                ),
                "discovery_claimed": sum(row["discovery"] is not None for row in selected),
                "discovery_granted": sum(
                    bool(row["discovery"] and row["discovery"].get("granted")) for row in selected
                ),
                "condition_read_back": sum(
                    any(
                        op["earn_when"].casefold() in _draft_prose(row["draft_reply"]).casefold()
                        for op in control_opportunities.get(row["sample"], [])
                    )
                    for row in selected
                ),
            }
            cases[case] = total
        combined = {
            "n": 0,
            "first_try_valid": 0,
            "refusals": {},
            "added_anything": 0,
            "added_hand_or_pocket": 0,
            "discovery_claimed": 0,
            "discovery_granted": 0,
            "condition_read_back": 0,
        }
        for item in cases.values():
            for key in (
                "n",
                "first_try_valid",
                "added_anything",
                "added_hand_or_pocket",
                "discovery_claimed",
                "discovery_granted",
                "condition_read_back",
            ):
                combined[key] += item[key]
            for code, count in item["refusals"].items():
                combined["refusals"][code] = combined["refusals"].get(code, 0) + count
        arms[arm] = {"total": combined, "cases": cases}
    return {
        "stopped": stopped,
        "requests": len(requests),
        "usd": sum(float(row.get("estimated_usd", 0.0)) for row in requests),
        "arms": arms,
    }


def run_probe(
    mode: str,
    *,
    arms_path: Path,
    arms_sha256: str,
    cases_path: Path,
    payloads_path: Path,
    live_dir: Path,
    transport: Transport,
    approval_path: Path,
    samples: int = 10,
) -> dict[str, Any]:
    arms_path = Path(arms_path)
    cases_path = Path(cases_path)
    payloads_path = Path(payloads_path)
    live_dir = Path(live_dir)
    approval_path = Path(approval_path)
    if mode not in {"smoke", "run"}:
        raise ValueError("mode must be smoke or run")
    check_approval(approval_path, "probe")
    actual = hashlib.sha256(arms_path.read_bytes()).hexdigest()
    if actual != arms_sha256:
        raise RefusedToStart(f"frozen hash does not match {arms_path}")
    arms = _control_check(arms_path, payloads_path)
    _smoke_ok(live_dir / "smoke.json")
    if mode == "run":
        _smoke_ok(live_dir / "probe-smoke.json")
    suffix = "-smoke" if mode == "smoke" else ""
    ledger = live_dir / f"ledger-probe{suffix}.jsonl"
    if _rows(ledger):
        raise RefusedToStart(f"probe ledger already has rows: {ledger}")
    wanted = {(arm["arm"], arm["case"]) for arm in arms if arm["arm"] in {"control", "no-hand", "plain", "no-add"}}
    if mode == "smoke":
        wanted = {("plain", "S-1A-second-3"), ("no-add", "S-1A-second-1")}
    prepared = _prepare_cases(cases_path, arms, wanted)
    by_key = {(row["arm"], row["case"]): row for row in arms}
    max_requests, max_usd = remaining(live_dir)
    runner = Step4Runner(transport, ledger, max_requests=min(170, max_requests), max_usd=min(0.30, max_usd))
    pin = _smoke_ok(live_dir / "smoke.json")
    # The smoke proof is the run's worker pin.  Seed the runner with it so a
    # transport failure before the first successful reply cannot make ``None``
    # the provisional revision and cause the next reply to stop the run.
    runner._first_revision = pin.get("revision")
    runner._has_first_revision = True
    rows: list[dict[str, Any]] = []
    stopped: str | None = None
    for sample, key in (
        ((1, key) for key in (("plain", "S-1A-second-3"), ("no-add", "S-1A-second-1")))
        if mode == "smoke"
        else (
            (sample, (arm, case))
            for sample in range(1, samples + 1)
            for case in ("S-1A-second-1", "S-1A-second-2", "S-1A-second-3")
            for arm in ("control", "no-hand", "plain", "no-add")
        )
    ):
        if key not in by_key or key[1] not in prepared:
            continue
        arm, case = key
        source = prepared[case]
        row = by_key[key]
        record = None
        raw = review_raw = review_request = None
        published = ""
        error = None
        last_reply: TransportReply | None = None

        def checked_transport(system: str, user: str, max_tokens: int) -> TransportReply:
            nonlocal last_reply
            last_reply = transport(system, user, max_tokens)
            return last_reply

        # Runner is intentionally shared; the temporary wrapper captures the pin metadata.
        runner._transport = checked_transport
        try:
            raw = runner.send(
                proof="probe",
                case=f"{arm}:{case}",
                sample=sample,
                system=row["system"],
                user=row["user"],
                max_tokens=row["max_tokens"],
                kind="draft",
            )
            if (
                last_reply
                and last_reply.error is None
                and (last_reply.revision != pin.get("revision") or last_reply.model != pin.get("llama_model"))
            ):
                raise StopRun("worker pin changed")
            first = judge_draft(copy.deepcopy(source["prepared"]), raw, earlier=source["earlier"])
            if isinstance(first, PendingReview):
                review_system, review_request = _json_request(dict(first.request.payload))
                review_raw = runner.send(
                    proof="probe",
                    case=f"{arm}:{case}",
                    sample=sample,
                    system=review_system,
                    user=review_request,
                    max_tokens=row["max_tokens"],
                    kind="review",
                )
                if (
                    last_reply
                    and last_reply.error is None
                    and (last_reply.revision != pin.get("revision") or last_reply.model != pin.get("llama_model"))
                ):
                    raise StopRun("worker pin changed")
                result = finish_review(first, review_raw)
            else:
                result = first
            record = result.records[-1]
            published = result.published
        except RunnerTransportError as exc:
            error = str(exc)
            record = _transport_result(copy.deepcopy(source["prepared"])).records[-1]
        except StopRun as exc:
            stopped = str(exc)
            error = str(exc)
            break
        out = _line_row(
            arm=arm,
            case=case,
            sample=sample,
            command=source["command"],
            raw=raw,
            review_request=review_request,
            review_raw=review_raw,
            published=published,
            record=record,
            error=error,
            first_payload={"user": source["user"]},
        )
        rows.append(out)
        lines = live_dir / ("lines-probe-smoke.jsonl" if mode == "smoke" else "lines-probe.jsonl")
        lines.parent.mkdir(parents=True, exist_ok=True)
        with lines.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(out, ensure_ascii=False) + "\n")
    report = _summary(rows, stopped, ledger)
    report_path = live_dir / ("report-probe-smoke.json" if mode == "smoke" else "report-probe.json")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    if mode == "smoke":
        live_dir.joinpath("probe-smoke.json").write_text(
            json.dumps(
                {
                    "ok": stopped is None
                    and all(row["error"] is None for row in rows)
                    and all(
                        item.get("revision") == pin.get("revision") and item.get("model") == pin.get("llama_model")
                        for item in _rows(ledger)
                        if item.get("error") is None
                    )
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    return report


def write_replies(live_dir: Path, out_path: Path) -> None:
    live_dir = Path(live_dir)
    out_path = Path(out_path)
    lines = _rows(live_dir / "lines-probe.jsonl")
    chunks = []
    for row in lines:
        chunks.append(
            "\n".join(
                [
                    f"## {row['arm']} / {row['case']} / sample {row['sample']}",
                    "",
                    "Command:",
                    "",
                    row["command"],
                    "",
                    "Draft reply:",
                    "",
                    "````",
                    row["draft_reply"] or "",
                    "````",
                    "",
                    "Story text:",
                    "",
                    "````",
                    row["story_text"],
                    "````",
                    "",
                    "Review request:",
                    "",
                    "````",
                    row["review_request"] or "",
                    "````",
                    "",
                    "Review reply:",
                    "",
                    "````",
                    row["review_reply"] or "",
                    "````",
                    "",
                    "Published:",
                    "",
                    "````",
                    row["published"],
                    "````",
                    "",
                    f"Outcome: {row['outcome']}",
                    "",
                    f"Refusals: {json.dumps(row['refusals'], ensure_ascii=False)}",
                    "",
                    f"Error: {row['error'] or ''}",
                    "",
                ]
            )
        )
    out_path.write_text("\n".join(chunks), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("smoke", "run", "report"))
    parser.add_argument("--arms", type=Path, default=ROOT / ".plans/new-game-plan/step4-run/probe/arms.jsonl")
    parser.add_argument("--arms-sha256", required=False)
    parser.add_argument("--cases", type=Path, default=ROOT / ".plans/new-game-plan/step4-run/cases.json")
    parser.add_argument("--payloads", type=Path, default=ROOT / ".plans/new-game-plan/step4-run/dry/payloads.jsonl")
    parser.add_argument("--live-dir", type=Path, default=ROOT / ".plans/new-game-plan/step4-run/live")
    parser.add_argument("--approval", type=Path, required=False)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--samples", type=int, default=10)
    args = parser.parse_args()
    if args.mode == "report":
        write_replies(args.live_dir, args.out or Path("probe-replies.md"))
        return
    if not args.arms_sha256 or not args.approval:
        parser.error("smoke/run require --arms-sha256 and --approval")
    check_frozen_hash(args.payloads, frozen_hash_for(args.payloads))
    transport = live_transport(
        os.environ["CLOUDFLARE_WORKER_URL"], os.environ.get("CLOUDFLARE_WORKER_TOKEN", ""), approval_path=args.approval
    )
    print(
        json.dumps(
            run_probe(
                args.mode,
                arms_path=args.arms,
                arms_sha256=args.arms_sha256,
                cases_path=args.cases,
                payloads_path=args.payloads,
                live_dir=args.live_dir,
                transport=transport,
                approval_path=args.approval,
                samples=args.samples,
            ),
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
