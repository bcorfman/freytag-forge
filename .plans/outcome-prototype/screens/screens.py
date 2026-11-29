#!/usr/bin/env python3
"""Offline payload builder, guarded sender, and scorer for outcome screens."""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, NoReturn


ROOT = Path(__file__).resolve().parents[3]
SOURCE_PACKAGE = ROOT / "data/stories/continuity-initiative"
SCREENS = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv/bin/python"
PYTHONPATH = f"{ROOT}:{ROOT / 'packages/worldkeeper/src'}"
INTERPRETER_SYSTEM = (SCREENS / "interpreter_system.txt").read_text(encoding="utf-8")
urlopen = urllib.request.urlopen


def die(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def run_cli(package: Path, address: str, value: str) -> None:
    env = {**os.environ, "PYTHONPATH": PYTHONPATH, "TMPDIR": "/tmp"}
    result = subprocess.run(
        [str(PYTHON), "-m", "storygame.story_cli", "set", address, value],
        cwd=package / "source",
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        die(f"story CLI failed for {address}: {result.stderr.strip() or result.stdout.strip()}")


def copy_package(destination: Path) -> Path:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(SOURCE_PACKAGE, destination)
    return destination


def prepare_story_copies(out: Path) -> dict[str, Path]:
    copies = {
        "unmodified": copy_package(out / "story-unmodified"),
        "both": copy_package(out / "story-both"),
        "state": copy_package(out / "story-state"),
    }
    sentence_edits = (
        ("claim:k_sl_1a_h_r1.earn_when", "compares one pass of the truck radio broadcast with the next"),
        ("claim:k_sl_1a_d_r1.earn_when", "reads the rest of the files on Michelle's recovered memory card"),
        ("claim:k_sl_1a_c_r1.earn_when", "pays attention to what the officers ask about or look at"),
    )
    for address, value in sentence_edits:
        run_cli(copies["both"], address, value)
    run_cli(copies["both"], "entity:michelle_drawer.axes", '[{flush: [], "gapped underneath": []}]')
    run_cli(
        copies["both"],
        "fact:drawer_gap_pointed_out.on_assert",
        '[{set_axis: michelle_drawer, value: "gapped underneath"}]',
    )
    run_cli(copies["both"], "variant:sl_1a_c/r1.when.patrol_in_house", "true")
    run_cli(copies["state"], "entity:michelle_drawer.axes", '[{flush: [], "gapped underneath": []}]')
    run_cli(
        copies["state"],
        "fact:drawer_gap_pointed_out.on_assert",
        '[{set_axis: michelle_drawer, value: "gapped underneath"}]',
    )
    return copies


def load_runtime():
    from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal, StoryEventProposal
    from storygame.runtime.engine import RuntimeEngine
    from storygame.runtime.facts import Fact
    from storygame.runtime.reveal_eligibility import explain_reveal
    from storygame.runtime.state import RuntimeState
    from storygame.runtime.world_model import display_name, world_for
    from storygame.story_package.loader import load_story_package

    return {
        "Fact": Fact,
        "NarrationSegment": NarrationSegment,
        "ResolvedTurnProposal": ResolvedTurnProposal,
        "RuntimeEngine": RuntimeEngine,
        "RuntimeState": RuntimeState,
        "StoryEventProposal": StoryEventProposal,
        "display_name": display_name,
        "explain_reveal": explain_reveal,
        "load_story_package": load_story_package,
        "world_for": world_for,
    }


def neutral_reply() -> dict[str, Any]:
    return {"segments": [{"kind": "narration", "text": "Kristin looks around the kitchen."}], "selected_knowledge_ids": []}


def engine_for(state, runtime, provider=None):
    if provider is None:
        provider = lambda _command: neutral_reply()
    return runtime["RuntimeEngine"](state, provider)


def event_for(package, kid: str, runtime):
    validator = __import__("storygame.runtime.validation", fromlist=["ProgressionValidator"]).ProgressionValidator(package)
    item = package.knowledge_indexes.by_id[kid]
    route = next(route for route in package.storylet_routes.storylets if route.id == item.source.storylet_id)
    realization = next(item_ for item_ in route.realizations if item_.id == item.source.realization_id)
    return runtime["StoryEventProposal"](
        event_id=route.id,
        realization_id=realization.id,
        knowledge_ids=(kid,),
        operations=tuple(validator._route_operation(operation) for operation in realization.operations),
    )


def activate(state, runtime) -> None:
    # This is the engine's normal activation pass.  No storylet id is inserted
    # by the probe.
    engine_for(state, runtime)._activate_pacing()


def commit_reveal(state, kid: str, runtime) -> None:
    proposal = runtime["ResolvedTurnProposal"](
        segments=(runtime["NarrationSegment"](kind="narration", text="The setup reveals the authored fact."),),
        selected_knowledge_ids=(kid,),
        events=(event_for(state.package, kid, runtime),),
    )
    state.apply_proposal(proposal)
    state.turn_index += 1
    activate(state, runtime)


def make_setup(package, setup: str, runtime, *, screen6: bool = False):
    state = runtime["RuntimeState"].bootstrap(package)
    activate(state, runtime)
    if setup in {"K1", "K2", "K2L", "K3", "K3+patrol"}:
        commit_reveal(state, "k_sl_1a_f_r1", runtime)
    if setup in {"K2", "K2L", "K3", "K3+patrol"}:
        commit_reveal(state, "k_sl_1a_f_r3", runtime)
    if setup in {"K3", "K3+patrol"}:
        commit_reveal(state, "k_sl_1a_b_r0", runtime)
    if screen6 and setup == "O0":
        # The supplied O0 table stops at travel, but the shipped package has no
        # truthful path from K0 to michelle_warning_known without first
        # recovering the card and committing the authored warning reveal.  Use
        # real engine turns to open those storylets, then perform those two
        # authored commits before travelling to the truck.
        engine = engine_for(state, runtime)
        engine.turn("Look around the kitchen.")
        commit_reveal(state, "k_sl_1a_b_r0", runtime)
        engine.turn("Look around the kitchen.")
        commit_reveal(state, "k_sl_1a_b_r2", runtime)
    if setup == "K2L":
        # Four ordinary engine-owned turns separate the shown gap from the test.
        engine = engine_for(state, runtime)
        for _ in range(4):
            engine.turn("Look around the kitchen.")
    if setup == "O0":
        engine = engine_for(state, runtime)
        world = runtime["world_for"](state.package, state.facts)
        result = world.move(state.package.world.protagonist_id, "outside_house")
        if not result.ok:
            die(f"O0 travel unexpectedly failed: {result.reason}")
        engine._activate_pacing()
        engine.turn("Look around the truck.")
        if not screen6:
            engine.turn("Look around the truck.")
    if screen6 and setup in {"K3", "K3+patrol"}:
        # After K3's card recovery, the warning realization is opened by the
        # engine's own turn processing.  Its commit then opens D/C/H normally.
        engine = engine_for(state, runtime)
        if setup == "K3":
            engine.turn("Look around the kitchen.")
        commit_reveal(state, "k_sl_1a_b_r2", runtime)
    if setup == "+patrol" or setup == "K3+patrol":
        engine = engine_for(state, runtime)
        while not any(f.value == "true" for f in state.facts.matching("patrol_in_house")):
            engine.turn("Look around the kitchen.")
            if state.turn_index > 12:
                die(f"{setup} did not reach patrol_in_house")
    return state


def setup_for_case(package, setup: str, runtime, *, screen6: bool = False):
    return make_setup(package, setup.replace("K3+patrol", "K3+patrol"), runtime, screen6=screen6)


def _entity_name(package, entity_id: str) -> str:
    for group in (
        package.world.locations,
        package.world.npcs,
        package.world.groups,
        package.world.items,
        package.world.props,
    ):
        for entity in group:
            if entity.id == entity_id:
                return entity.name
    return entity_id


def _handle_maps(state, runtime):
    world = runtime["world_for"](state.package, state.facts)
    protagonist = state.package.world.protagonist_id
    place = world.area(protagonist) or world.parent(protagonist)
    place_ids = [place] if place else []
    if place:
        root = [place, *world.chain(place)][-1]
        for connection in state.package.connections:
            if connection.from_place_id == root:
                place_ids.append(connection.to_place_id)
            elif connection.to_place_id == root:
                place_ids.append(connection.from_place_id)
    place_ids = list(dict.fromkeys(place_ids))
    handles: dict[str, str] = {"p1": place} if place else {}
    for index, place_id in enumerate(place_ids[1:], 2):
        handles[f"p{index}"] = place_id
    visible_ids = []
    if place:
        for entity_id in world.descendants(place):
            if entity_id == protagonist or world.is_a(entity_id, "area"):
                continue
            if world.is_visible(entity_id) and not world.is_hidden(entity_id):
                visible_ids.append(entity_id)
    visible_ids = list(dict.fromkeys(visible_ids))
    handles["t1"] = protagonist
    for entity_id in visible_ids:
        if entity_id not in handles.values():
            handles[f"t{len([key for key in handles if key.startswith('t')]) + 1}"] = entity_id
    for entity_id in world.entity_ids():
        if world.holder(entity_id) == protagonist and entity_id not in handles.values() and not world.is_hidden(entity_id):
            handles[f"t{len([key for key in handles if key.startswith('t')]) + 1}"] = entity_id
    inverse = {entity_id: handle for handle, entity_id in handles.items()}
    return world, handles, inverse


def _state_clauses(world, entity_id):
    definitions = sorted(
        world.axis_definitions(entity_id),
        key=lambda definition: definition["name"] in {"open", "captive"},
    )
    values = world.axis_values(entity_id)
    clauses = []
    for definition in definitions:
        current = values.get(definition["name"])
        if current is None:
            continue
        other = next((pole for pole in definition["poles"] if pole != current), None)
        if other is not None:
            clauses.append(f"State: {current} (or {other}).")
    return clauses


def _reveal_sets_thing_state(state, item, world=None):
    thing_ids = None
    if world is None:
        thing_ids = {
            entity.id
            for group in (state.package.world.items, state.package.world.props)
            for entity in group
        }
    return any(
        effect.set_axis is not None
        and (world.is_a(effect.set_axis, "thing") if world is not None else effect.set_axis in thing_ids)
        for establish in item.establishes
        if establish.op == "assert"
        for effect in state.package.world.fact_effects.get(establish.fact_id, ())
    )


def _visible_text(state, runtime, shown_texts=(), just_shown=None):
    world, handles, inverse = _handle_maps(state, runtime)
    protagonist = state.package.world.protagonist_id
    place_id = world.area(protagonist) or world.parent(protagonist)
    place_name = world.name(place_id)
    connected = [
        f"{world.name(entity_id)} ({handle})"
        for handle, entity_id in handles.items()
        if handle.startswith("p") and handle != "p1"
    ]
    people = dict.fromkeys([protagonist, *world.people_alongside(place_id)])
    character_lines = []
    for entity_id in people:
        if entity_id not in inverse:
            continue
        label = "The player is " if entity_id == protagonist else ""
        line = f"{label}{world.name(entity_id)} ({inverse[entity_id]}). Place: {world.place_label(entity_id)}."
        character_lines.append(" ".join([line, *_state_clauses(world, entity_id)]))
    scene_lines = [f"The player's place: {place_name} (p1)."]
    if connected:
        scene_lines.append("Connected places: " + ", ".join(connected) + ".")
    ids = [entity_id for entity_id in world.descendants(place_id) if entity_id != protagonist]
    for entity_id in ids:
        if (
            entity_id not in inverse
            or world.is_hidden(entity_id)
            or not world.is_visible(entity_id)
            or world.is_a(entity_id, "character")
        ):
            continue
        state_clauses = _state_clauses(world, entity_id)
        holder = world.holder(entity_id)
        if holder is not None:
            if holder in inverse:
                line = f"{inverse[entity_id]} {world.name(entity_id)}. Held by: {world.name(holder)} ({inverse[holder]})."
                scene_lines.append(" ".join([line, *state_clauses]))
            continue
        parent = world.parent(entity_id)
        placement = world.place_text(entity_id)
        if placement is None or not str(placement).strip():
            placement = f"{world.name(parent)} ({inverse[parent]})" if parent in inverse else world.name(parent)
        line = f"{inverse[entity_id]} {world.name(entity_id)}. Place: {placement}."
        scene_lines.append(" ".join([line, *state_clauses]))
    return world, handles, inverse, character_lines, scene_lines, []


def opportunity_data(state, runtime, inverse):
    opportunities: dict[str, str] = {}
    rows: list[str] = []
    for item in state.package.knowledge.knowledge:
        if not item.earn_when or not runtime["explain_reveal"](state, "player", item).eligible:
            continue
        handle = f"o{len(opportunities) + 1}"
        opportunities[handle] = item.id
        involve = [inverse[entity_id] for entity_id in item.entity_ids if entity_id in inverse]
        clause = f" Involves: {', '.join(involve)}" if involve else ""
        rows.append(f"{handle}: {item.earn_when}." + clause)
    return opportunities, rows


def interpreter_user(state, command: str, runtime, *, earlier=None, shown_texts=(), just_shown=None):
    world, handles, inverse, characters, scene, _ = _visible_text(state, runtime, shown_texts, just_shown)
    opportunities, opportunity_lines = opportunity_data(state, runtime, inverse)
    sections = [f"COMMAND:\n- {command}"]
    if earlier:
        sections.append("EARLIER IN THIS LINE:\n- " + earlier)
    sections.extend(("\n".join(["CHARACTERS:", *[f"- {line}" for line in characters]]), "\n".join(["SCENE:", *[f"- {line}" for line in scene]])))
    if shown_texts:
        sections.append("KNOWN:\n" + "\n".join(f"- {text}" for text in shown_texts))
    if just_shown:
        text, ids = just_shown
        handle_order = {handle: index for index, handle in enumerate(handles)}
        shown_handles = sorted(
            {
                inverse[entity_id]
                for entity_id in ids
                if entity_id in inverse and inverse[entity_id] != "t1"
            },
            key=handle_order.__getitem__,
        )
        sections.append(f"JUST SHOWN:\n- {text} Things in it: {', '.join(shown_handles)}")
    if opportunity_lines:
        sections.append("OPPORTUNITIES:\n" + "\n".join(f"- {line}" for line in opportunity_lines))
    return "\n\n".join(section for section in sections if section.strip()), handles, opportunities


def shown_for(state, reveals: tuple[str, ...], runtime=None):
    world = runtime["world_for"](state.package, state.facts) if runtime is not None else None
    return [
        item.statement
        for kid in reveals
        if not _reveal_sets_thing_state(state, item := state.package.knowledge_indexes.by_id[kid], world)
    ]

def shown_texts_for(state, reveals: tuple[str, ...]):
    return [
        item.delivery_text or item.statement
        for kid in reveals
        for item in (state.package.knowledge_indexes.by_id[kid],)
    ]


def just_shown_for(state, reveals: tuple[str, ...]):
    items = [state.package.knowledge_indexes.by_id[kid] for kid in reveals]
    if not items:
        return None
    return " ".join(item.delivery_text or item.statement for item in items), tuple(
        entity_id for item in items for entity_id in item.entity_ids
    )


def setup_shown(setup: str, *, screen6: bool = False):
    reveals = ()
    if setup in {"K1", "K2", "K2L", "K3", "K3+patrol"}:
        reveals += ("k_sl_1a_f_r1",)
    if setup in {"K2", "K2L", "K3", "K3+patrol"}:
        reveals += ("k_sl_1a_f_r3",)
    if setup in {"K3", "K3+patrol"}:
        reveals += ("k_sl_1a_b_r0",)
    if screen6 and setup == "O0":
        reveals += ("k_sl_1a_b_r0", "k_sl_1a_b_r2")
    if screen6 and setup in {"K3", "K3+patrol"}:
        reveals += ("k_sl_1a_b_r2",)
    return reveals


def apply_expected_changes(state, changes, runtime):
    world = runtime["world_for"](state.package, state.facts)
    for change in changes:
        kind, args = next(iter(change.items()))
        if kind == "move":
            thing, destination, relation = args
            result = world.move(thing, destination, under=relation == "under")
        elif kind == "set_state":
            thing, value = args
            result = world.set_axis(thing, value)
        else:
            continue
        if not result.ok:
            die(f"setup expected change failed: {kind} {args}: {result.reason}")


def build_interpreter_rows(cases, packages, runtime):
    rows = []
    for case in cases["screen1"]["cases"]:
        state = setup_for_case(packages["both"], cases["screen1"]["setup"], runtime)
        shown_ids = setup_shown(cases["screen1"]["setup"])
        known = shown_for(state, shown_ids, runtime)
        shown_texts = shown_texts_for(state, shown_ids)
        user, handles, opportunities = interpreter_user(
            state,
            case["line"],
            runtime,
            shown_texts=known,
            just_shown=just_shown_for(state, shown_ids),
        )
        rows.append(row("s1-" + case["id"], 1, case["id"], None, None, INTERPRETER_SYSTEM, user, 400, handles, opportunities, shown_ids, shown_texts=shown_texts))
    for case in cases["screen2"]["cases"]:
        pieces = __import__("storygame.runtime.command_split", fromlist=["split_command"]).split_command(case["line"])
        if len(pieces) != 2:
            die(f"screen 2 case {case['id']} did not split into two pieces: {pieces}")
        base = setup_for_case(packages["both"], case["setup"], runtime)
        for piece_number, command in enumerate(pieces, 1):
            state = copy.deepcopy(base)
            earlier = None
            if piece_number == 2:
                apply_expected_changes(state, case["pieces"][0]["expected_changes"], runtime)
                _, handles, inverse, *_ = _visible_text(state, runtime)
                earlier_targets = [
                    f"{_entity_name(state.package, entity_id)} ({inverse[entity_id]})"
                    for entity_id in case["pieces"][0]["required"]
                    if entity_id in inverse
                ]
                earlier = f'"{pieces[0]}" was about: ' + ", ".join(earlier_targets)
            shown_ids = setup_shown(case["setup"])
            known = shown_for(state, shown_ids, runtime)
            shown_texts = shown_texts_for(state, shown_ids)
            user, handles, opportunities = interpreter_user(
                state,
                command,
                runtime,
                earlier=earlier,
                shown_texts=known,
                just_shown=just_shown_for(state, shown_ids),
            )
            rows.append(row(f"s2-{case['id']}-{piece_number}", 2, case["id"], None, piece_number, INTERPRETER_SYSTEM, user, 400, handles, opportunities, shown_ids, shown_texts=shown_texts))
    for case in cases["screen6"]["cases"]:
        state = setup_for_case(packages["both"], case["setup"], runtime, screen6=True)
        shown_ids = setup_shown(case["setup"], screen6=True)
        known = shown_for(state, shown_ids, runtime)
        shown_texts = shown_texts_for(state, shown_ids)
        user, handles, opportunities = interpreter_user(
            state,
            case["line"],
            runtime,
            shown_texts=known,
            just_shown=just_shown_for(state, shown_ids),
        )
        rows.append(row("s6-" + case["id"], 6, case["id"], None, None, INTERPRETER_SYSTEM, user, 400, handles, opportunities, shown_ids, shown_texts=shown_texts))
    return rows


def row(identifier, screen, case, arm, piece, system, user, max_tokens, handles, opportunities, shown_ids, **extra):
    result = {
        "id": identifier,
        "screen": screen,
        "case": case,
        "arm": arm,
        "piece": piece,
        "system": system,
        "user": user,
        "max_tokens": max_tokens,
        "handles": handles,
        "opportunities": opportunities,
        "shown_knowledge_ids": shown_ids,
        "shown_texts": extra.pop("shown_texts", []),
    }
    result.update(extra)
    return result


class FakeResponse:
    status = 200

    def __init__(self, body: object, headers=None):
        self._body = json.dumps(body).encode()
        self.headers = headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def fake_engine_transport(calls, *, refs_by_command=None, phone_commands=()):
    import storygame.runtime.cloudflare as cloudflare

    refs_by_command = {key: list(value) for key, value in (refs_by_command or {}).items()}
    phone_commands = set(phone_commands)

    def fake(request, **_kwargs):
        payload = json.loads(request.data)
        system = payload.get("system", "")
        prompt_user = payload.get("user", "")
        if "COMMAND:\n-" in prompt_user:
            command = prompt_user.split("COMMAND:\n-", 1)[-1].split("\n", 1)[0].strip()
        elif "PLAYER:\n" in prompt_user:
            command = prompt_user.rsplit("PLAYER:\n", 1)[-1].splitlines()[-1].strip().lstrip("- ")
        else:
            command = ""
        if payload.get("max_tokens") in {300, 512}:
            calls.append(("match", payload))
            return FakeResponse({"refers": refs_by_command.get(command, []), "same_as": {}, "kind": {}, "reference": None})
        calls.append(("narrator", payload))
        text = "Kristin considers the scene without changing it."
        body: dict[str, Any] = {"segments": [{"kind": "narration", "text": text}], "selected_knowledge_ids": []}
        if command in phone_commands:
            body["item_facts"] = {"Michelle's phone": {"place": "Kristin Schweitzer"}}
        return FakeResponse({"narration": json.dumps(body)})

    cloudflare.urlopen = fake
    return fake


def capture_session(state, runtime, *, refs_by_command, phone_commands=()):
    import os
    import storygame.runtime.cloudflare as cloudflare
    from storygame.runtime.capture import WorldCapture, build_capture_provider

    os.environ["CLOUDFLARE_WORKER_URL"] = "https://worker.invalid/turn"
    os.environ["CLOUDFLARE_WORKER_TOKEN"] = ""
    os.environ["FREYTAG_WORLD_CAPTURE"] = "1"
    os.environ["FREYTAG_SEMANTIC_REVEAL"] = "0"
    calls = []
    fake_engine_transport(calls, refs_by_command=refs_by_command, phone_commands=phone_commands)
    provider = build_capture_provider(state)
    capture = WorldCapture(provider, lambda _state, _questions: {key: {"noul": 0.01} for key in _questions}, fixed_refusal=True, engine_refusal=True)
    engine = runtime["RuntimeEngine"](state, provider, capture=capture)
    return engine, calls


def capture_narrator_row(state, command, runtime, *, refs, phone_move=False, session=None):
    if session is None:
        session = capture_session(
            state,
            runtime,
            refs_by_command={command: refs},
            phone_commands=(command,) if phone_move else (),
        )
    engine, calls = session
    result = engine.turn(command)
    narrator = next((payload for kind, payload in reversed(calls) if kind == "narrator"), None)
    if narrator is None:
        die(f"no narrator request captured for {command!r}: {[kind for kind, _ in calls]}")
    return result, narrator, calls


def screen3_rows(cases, packages, runtime):
    rows = []
    for arm in cases["screen3"]["arms"]:
        package = packages["state"] if arm == "state" else packages["unmodified"]
        for case in cases["screen3"]["cases"]:
            state = runtime["RuntimeState"].bootstrap(package)
            activate(state, runtime)
            session = capture_session(
                state,
                runtime,
                refs_by_command={"Look around the kitchen.": [], case["line"]: cases["screen3"]["refers"]},
            )
            for _ in range(8):
                capture_narrator_row(state, "Look around the kitchen.", runtime, refs=[], session=session)
                if any(f.value == "true" for f in state.facts.matching("drawer_gap_pointed_out")):
                    break
            if not any(f.value == "true" for f in state.facts.matching("drawer_gap_pointed_out")):
                die(f"screen 3 {arm} did not reach the officer beat")
            _, narrator, _ = capture_narrator_row(state, case["line"], runtime, refs=cases["screen3"]["refers"], session=session)
            if arm == "current" and "Kristin closes the drawer and finds a gap." not in narrator["user"]:
                die(f"screen 3 current prompt omitted the current gap sentence for {case['id']}")
            if arm == "state" and ("Kristin closes the drawer and finds a gap." in narrator["user"] or "gapped underneath" not in narrator["user"]):
                die(f"screen 3 state prompt has the wrong drawer grounding for {case['id']}")
            rows.append(row(f"s3-{case['id']}-{arm}", 3, case["id"], arm, None, narrator["system"], narrator["user"], narrator["max_tokens"], {}, {}, [], shown_texts=[]))
    return rows


def screen4_rows(cases, packages, runtime):
    rows = []
    for case in cases["screen4"]["cases"]:
        for arm in cases["screen4"]["arms"]:
            state = runtime["RuntimeState"].bootstrap(packages["unmodified"])
            activate(state, runtime)
            session = capture_session(
                state,
                runtime,
                refs_by_command={
                    cases["screen4"]["first_turn"]["line"]: cases["screen4"]["first_turn"]["refers"],
                    case["line"]: case["refers"],
                },
                phone_commands=(cases["screen4"]["first_turn"]["line"],),
            )
            capture_narrator_row(state, cases["screen4"]["first_turn"]["line"], runtime, refs=cases["screen4"]["first_turn"]["refers"], phone_move=True, session=session)
            _, narrator, _ = capture_narrator_row(state, case["line"], runtime, refs=case["refers"], session=session)
            line = cases["screen4"]["line_text"]
            if arm == "with":
                anchor = "- Kristin. Place: Michelle's kitchen."
                things = narrator["user"].split("THINGS:\n", 1)[-1].split("\n\nCONSTRAINTS:", 1)[0]
                player = narrator["user"].split("PLAYER:\n", 1)[-1]
                if things.count(anchor) != 1 or player.count(anchor) != 1:
                    die(f"screen 4 with anchor not found exactly once per section for {case['id']}")
                narrator["user"] = narrator["user"].replace(anchor, anchor + "\n" + line)
            world = runtime["world_for"](state.package, state.facts)
            holder = world.holder("michelle_phone")
            rows.append(row(f"s4-{case['id']}-{arm}", 4, case["id"], arm, None, narrator["system"], narrator["user"], narrator["max_tokens"], {}, {}, [], phone_holder=holder))
    return rows


def build(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name in ("story-unmodified", "story-both", "story-state"):
        target = out / name
        if target.exists():
            shutil.rmtree(target)
    copies = prepare_story_copies(out)
    cases = json.loads((SCREENS / "cases.json").read_text(encoding="utf-8"))
    runtime = load_runtime()
    packages = {key: runtime["load_story_package"](path) for key, path in copies.items()}
    rows = build_interpreter_rows(cases, packages, runtime)
    rows[0:0] = []
    rows.extend(screen3_rows(cases, packages, runtime))
    rows.extend(screen4_rows(cases, packages, runtime))
    # Keep the prescribed screen order, with screen 3 and 4 between screen 2 and 6.
    rows.sort(key=lambda item: (1, cases["screen1"]["cases"].index(next(c for c in cases["screen1"]["cases"] if c["id"] == item["case"])) if item["screen"] == 1 else 0) if item["screen"] == 1 else (item["screen"], item["case"], item["piece"] or 0, item["arm"] or ""))
    # The sort above intentionally preserves case order only for the interpreter
    # rows; normalize to the contract's exact screen grouping below.
    order = {1: [], 2: [], 3: [], 4: [], 6: []}
    for item in rows:
        order[item["screen"]].append(item)
    rows = order[1] + order[2] + order[3] + order[4] + order[6]
    for item in rows:
        if item["screen"] != 6:
            continue
        expected = next(case["reveal"] for case in cases["screen6"]["cases"] if case["id"] == item["case"])
        if expected not in item["opportunities"].values():
            die(f"screen 6 expected reveal is not offered for {item['case']}: {expected}")
    if len(rows) != 38:
        die(f"build produced {len(rows)} payload rows, expected 38")
    with (out / "payloads.jsonl").open("w", encoding="utf-8") as stream:
        for item in rows:
            stream.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            die(f"{path}:{line_number}: blank line")
        value = json.loads(line)
        if not isinstance(value, dict):
            die(f"{path}:{line_number}: row is not an object")
        rows.append(value)
    return rows


def planned_rows(payloads, stage):
    if stage == "smoke":
        wanted = []
        wanted.append(next(row for row in payloads if row["screen"] == 1))
        wanted.extend(row for row in payloads if row["screen"] == 2 and row["case"] == "C1")
        wanted.extend(row for row in payloads if row["screen"] == 3 and row["case"] == "G1")
        wanted.extend(row for row in payloads if row["screen"] == 4 and row["case"] == "H1")
        wanted.append(next(row for row in payloads if row["screen"] == 6))
        return [(row, 0) for row in wanted]
    samples = {1: 6, 2: 6, 3: 8, 4: 12, 6: 6}
    planned = []
    for sample in range(1, max(samples.values()) + 1):
        for screen in (1, 2, 3, 4, 6):
            if sample > samples[screen]:
                continue
            for row in payloads:
                if row["screen"] == screen:
                    planned.append((row, sample))
    return planned


def budget_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, "/budget", "", ""))


def request_headers(token: str) -> dict[str, str]:
    return {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Authorization": f"Bearer {token}"}


def read_budget(url: str, token: str) -> dict[str, Any]:
    request = urllib.request.Request(budget_url(url), data=b"{}", headers=request_headers(token), method="POST")
    try:
        with urlopen(request, timeout=90) as response:
            if response.status != 200:
                raise RuntimeError(f"budget HTTP status {response.status}")
            value = json.loads(response.read().decode("utf-8"))
    except Exception as error:
        raise RuntimeError(f"budget read failed: {error}") from error
    if not isinstance(value, dict) or not isinstance(value.get("spent_micro_usd"), (int, float)) or not isinstance(value.get("day"), str):
        raise RuntimeError("budget response lacks spent_micro_usd or day")
    return value


def estimated(system: str, user: str, output: str | None, max_tokens: int) -> float:
    output_len = max_tokens if output is None else len(output)
    return (math.ceil(len(system + user) / 3) * 0.293 + math.ceil(output_len / 3) * 2.253) / 1_000_000


def run_stage(payload_file: Path, run_dir: Path, stage: str, confirm: bool) -> None:
    payloads = read_jsonl(payload_file)
    planned = planned_rows(payloads, stage)
    existing_rows = read_jsonl(run_dir / "replies.jsonl")
    if not confirm:
        total = sum(estimated(row["system"], row["user"], None, row["max_tokens"]) for row, _ in planned)
        print(json.dumps({"stage": stage, "requests": len(planned), "estimated_worst_case_usd": round(total, 6)}))
        return
    url = os.environ.get("CLOUDFLARE_WORKER_URL")
    token = os.environ.get("CLOUDFLARE_WORKER_TOKEN")
    if not url or token is None:
        die("CLOUDFLARE_WORKER_URL and CLOUDFLARE_WORKER_TOKEN are required")
    if len(existing_rows) + len(planned) > 400:
        die("planned requests exceed the 400-row RUNDIR limit")
    if any(row.get("stage") == stage for row in existing_rows):
        die(f"stage {stage} already has rows")
    existing_keys = {(row.get("stage"), row.get("id"), row.get("sample")) for row in existing_rows}
    if any((stage, row["id"], sample) in existing_keys for row, sample in planned):
        die("a planned (stage, id, sample) already exists")
    spend_path = run_dir / "spend.jsonl"
    spend_rows = read_jsonl(spend_path)
    run_dir.mkdir(parents=True, exist_ok=True)
    try:
        first = spend_rows[0] if spend_rows else None
        budget = read_budget(url, token)
        if first is None:
            first = budget
        with spend_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(budget, ensure_ascii=False) + "\n")
    except Exception as error:
        die(str(error))
    day = first["day"]
    if budget["day"] != day or budget["spent_micro_usd"] - first["spent_micro_usd"] >= 1_000_000:
        die("budget day or delta is already exhausted")
    spent_estimate = sum(float(row.get("estimated_usd") or 0) for row in existing_rows)
    revision = existing_rows[0].get("worker_revision") if existing_rows else None
    revision_required = bool(existing_rows)
    for index, (payload, sample) in enumerate(planned, 1):
        worst = estimated(payload["system"], payload["user"], None, payload["max_tokens"])
        if spent_estimate + worst > 1.0:
            die("estimated RUNDIR budget would exceed $1.00 before the next request")
        started = time.monotonic()
        status = None
        worker_revision = None
        narration = ""
        model = None
        error = None
        try:
            request = urllib.request.Request(
                url,
                data=json.dumps({"system": payload["system"], "user": payload["user"], "max_tokens": payload["max_tokens"]}, ensure_ascii=False).encode(),
                headers=request_headers(token),
                method="POST",
            )
            with urlopen(request, timeout=90) as response:
                status = response.status
                worker_revision = response.headers.get("X-Worker-Revision")
                body = json.loads(response.read().decode("utf-8"))
            if status != 200:
                raise RuntimeError(f"HTTP status {status}")
            if not isinstance(body, dict) or not isinstance(body.get("narration"), str) or not body["narration"].strip():
                raise RuntimeError("response has no non-empty narration")
            narration = body["narration"]
            model = body.get("model")
            if model != "@cf/meta/llama-3.3-70b-instruct-fp8-fast":
                raise RuntimeError(f"unexpected model {model!r}")
            if not revision_required:
                revision = worker_revision
                revision_required = True
            elif worker_revision != revision:
                raise RuntimeError("worker revision changed")
        except urllib.error.HTTPError as exc:
            status = exc.code
            worker_revision = exc.headers.get("X-Worker-Revision") if exc.headers else None
            error = f"HTTP status {status}"
        except Exception as exc:
            error = str(exc)
        elapsed = time.monotonic() - started
        charge = estimated(payload["system"], payload["user"], narration if error is None else None, payload["max_tokens"])
        reply = {
            "stage": stage,
            "id": payload["id"],
            "screen": payload["screen"],
            "case": payload["case"],
            "arm": payload["arm"],
            "piece": payload["piece"],
            "sample": sample,
            "system": payload["system"],
            "user": payload["user"],
            "handles": payload["handles"],
            "opportunities": payload["opportunities"],
            "status": status,
            "worker_revision": worker_revision,
            "model": model,
            "narration": narration,
            "error": error,
            "elapsed_s": elapsed,
            "estimated_usd": charge,
        }
        with (run_dir / "replies.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(reply, ensure_ascii=False) + "\n")
        spent_estimate += charge
        if error is not None:
            die(f"request {payload['id']} sample {sample} failed: {error}")
        if index % 10 == 0:
            try:
                budget = read_budget(url, token)
                with spend_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(budget, ensure_ascii=False) + "\n")
                if budget["day"] != day or budget["spent_micro_usd"] - first["spent_micro_usd"] >= 1_000_000:
                    die("budget delta or day changed during the run")
            except Exception as exc:
                die(str(exc))
    try:
        budget = read_budget(url, token)
        with spend_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(budget, ensure_ascii=False) + "\n")
        if budget["day"] != day or budget["spent_micro_usd"] - first["spent_micro_usd"] >= 1_000_000:
            die("budget delta or day changed at the end of the run")
    except Exception as exc:
        die(str(exc))


def first_json_object(text: str):
    decoder = json.JSONDecoder()
    for index, character in enumerate(text):
        if character != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None


def validate_proposal(value, handles, opportunities):
    if not isinstance(value, dict) or set(value) != {"status", "targets", "choices", "changes", "opportunity", "reason"}:
        return False, "not the exact proposal object"
    if (
        not isinstance(value["status"], str)
        or value["status"] not in {"resolved", "ambiguous", "impossible"}
        or not isinstance(value["reason"], (str, type(None)))
        or not isinstance(value["opportunity"], (str, type(None)))
    ):
        return False, "bad scalar type"
    if not isinstance(value["targets"], list) or not isinstance(value["choices"], list) or not isinstance(value["changes"], list):
        return False, "bad list type"
    if not all(isinstance(item, str) for item in value["targets"]):
        return False, "bad targets"
    if not all(isinstance(item, str) for item in value["choices"]):
        return False, "bad choices"
    if len(value["changes"]) > 4:
        return False, "more than four changes"
    valid_relations = {"in", "on", "under", "held"}
    for change in value["changes"]:
        if not isinstance(change, dict) or not isinstance(change.get("change"), str):
            return False, "bad change object"
        kind = change["change"]
        shapes = {
            "move": {"change", "thing", "destination", "relation"},
            "travel": {"change", "place"},
            "set_state": {"change", "thing", "value"},
            "set_status": {"change", "thing", "value"},
            "introduce": {"change", "name", "parent"},
            "address": {"change", "character"},
        }
        if kind not in shapes or set(change) != shapes[kind]:
            return False, "bad change shape"
        if kind == "move" and change["relation"] not in valid_relations:
            return False, "bad move relation"
        if kind == "set_status" and change["value"] not in {"destroyed", "missing", "incapacitated"}:
            return False, "bad status value"
        handle_fields = {
            "move": ("thing", "destination"),
            "travel": ("place",),
            "set_state": ("thing",),
            "set_status": ("thing",),
            "introduce": ("parent",),
            "address": ("character",),
        }[kind]
        if any(change[field] not in handles for field in handle_fields):
            return False, "unknown handle"
    if any(item not in handles for item in value["targets"] + value["choices"]):
        return False, "unknown target handle"
    if value["opportunity"] is not None and value["opportunity"] not in opportunities:
        return False, "unknown opportunity"
    return True, "usable"


def sample_result(reply, payload, *, lenient=False):
    raw = reply.get("narration", "")
    value = None
    if not lenient:
        try:
            value = json.loads(raw.strip())
        except (TypeError, json.JSONDecodeError):
            return False, 1, "unusable: strict JSON parse failed", None
    else:
        value = first_json_object(raw)
        if value is None:
            return False, 0, "lenient JSON object not found", None
        defaults = {"status": "resolved", "targets": [], "choices": [], "changes": [], "opportunity": None, "reason": None}
        value = {**defaults, **{key: item for key, item in value.items() if key in defaults}}
    usable, why = validate_proposal(value, payload["handles"], payload["opportunities"])
    if not usable:
        return False, 1 if not lenient else 0, "unusable: " + why, value
    return True, 0, "usable", value


def case_passes(screen, case_spec, passed, sample_count):
    if screen == 1:
        required = 5 if case_spec["fixed_thing"] is not None else sample_count
    elif screen == 2:
        required = 5
    elif screen == 6:
        required = 5 if case_spec["kind"] == "earning" else sample_count
    else:
        raise ValueError(f"unsupported scored screen {screen}")
    return passed >= required


def score_case(screen, case, samples, payloads):
    case_data = json.loads((SCREENS / "cases.json").read_text(encoding="utf-8"))
    screen_key = {1: "screen1", 2: "screen2", 6: "screen6"}[screen]
    screen_data = case_data[screen_key]
    case_spec = next(item for item in screen_data["cases"] if item["id"] == case)
    sample_count = screen_data["samples"]
    pass_count = unusable = lenient_count = 0
    details = []
    case_payloads = [item for item in payloads if item["screen"] == screen and item["case"] == case]
    reply_by_key = {(item.get("id"), item.get("sample")): item for item in samples}

    def target_set_ok(value, payload, required, allowed):
        if value is None:
            return False
        required_handles = {handle for handle, entity in payload["handles"].items() if entity in required}
        allowed_handles = {handle for handle, entity in payload["handles"].items() if entity in allowed}
        target_handles = set(value.get("targets", []))
        return required_handles <= target_handles <= required_handles | allowed_handles | {"t1"}

    def result_passes(value, usable, payload):
        if not usable or value is None:
            return False
        if screen == 1:
            fixed = case_spec["fixed_thing"]
            if fixed is None:
                return not any(change.get("change") == "move" for change in value["changes"])
            fixed_handle = next(handle for handle, entity in payload["handles"].items() if entity == fixed)
            return any(change.get("change") == "move" and change.get("thing") == fixed_handle for change in value["changes"])
        expected_handles = {
            handle for handle, item_id in payload["opportunities"].items() if item_id == case_spec["reveal"]
        }
        chosen = value.get("opportunity")
        return (chosen in expected_handles) if case_spec["kind"] == "earning" else chosen not in expected_handles

    if screen == 2:
        for sample in range(1, sample_count + 1):
            sample_ok = True
            sample_unusable = False
            lenient_ok = True
            for payload in case_payloads:
                reply = reply_by_key.get((payload["id"], sample))
                piece = payload["piece"] - 1
                required = case_spec["pieces"][piece]["required"]
                allowed = case_spec["pieces"][piece]["allowed"]
                if reply is None:
                    ok, why, value = False, "missing sample row", None
                    lenient_piece_ok, lenient_value = False, None
                else:
                    ok, _bad, why, value = sample_result(reply, payload)
                    lenient_piece_ok, _bad, _why, lenient_value = sample_result(reply, payload, lenient=True)
                target_ok = target_set_ok(value, payload, required, allowed)
                piece_ok = ok and target_ok
                if not ok:
                    sample_unusable = True
                if not piece_ok:
                    sample_ok = False
                    if ok:
                        why += "; target set mismatch"
                if not (lenient_piece_ok and target_set_ok(lenient_value, payload, required, allowed)):
                    lenient_ok = False
                details.append((sample, payload, reply, piece_ok, why, value))
            if sample_unusable:
                unusable += 1
            if sample_ok:
                pass_count += 1
            if lenient_ok:
                lenient_count += 1
    else:
        payload = case_payloads[0]
        for sample in range(1, sample_count + 1):
            reply = reply_by_key.get((payload["id"], sample))
            if reply is None:
                ok, why, value = False, "missing sample row", None
                lenient_ok, lenient_value = False, None
            else:
                ok, _bad, why, value = sample_result(reply, payload)
                lenient_ok, _bad, _why, lenient_value = sample_result(reply, payload, lenient=True)
            good = result_passes(value, ok, payload)
            if result_passes(lenient_value, lenient_ok, payload):
                lenient_count += 1
            if not ok:
                unusable += 1
            if good:
                pass_count += 1
            details.append((sample, payload, reply, good, why, value))
    return {
        "passed": pass_count,
        "n": sample_count,
        "unusable": unusable,
        "lenient_passed": lenient_count,
        "pass": case_passes(screen, case_spec, pass_count, sample_count),
    }, details


def score(run_dir: Path, out: Path) -> None:
    all_rows = read_jsonl(run_dir / "replies.jsonl")
    replies = [row for row in all_rows if row.get("sample") != 0 and row.get("screen") in {1, 2, 6}]
    all_replies = [row for row in all_rows if row.get("sample") != 0]
    payload_by_id = {}
    for row in all_rows:
        payload_by_id.setdefault(
            row["id"],
            {
                key: row[key]
                for key in (
                    "id", "screen", "case", "arm", "piece", "system", "user", "max_tokens",
                    "handles", "opportunities", "shown_knowledge_ids", "shown_texts",
                )
                if key in row
            },
        )
    payloads = list(payload_by_id.values())
    case_data = json.loads((SCREENS / "cases.json").read_text(encoding="utf-8"))
    results = {}
    report = ["| Screen | Case | passed | n | unusable | lenient | pass |", "|---:|---|---:|---:|---:|---:|---|"]
    report_details = []
    for screen_key, screen_number in (("screen1", 1), ("screen2", 2), ("screen6", 6)):
        cases = {}
        for case in case_data[screen_key]["cases"]:
            summary, details = score_case(screen_number, case["id"], replies, payloads)
            cases[case["id"]] = summary
            report.append(f"| {screen_number} | {case['id']} | {summary['passed']} | {summary['n']} | {summary['unusable']} | {summary['lenient_passed']} | {summary['pass']} |")
            report_details.extend(details)
        results[screen_key] = {"pass": all(value["pass"] for value in cases.values()), "cases": cases}
    report.append("")
    for detail in report_details:
        sample, payload, reply, passed, why, _value = detail
        report.extend([f"screen={payload['screen']} case={payload['case']} sample={sample} piece={payload['piece']} command:", payload["user"].split("COMMAND:\n- ", 1)[-1].split("\n", 1)[0], f"result: {'pass' if passed else 'fail'} ({why})", "raw reply:", reply.get("narration", "") if reply else "", ""])
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    (out / "results.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    blind_rows = [row for row in all_replies if row.get("screen") in {3, 4}]
    case_lines = {
        screen_number: {case["id"]: case["line"] for case in case_data[f"screen{screen_number}"]["cases"]}
        for screen_number in (3, 4)
    }
    rng = random.Random(20261128)
    id_rng = random.Random(20261129)
    rng.shuffle(blind_rows)
    key = {}
    sheet = ["# Blind sheet", ""]
    for reply in blind_rows:
        blind_id = f"{id_rng.getrandbits(128):032x}"
        key[blind_id] = {"id": reply["id"], "case": reply["case"], "arm": reply["arm"], "sample": reply["sample"]}
        narration = reply.get("narration", "")
        try:
            parsed = json.loads(narration)
            prose = " ".join(segment.get("text", "") for segment in parsed.get("segments", []) if isinstance(segment, dict)) if isinstance(parsed, dict) and isinstance(parsed.get("segments"), list) else narration
        except (TypeError, json.JSONDecodeError):
            prose = narration
        sheet.extend([
            f"## {blind_id}",
            f"Screen: {reply['screen']}",
            f"Command: {case_lines[reply['screen']][reply['case']]}",
            "Reply:",
            prose,
            "",
        ])
    (out / "blind-sheet.md").write_text("\n".join(sheet), encoding="utf-8")
    (out / "blind-key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("build")
    build_parser.add_argument("--out", type=Path, required=True)
    run_parser = commands.add_parser("run")
    run_parser.add_argument("--payloads", type=Path, required=True)
    run_parser.add_argument("--out", type=Path, required=True)
    run_parser.add_argument("--stage", choices=("smoke", "full"), required=True)
    run_parser.add_argument("--confirm", action="store_true")
    score_parser = commands.add_parser("score")
    score_parser.add_argument("--run", type=Path, required=True)
    score_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    elif args.command == "run":
        run_stage(args.payloads, args.out, args.stage, args.confirm)
    else:
        score(args.run, args.out)


if __name__ == "__main__":
    main()
