"""Free, deterministic dry run for step 4 cue and instruction proofs."""

from __future__ import annotations

import argparse
import contextlib
import copy
import json
from pathlib import Path
from typing import Any

from storygame.runtime.draft_screenplay import BRIEFING_LINES, screenplay_form
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.facts import Fact
from storygame.runtime.step4_proofs import _move_model, _prepare_group, _reply, _review_reply
from storygame.runtime.world_model import world_for


def _result_error(result: Any) -> str:
    return str(getattr(result, "error", None) or getattr(result, "reason", None) or result)


def load_cases(path: Path) -> dict[str, Any]:
    """Load a cue proof case file without modifying it."""

    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("cases file must contain a JSON object")
    return value


def _raw_reply(spec: dict[str, Any] | str | None = None, request: DraftRequest | None = None) -> str:
    if isinstance(spec, str):
        return spec
    if not isinstance(spec, dict):
        return _reply()
    if "raw" in spec:
        return str(spec["raw"])
    if "reply" in spec and isinstance(spec["reply"], dict):
        return json.dumps(spec["reply"], ensure_ascii=False)
    value = json.loads(
        _reply(
            about=spec.get("about", ()),
            relocates=spec.get("relocates", ()),
            additions=spec.get("additions"),
            changes=spec.get("changes"),
            discovery=spec.get("discovery"),
            prose=spec.get("prose", "The action is noted."),
        )
    )
    if "clarify" in spec:
        value["clarify"] = list(spec["clarify"])
    if "commitments" in spec:
        value["commitments"] = list(spec["commitments"])
    return json.dumps(value, ensure_ascii=False)


def _prelude_parts(item: Any) -> tuple[str, dict[str, Any] | str | None, str | None]:
    if isinstance(item, str):
        return item, None, None
    if not isinstance(item, dict) or not isinstance(item.get("text"), str):
        raise ValueError("each prelude entry must be a string or an object with text")
    return item["text"], item.get("reply"), item.get("target")


def _apply_setup(state, group: dict[str, Any]) -> None:
    for value in (*group.get("facts", ()), *group.get("assertions", ())):
        state.facts.assert_fact(Fact(**value))

    world = world_for(state.package, state.facts)
    created_ids: dict[str, str] = {}
    for operation in group.get("world_setup", ()):
        kind = operation["op"]
        if kind == "create":
            result = world.create(
                operation["name"],
                operation.get("parent"),
                kind=operation.get("kind", "thing"),
                under=operation.get("under", False),
                owner=operation.get("owner"),
                fixed=operation.get("fixed", False),
                player_turn=operation.get("player_turn", True),
            )
            if not result.ok:
                raise ValueError(f"world setup create failed: {_result_error(result)}")
            created_ids[operation["name"]] = result.id
        elif kind == "description":
            thing = created_ids.get(operation["thing"], operation["thing"])
            result = world.set_description(thing, operation["text"])
            if not result.ok:
                raise ValueError(f"world setup description failed: {_result_error(result)}")
        elif kind == "commitment":
            result = world.add_commitment(
                operation["kind"],
                operation["by"],
                operation["text"],
                to=operation.get("to"),
                about=operation.get("about", ()),
            )
            if not result.ok:
                raise ValueError(f"world setup commitment failed: {_result_error(result)}")
        elif kind == "move":
            result = world.move(operation["thing"], operation["to"], by=operation["by"])
            if not result.ok:
                raise ValueError(f"world setup move failed: {_result_error(result)}")
        elif kind == "status":
            result = world.set_status(operation["thing"], operation["value"])
            if not result.ok:
                raise ValueError(f"world setup status failed: {_result_error(result)}")
        elif kind == "reveal":
            result = world.reveal(operation["thing"])
            if not result.ok:
                raise ValueError(f"world setup reveal failed: {_result_error(result)}")
        else:
            raise ValueError(f"unknown world setup operation: {kind}")


def _prepare(group: dict[str, Any], failures: list[dict[str, Any]]):
    base = {**group, "prelude": []}
    state = _prepare_group(base, failures)
    if state is None:
        return None
    try:
        _apply_setup(state, group)
        for index, item in enumerate(group.get("prelude", ()), 1):
            line, spec, target = _prelude_parts(item)
            if target is None and spec is None:
                lowered = line.casefold()
                for prefix in ("go into ", "go to "):
                    if lowered.startswith(prefix):
                        target = line[len(prefix) :].rstrip(".")
                        break
            if target is not None:
                model = _move_model(state, target)
            else:

                def model(request: DraftRequest, value=spec) -> str:
                    if request.kind == "review":
                        return _review_reply()
                    return _raw_reply(value, request)

            result = run_draft_line(state, line, model, line_index=index)
            clarification = result.records and result.records[-1].stop == "clarification"
            if (not result.records or result.records[-1].outcome != "committed") and not clarification:
                failures.append(
                    {
                        "case": group["id"],
                        "line": line,
                        "stop": result.records[-1].stop if result.records else "no_record",
                    }
                )
                return None
    except (KeyError, TypeError, ValueError) as error:
        failures.append({"case": group["id"], "line": "setup", "stop": str(error)})
        return None
    return state


def _addition(request: DraftRequest, group: dict[str, Any]) -> dict[str, Any]:
    here = request.payload["PLACES"]["here"]["name"]
    name = group.get("addition_name", "a fresh trail")
    return {
        "ref": "new1",
        "name": name,
        "kind": "thing",
        "parent": here,
        "description": "A newly noticed detail that may matter here.",
        "role": group.get("addition_role", "lead"),
    }


def _final_reply(request: DraftRequest, group: dict[str, Any]) -> str:
    cue = group["cue"]
    if request.kind == "review":
        return _review_reply()
    if cue == "role":
        return _raw_reply({"additions": [_addition(request, group)]}, request)
    if cue == "promise":
        return _raw_reply({"commitments": [group["commitment"]]}, request)
    if cue == "which_one":
        return _raw_reply({"about": [group["answer_about"]]}, request)
    if cue == "pressure":
        return _raw_reply({"about": group.get("pressure_about", ())}, request)
    return _raw_reply()


def _request_payload(request: DraftRequest) -> tuple[str, str, dict[str, Any]]:
    if request.kind == "review":
        system = "\n".join(request.payload["instructions"])
        data = {key: value for key, value in request.payload.items() if key != "instructions"}
        return system, json.dumps(data, ensure_ascii=False, sort_keys=True), data
    system, user = render_draft(request.payload)
    return system, user, {key: value for key, value in request.payload.items() if key != "instructions"}


def _run_line(
    state,
    group: dict[str, Any],
    command: dict[str, Any],
    sample: int,
    real_requests: list[dict[str, Any]],
) -> dict[str, Any]:
    first_script = group.get("scripted_first") if group["cue"] == "near_miss" else None
    scripted = first_script is not None
    last_draft_request: dict[str, Any] | None = None

    def model(request: DraftRequest) -> str:
        nonlocal scripted, last_draft_request
        if scripted:
            scripted = False
            return _raw_reply(first_script, request)
        system, user, data = _request_payload(request)
        captured = {"system": system, "user": user, "payload": data, "max_tokens": 1024, "kind": request.kind}
        if request.kind != "review":
            last_draft_request = captured
        return _final_reply(request, group)

    line_index, form = line_settings(group, sample)
    with form:
        run_draft_line(copy.deepcopy(state), command["text"], model, line_index=line_index)
    if last_draft_request is None:
        raise RuntimeError(f"no real request captured for {group['id']}/{sample}")
    # A typed line has one emitted request: the final non-scripted draft or
    # repair request. Internal reviews and superseded drafts are engine work,
    # not additional rows in this dry-run proof.
    real_requests.append(last_draft_request)
    return last_draft_request


def line_settings(group: dict[str, Any], sample: int) -> tuple[int, contextlib.AbstractContextManager]:
    """Return the line index and optional request-form context for a test command."""
    rule = group.get("line_rule")
    if rule is None:
        line_index = sample
    elif rule == "own_line":
        line_index = len(group.get("prelude", ())) + 1
    else:
        raise ValueError(f"unknown line_rule: {rule!r}")

    request_form = group.get("request_form")
    if request_form is None:
        form = contextlib.nullcontext()
    elif request_form == "screenplay":
        not_known_yet = group.get("not_known_yet")
        if not isinstance(not_known_yet, list) or not all(isinstance(item, str) for item in not_known_yet):
            raise ValueError("screenplay request_form requires not_known_yet to be a list of strings")
        omit = group.get("omit", [])
        if not isinstance(omit, list) or not all(isinstance(item, str) for item in omit):
            raise ValueError("screenplay omit must be a list of strings")
        valid = {"standing_facts", "already_shown", "not_known_yet"}
        for item in omit:
            if item not in valid:
                raise ValueError(f"unknown screenplay list: {item!r}")
        briefing_omit = group.get("briefing_omit", [])
        if not isinstance(briefing_omit, list) or not all(isinstance(item, str) for item in briefing_omit):
            raise ValueError("screenplay briefing_omit must be a list of strings")
        valid_briefing_lines = {line for lines in BRIEFING_LINES.values() for line in lines}
        for item in briefing_omit:
            if item not in valid_briefing_lines:
                raise ValueError(f"unknown briefing line: {item!r}")
        form = screenplay_form(not_known_yet, omit=omit, briefing_omit=briefing_omit)
    else:
        raise ValueError(f"unknown request_form: {request_form!r}")
    return line_index, form


def run_dry(cases_path: Path, out_dir: Path) -> dict[str, Any]:
    """Run every frozen cue line locally and write its real requests."""

    cases = load_cases(cases_path)
    proof = cases["proof"]
    rows: list[dict[str, Any]] = []
    real_requests: list[dict[str, Any]] = []
    setup_failures: list[dict[str, Any]] = []
    missing_line: list[dict[str, Any]] = []

    for group in cases["groups"]:
        prepared = _prepare(group, setup_failures)
        if prepared is None:
            continue
        for sample in range(1, int(group["samples"]) + 1):
            try:
                request = _run_line(prepared, group, group["commands"][0], sample, real_requests)
            except (KeyError, TypeError, ValueError, RuntimeError) as error:
                setup_failures.append({"case": group["id"], "sample": sample, "stop": str(error)})
                continue
            row = {
                "case": group["id"],
                "cue": group["cue"],
                "proof": proof,
                "sample": sample,
                "system": request["system"],
                "user": request["user"],
                "payload": request["payload"],
                "max_tokens": request["max_tokens"],
            }
            rows.append(row)
            # Closing and pressure cues are recorded by the engine but send no sentence to the model.
            expected = [] if group["cue"] in {"closing", "pressure"} else group["expect_lines"]
            missing = [line for line in expected if line not in request["system"]]
            payload = request["payload"]
            if group["cue"] == "role" and "role" not in json.dumps(
                payload["reply_format"]["additions"], ensure_ascii=False
            ):
                missing.append("reply_format.additions.role")
            for item in missing:
                missing_line.append({"case": group["id"], "sample": sample, "missing": item})

    rows.sort(key=lambda row: (row["case"], row["sample"]))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "payloads.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8"
    )
    summary = {
        "lines": len(rows),
        "requests": len(real_requests),
        "missing_line": missing_line,
        "setup_failures": setup_failures,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the free step 4 cue proofs")
    subparsers = parser.add_subparsers(dest="subcommand", required=True)
    dry_run = subparsers.add_parser("dry-run")
    dry_run.add_argument("--cases", type=Path, required=True)
    dry_run.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.subcommand == "dry-run":
        run_dry(args.cases, args.out)


if __name__ == "__main__":
    main()
