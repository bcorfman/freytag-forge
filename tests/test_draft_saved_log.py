from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_history import record_to_log, records_from_log
from storygame.runtime.draft_pending import resolve_draft_warning
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.draft_types import DraftTransportError
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data" / "stories" / "continuity-initiative")


def _state() -> RuntimeState:
    return RuntimeState.bootstrap(PACKAGE)


def _reply(prose: str = sw("$player.first studies the back door."), **overrides):
    value = {
        "prose": prose,
        "attempt": {"about": ["back door"], "relocates": []},
        "clarify": [],
        "additions": [],
        "changes": [],
        "commitments": [],
        "discovery": None,
    }
    value.update(overrides)
    return value


def _fake(reply):
    return FakeModel([{"kind": "draft", "piece": 1, "reply": reply}])


def test_a_new_game_has_no_log():
    state = _state()
    assert state.draft_log == ()
    assert "draft_log" not in state.model_dump(mode="json", exclude={"package"})


def test_the_log_survives_save_and_load(tmp_path):
    state = _state()
    result = run_draft_line(state, "Examine the back door.", _fake(_reply()))
    store = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite")
    store.save("session", state)
    loaded = store.load("session", PACKAGE)
    assert loaded.draft_log == (record_to_log(result.records[0]),)
    assert records_from_log(loaded.draft_log)[0] == result.records[0].model_copy(
        update={"raw_replies": [], "parsed_reply": None, "draft_prose": None, "draft_prose_published": True}
    )
    payload = json.dumps(loaded.draft_log)
    assert "raw_replies" not in payload and "parsed_reply" not in payload and "draft_prose" not in payload


def test_counters_come_from_the_log(tmp_path):
    direct = _state()
    first_direct = run_draft_line(direct, "Wait.", _fake(_reply("The room stays quiet.")))
    saved = _state()
    first_saved = run_draft_line(saved, "Wait.", _fake(_reply("The room stays quiet.")))
    RuntimeStateSqliteStore(tmp_path / "runtime.sqlite").save("session", saved)
    loaded = RuntimeStateSqliteStore(tmp_path / "runtime.sqlite").load("session", PACKAGE)
    expected = run_draft_line(
        direct,
        "Wait.",
        _fake(_reply("The room stays quiet.")),
        earlier=first_direct.records,
    ).records[0]
    actual = run_draft_line(loaded, "Wait.", _fake(_reply("The room stays quiet."))).records[0]
    assert (actual.stall_count, actual.quiet_count, actual.line_index, actual.cues) == (
        expected.stall_count,
        expected.quiet_count,
        expected.line_index,
        expected.cues,
    )
    assert first_saved.records[0].line_index == first_direct.records[0].line_index


def test_a_restored_line_adds_nothing():
    state = _state()
    before = state.model_dump(mode="json", exclude={"package"})

    def fail(_request):
        raise DraftTransportError("offline")

    result = run_draft_line(state, "Examine the back door.", fail)
    assert result.records[0].stop == "infrastructure"
    assert state.model_dump(mode="json", exclude={"package"}) == before


def _warning_state_and_result():
    state = _state()
    world = world_for(state.package, state.facts)
    world.set_status("friend_phone", "destroyed")
    world.reveal("key_evidence")
    world.move("key_evidence", "player", by="player")
    model = FakeModel(
        [
            {
                "kind": "draft",
                "piece": 1,
                "reply": _reply(
                    sw("$player.first changes the scene."),
                    attempt={"about": [], "relocates": []},
                    changes=[
                        {
                            "op": "damage",
                            "thing": sw("$friend.first's $key_evidence.noun"),
                            "value": "destroyed",
                            "by": sw("$player.first"),
                        }
                    ],
                ),
            },
            {
                "kind": "review",
                "piece": 1,
                "reply": {"answers_command": "yes", "changes_match": "yes", "discovery_met": None, "conflicts": []},
            },
        ]
    )
    return state, run_draft_line(state, sw("Destroy $friend.first's $key_evidence.noun."), model, repair_used=True)


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_a_held_warning_replaces_its_entry(tmp_path):
    for decision in ("go_back", "continue"):
        state, result = _warning_state_and_result()
        assert state.pending_draft is not None
        store = RuntimeStateSqliteStore(tmp_path / f"{decision}.sqlite")
        store.save("session", state)
        loaded = store.load("session", PACKAGE)
        resolve_draft_warning(loaded, decision)
        assert len(loaded.draft_log) == 1
        assert loaded.draft_log[-1]["warning"]["choice"] == decision
        assert loaded.draft_log[-1] == json.loads(json.dumps(loaded.draft_log[-1]))
        assert result.records[0].stop == "warning"


@pytest.mark.skip(reason="warning/go-back flow was removed")
def test_no_copy_of_the_log_is_held():
    state, _result = _warning_state_and_result()
    pending = state.pending_draft
    assert pending is not None
    assert "draft_log" not in pending
    assert "draft_log" not in pending["before"]
    assert "draft_log" not in pending["candidate"]
