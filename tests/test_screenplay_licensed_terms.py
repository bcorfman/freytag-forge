from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace

import pytest

from storygame.runtime.draft_screenplay import (
    blocked_terms_for_state,
    contains_blocked,
    screenplay_form,
)
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _final_reply, _prepare
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text

ROOT = Path(__file__).parents[1]
CONTINUITY = load_story_package(ROOT / "data/stories/continuity-initiative")


def test_blocked_terms_for_state_rules():
    item_a = SimpleNamespace(
        id="kA",
        aliases=["Blue  Door"],
        must_convey=[["red key", "key"]],
        leak_terms=None,
        available_in_scenes=["S"],
    )
    item_b = SimpleNamespace(
        id="kB",
        aliases=["green lamp"],
        must_convey=[],
        leak_terms=["green lamp", "secret code", "xyzzy"],
        available_in_scenes=["S"],
    )
    package = SimpleNamespace(
        knowledge=SimpleNamespace(knowledge=[item_a, item_b]),
        knowledge_indexes=SimpleNamespace(
            leak_term_to_knowledge={
                "blue door": ("kA",),
                "red key": ("kA",),
                "green lamp": ("kB",),
                "secret code": ("kB",),
            }
        ),
    )

    assert blocked_terms_for_state(package, "S", ()) == {
        "blue door",
        "red key",
        "green lamp",
        "secret code",
        "xyzzy",
    }
    assert blocked_terms_for_state(package, "S", ["kA"]) == {"green lamp", "secret code", "xyzzy"}
    assert blocked_terms_for_state(package, "S", ["kB"]) == blocked_terms_for_state(package, "S", ())
    assert blocked_terms_for_state(package, "S", ["kA", "kB"]) == {"green lamp", "secret code", "xyzzy"}
    assert blocked_terms_for_state(package, "S", ["unknown"]) == blocked_terms_for_state(package, "S", ())
    assert blocked_terms_for_state(package, "T", ()) == {
        "blue door",
        "red key",
        "green lamp",
        "secret code",
    }


def _entry_payload(package_name: str, scene_id: str):
    failures: list[dict] = []
    group = {
        "id": f"entry-{package_name}-{scene_id}",
        "story": package_name,
        "scene": scene_id,
        "cue": "nudge_follow",
        "prelude": [],
    }
    state = _prepare(group, failures)
    assert state is not None and not failures
    state.current_scene_id = scene_id
    state.phase = next(
        scene.metadata.freytag_phase for scene in state.package.scenes if scene.metadata.scene_id == scene_id
    )
    state._assert_scene_entry_fact(scene_id)
    captured: list[dict] = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, group)

    with screenplay_form([]):
        run_draft_line(state, "Look around.", model)
    return state, captured[-1]


def test_entry_states_build_b_in_every_scene():
    for package_name, scene_id, term in (
        ("continuity-initiative", "2A", "facility gate"),
        ("lighthouse-keeper-discovery", "1B", "lamp room"),
    ):
        state, payload = _entry_payload(package_name, scene_id)
        frame = next(item for item in state.package.knowledge.scene_frames if item.scene_id == scene_id)
        assert payload["standing_facts"][0] == frame.situation
        assert contains_blocked(frame.situation, blocked_terms_for_state(state.package, scene_id, ())) == term


def _continuity_request(prelude: list[str], command: str, lines: list[str]):
    failures: list[dict] = []
    group = {
        "id": "licensed-1c",
        "cue": "nudge_follow",
        "story": "continuity-initiative",
        "scene": "1C",
        "prelude": prelude,
        "expect_lines": [],
        "samples": 1,
        "commands": [{"id": "c", "text": command}],
    }
    state = _prepare(group, failures)
    assert state is not None and not failures
    captured: list[dict] = []

    def model(request):
        if request.kind != "review":
            captured.append(copy.deepcopy(request.payload))
        return _final_reply(request, group)

    with screenplay_form(lines):
        run_draft_line(copy.deepcopy(state), command, model)
    return captured[-1]


def test_1c_guarantees_hold():
    all_ids = [item.id for item in CONTINUITY.knowledge.knowledge]
    blocked = blocked_terms_for_state(CONTINUITY, "1C", all_ids)
    assert {"c-118-07", "numbers run in order"} <= blocked
    delivery = next(item.delivery_text for item in CONTINUITY.knowledge.knowledge if item.id == "k_sl_1c_h_r1")
    assert contains_blocked(delivery, blocked) == "c-118-07"

    with pytest.raises(ValueError, match="numbers run in order"):
        _continuity_request(
            ["Watch the ramp."] * 2,
            "Give the hooded woman my watch.",
            ["Whether the blanket numbers run in order."],
        )
    payload = _continuity_request(
        ["Watch the ramp."] * 2,
        "Give the hooded woman my watch.",
        ["The number under the hooded woman's hood."],
    )
    assert payload["already_shown"] == [story_text("beat:van_arrives_1c.say[0].text", package=CONTINUITY)]
