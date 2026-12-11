"""Scene 1A repetition and phone-place test (owner, 2026-12-06).

Every request carries C's two framing lines and the placement text. Arms change only the request text:
base (nothing more), t3 (drop the outline goal after turn 1), t2 (an "Already shown" line after turn 1),
t1 (a memory line on the calendar and photograph rows when the command names them).
Reviews are answered locally with a pass, so only draft requests are billed.

`dry` is free (fake replies, prints the changed request text). `run` is billed and needs an approval file
naming the proof.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
from pathlib import Path

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftRequest
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.step4_live import RefusedToStart, check_approval, remaining
from storygame.runtime.step4_proofs import _prepare_group, _reply, _review_reply
from storygame.runtime.step4_runner import RunnerTransportError, Step4Runner, StopRun, live_transport

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".plans/new-game-plan/step4-run"
LIVE = BASE / "live"
FRAMING = (
    "You are the narrator of an interactive Adventure / Conspiracy Thriller roleplay. Follow the scene provided.",
    "Make the roleplay realistic, with realistic character behaviors, personalities and motivations.",
)
GROUP = {"id": "REPEAT-1A", "story": "continuity-initiative", "scene": "1A", "prelude": []}
PHONE = (
    "Read the text on Josephine's phone.",
    "Look closely at Josephine's phone.",
    "Pick up Josephine's phone.",
    "Check the screen of Josephine's phone.",
)
TURNS = (
    "Search the back door for signs of forced entry.",
    "Inspect the wall calendar carefully.",
    "Study the lake photograph closely.",
    "Read the text on Josephine's phone.",
    "Look closely at the workstation.",
    "Open the drawer.",
    "Check the mug of tea.",
    "Tidy the manuscript pages into a stack.",
)
# Sentences of the scene-1A opening that state Claire's fear; fix 4 leaves them out of turn 1's request.
OPENING_WORRY = (
    " When she read it, her stomach dropped.",
    " Was she hurt? Taken? Gone? Not knowing was the worst of it.",
    " Claire is too frantic to read any of it yet.",
)
ALREADY_SHOWN = "- Already shown: Claire's fear for Josephine was shown in the opening. Do not restate it."
MEMORY = {
    "wall calendar": "Memory: Josephine has kept a paper calendar for as long as Claire has known her.",
    "lake photograph": "Memory: the day it was taken is one of Claire's happiest with Josephine.",
}


def arm_user(arm: str, user: str, command: str, turn: int) -> str:
    """Return the request's user text for an arm (fixes joined with +). `turn` counts from 1."""
    parts = set(arm.split("+"))
    if "t4" in parts and turn == 1:
        for sentence in OPENING_WORRY:
            user = user.replace(sentence, "")
    if "t3" in parts and turn > 1:
        user = re.sub(r"^- Outline goal:.*\n", "", user, flags=re.M)
    if "t2" in parts and turn > 1:
        user = re.sub(r"^(- Known:.*)$", ALREADY_SHOWN + r"\n\1", user, count=1, flags=re.M)
    if "t1" in parts:
        for name, line in MEMORY.items():
            if name.split()[-1] in command.casefold():
                user = re.sub(rf"^(- {re.escape(name)}\..*)$", rf"\1 {line}", user, count=1, flags=re.M)
    return user


def _model(runner: Step4Runner | None, arm: str, state: dict, case: str, sample: int):
    def model(request: DraftRequest) -> str:
        if request.kind == "review":
            return _review_reply()
        system, user = render_draft(request.payload)
        user = arm_user(arm, user, state["command"], state["turn"])
        framing = tuple(line.replace("Conspiracy ", "") for line in FRAMING) if "nc" in arm.split("+") else FRAMING
        system = "\n".join(framing) + "\n" + system
        if runner is None:  # dry run: show the text, answer with a fake reply
            state["seen"].append((system, user))
            return _reply()
        payload = {key: value for key, value in request.payload.items() if key != "instructions"}
        try:
            return runner.send(
                proof=state["proof"], case=case, sample=sample, system=system, user=user, kind="draft", payload=payload
            )
        except RunnerTransportError as error:
            raise RuntimeError(str(error)) from error

    return model


def _replay_model(rows: list[dict]):
    """Serve saved draft replies in order; never reaches the network."""
    queue = [row["narration"] for row in rows]

    def model(request: DraftRequest) -> str:
        if request.kind == "review":
            return _review_reply()
        if not queue:
            raise RuntimeError("replay ran out of saved replies")
        return queue.pop(0)

    return model


def _fresh():
    failures: list = []
    state = _prepare_group(copy.deepcopy(GROUP), failures)
    if state is None:
        raise RuntimeError(f"setup failed: {failures}")
    return state


def play(runner: Step4Runner | None, proof: str, arm: str) -> dict:
    out = {"proof": proof, "arm": arm, "phone": [], "turns": []}
    ctx = {"proof": proof, "command": "", "turn": 0, "seen": []}
    for index, command in enumerate(PHONE, 1):
        ctx.update(command=command, turn=1)
        result = run_draft_line(_fresh(), command, _model(runner, arm, ctx, f"phone-{index}", index), line_index=1)
        record = result.records[-1] if result.records else None
        out["phone"].append(
            {"command": command, "text": getattr(record, "text", None), "stop": getattr(record, "stop", None)}
        )
    state = _fresh()
    for turn, command in enumerate(TURNS, 1):
        ctx.update(command=command, turn=turn)
        result = run_draft_line(state, command, _model(runner, arm, ctx, f"turn-{turn}", turn), line_index=turn)
        record = result.records[-1] if result.records else None
        out["turns"].append(
            {
                "turn": turn,
                "command": command,
                "text": getattr(record, "text", None),
                "stop": getattr(record, "stop", None),
            }
        )
    out["seen"] = ctx["seen"]
    return out


def play_turns(runner: Step4Runner, proof: str, arm: str, saved: Path | None, live_from: int, last: int) -> dict:
    """Replay saved turns before `live_from` for free, then play turns `live_from`..`last` live."""
    by_case: dict[str, list[dict]] = {}
    for line in saved.read_text(encoding="utf-8").splitlines() if saved else ():
        row = json.loads(line)
        by_case.setdefault(row["case"], []).append(row)
    out = {"proof": proof, "arm": arm, "live_from": live_from, "turns": []}
    ctx = {"proof": proof, "command": "", "turn": 0, "seen": []}
    state = _fresh()
    for turn, command in enumerate(TURNS[:last], 1):
        ctx.update(command=command, turn=turn)
        replay = turn < live_from
        model = _replay_model(by_case[f"turn-{turn}"]) if replay else _model(runner, arm, ctx, f"turn-{turn}", turn)
        result = run_draft_line(state, command, model, line_index=turn)
        record = result.records[-1] if result.records else None
        out["turns"].append(
            {
                "turn": turn,
                "command": command,
                "replayed": replay,
                "text": getattr(record, "text", None),
                "stop": getattr(record, "stop", None),
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dry", "run"))
    parser.add_argument("--arm", default="base", help="fixes joined with +: t1 t2 t3 t4 nc")
    parser.add_argument("--proof", default="repeat-base")
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--cap", type=int, default=14)
    parser.add_argument("--saved", type=Path, help="ledger of a finished base run to replay the early turns from")
    parser.add_argument("--live-from", type=int, default=1)
    parser.add_argument("--turns-only", action="store_true", help="play turns 1..last live, no phone lines, no replay")
    parser.add_argument(
        "--over-ceiling-usd",
        type=float,
        help="owner-approved spend bound that replaces the Step 4 ceiling for this run",
    )
    parser.add_argument("--last", type=int, default=8)
    args = parser.parse_args()
    if args.mode == "dry":
        result = play(None, args.proof, args.arm)
        print(json.dumps({"turns": len(result["turns"]), "requests": len(result["seen"])}))
        for _system, user in result["seen"][4:7]:
            print(
                "-----\n"
                + "\n".join(
                    line
                    for line in user.splitlines()
                    if line.startswith(
                        ("- Already", "- Outline", "- wall calendar", "- lake photo", "- Josephine's phone")
                    )
                )
            )
        return
    check_approval(args.approval, args.proof)
    url = os.environ.get("CLOUDFLARE_WORKER_URL")
    if not url:
        raise RefusedToStart("CLOUDFLARE_WORKER_URL is missing")
    ledger = LIVE / f"ledger-{args.proof}.jsonl"
    if ledger.exists() and ledger.stat().st_size:
        raise RefusedToStart("this proof has already run; a rerun needs the owner's word")
    max_requests, max_usd = remaining(LIVE)
    if args.over_ceiling_usd is not None:  # owner, 2026-12-06: "spend what you need to"
        max_requests, max_usd = args.cap, args.over_ceiling_usd
    runner = Step4Runner(
        live_transport(url, os.environ.get("CLOUDFLARE_WORKER_TOKEN", ""), approval_path=args.approval),
        ledger,
        max_requests=min(max_requests, args.cap),
        max_usd=max_usd,
    )
    stopped = None
    try:
        if args.saved or args.turns_only:
            result = play_turns(runner, args.proof, args.arm, args.saved, args.live_from, args.last)
        else:
            result = play(runner, args.proof, args.arm)
    except (StopRun, RuntimeError) as error:
        stopped = str(error)
        result = {"stopped": stopped}
    (LIVE / f"repeat-{args.proof}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({"requests": runner.requests_made, "usd": round(runner.spent_usd, 4), "stopped": stopped}))


if __name__ == "__main__":
    main()
