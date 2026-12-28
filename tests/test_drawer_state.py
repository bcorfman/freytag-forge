from __future__ import annotations

import json
from pathlib import Path

import storygame.runtime.cloudflare as cloudflare
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
GAP_FACT = "drawer_gap_pointed_out"


def _set_fact(state: RuntimeState, predicate: str, value: bool) -> None:
    state.facts.assert_fact(Fact(predicate=predicate, subject="story", value=str(value).lower()))


def _drawer_row(payload: dict) -> dict:
    return next(row for row in payload["scene"]["things"] if row["name"] == "drawer")


def _draft_reply() -> dict:
    return {
        "prose": sw("$player.first inspects the drawer."),
        "attempt": {"about": ["drawer"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }


def _draft_request(state: RuntimeState) -> dict:
    model = FakeModel([{"kind": "draft", "piece": 1, "reply": _draft_reply()}])
    result = run_draft_line(state, "Inspect the drawer.", model, repair_used=True)
    assert result.records[0].stop is None
    assert len(model.requests) == 1
    return model.requests[0].payload


def test_drawer_starts_flush_and_opening_and_closing_still_work() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)

    assert world.axis_values("friend_drawer") == {"open": "closed", "flush": "flush"}
    assert world.is_openable("friend_drawer")
    assert world.set_axis("friend_drawer", "open").ok
    assert world.axis_values("friend_drawer") == {"open": "open", "flush": "flush"}
    assert world.set_axis("friend_drawer", "closed").ok
    assert world.axis_values("friend_drawer") == {"open": "closed", "flush": "flush"}


def test_gap_fact_sets_gapped_without_changing_open_state() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.set_axis("friend_drawer", "open").ok
    _set_fact(state, GAP_FACT, True)

    assert apply_world_effects(PACKAGE, state.facts) == ()
    assert world_for(PACKAGE, state.facts).axis_values("friend_drawer") == {"open": "open", "flush": "gapped"}


def test_memory_card_stays_hidden_under_drawer_and_close_turn_sets_gap(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    world = world_for(PACKAGE, state.facts)
    assert world.is_hidden("key_evidence")
    assert world.parent("key_evidence") == "friend_drawer"
    assert world.relation("key_evidence") == "under"
    assert world.set_axis("friend_drawer", "open").ok
    _set_fact(state, "drawer_opened", True)
    _set_fact(state, "key_evidence_recovered", False)

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(
                {"segments": [{"kind": "narration", "text": sw("$player.first slides the drawer shut.")}]}
            ).encode()

    monkeypatch.setattr(cloudflare, "urlopen", lambda *_args, **_kwargs: Response())
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="http://127.0.0.1:9", token="", state=state),
    )

    result = engine.turn("Close the drawer.", clock_seconds=1)

    assert result.selected_knowledge_ids == ("k_sl_1a_f_r3",)
    assert Fact(predicate=GAP_FACT, subject="story", value="true") in state.facts.asserted
    assert world_for(PACKAGE, state.facts).axis_values("friend_drawer") == {"open": "open", "flush": "gapped"}
    assert world_for(PACKAGE, state.facts).is_hidden("key_evidence")
    assert world_for(PACKAGE, state.facts).relation("key_evidence") == "under"


def test_draft_request_shows_drawer_state_before_and_after_gap_fact() -> None:
    before = RuntimeState.bootstrap(PACKAGE)
    before_payload = _draft_request(before)
    assert _drawer_row(before_payload)["conditions"] == [
        {"now": "flush", "can_be": ["flush", "gapped"]},
        {"now": "closed", "can_be": ["open", "closed"]},
    ]

    after = RuntimeState.bootstrap(PACKAGE)
    _set_fact(after, GAP_FACT, True)
    assert apply_world_effects(PACKAGE, after.facts) == ()
    after_payload = _draft_request(after)
    assert _drawer_row(after_payload)["conditions"] == [
        {"now": "gapped", "can_be": ["flush", "gapped"]},
        {"now": "closed", "can_be": ["open", "closed"]},
    ]


def test_gap_fact_is_in_the_real_world_effect_index() -> None:
    assert PACKAGE.world.fact_effects[GAP_FACT][0].set_axis == "friend_drawer"
    assert PACKAGE.world.fact_effects[GAP_FACT][0].value == "gapped"
