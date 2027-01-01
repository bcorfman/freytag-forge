"""Cloudflare transport keeps its small, fail-closed contract."""

from __future__ import annotations

import json
import logging
import re
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

import pytest
import yaml

from bench.core import advance_state_to_scene
from storygame.runtime.cloudflare import (
    DEFAULT_OUTPUT_EXAMPLE,
    MAX_TURN_SEGMENTS,
    NARRATION_ONLY_RULE,
    CloudflareTurnProvider,
    NarrationProviderError,
)
from storygame.runtime.contracts import RuntimeContractError, parse_turn_proposal
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProposalValidationError, SelectedRevealResolver
from storygame.runtime.world_model import apply_scene_placements, apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_package.models import ItemPlacement
from storygame.story_source.lookup import story_text
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy, patch_source
from tests.story_words import sw, sw_frozen
from tests.test_narration_json import FIXTURE_1, FIXTURE_2, FIXTURE_3

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _story_sentence(address: str, index: int = 0, *, package=None) -> str:
    return re.split(r"(?<=[.!?])\s+", story_text(address, package=package))[index]


CLAIM_B_R2_SAYS = _story_sentence("claim:k_sl_1a_b_r2.says")


@pytest.fixture
def compiled_package(tmp_path: Path):
    def make(knowledge_ids: set[str], *, strip_must_convey: bool = False):
        root = compiled_story_copy(tmp_path)
        for knowledge_id in knowledge_ids:
            patch_source(
                root,
                "source/scenes/1A.yaml",
                f"reveals[sl_1a_{knowledge_id.split('_')[3]}].variants.r{knowledge_id[-1]}.text",
            )
            if PACKAGE.knowledge_indexes.by_id[knowledge_id].delivery_variants:
                patch_source(
                    root,
                    "source/scenes/1A.yaml",
                    f"reveals[sl_1a_{knowledge_id.split('_')[3]}].variants.r{knowledge_id[-1]}.text_when",
                )
            if PACKAGE.knowledge_indexes.by_id[knowledge_id].draft_exact_handoff:
                patch_source(
                    root,
                    "source/scenes/1A.yaml",
                    f"reveals[sl_1a_{knowledge_id.split('_')[3]}].variants.r{knowledge_id[-1]}.draft_exact_handoff",
                    False,
                )
        if strip_must_convey:
            for knowledge_id in knowledge_ids:
                patch_source(root, "source/scenes/1A.match.yaml", f"claims.{knowledge_id}.must_convey", [])
        return load_compiled_copy(root)

    return make


def _package_without_authored_fields(package, knowledge_ids: set[str], *, strip_must_convey: bool = False):
    def update_item(item):
        if item.id not in knowledge_ids:
            return item
        updates = {"delivery_text": None}
        if strip_must_convey:
            updates["must_convey"] = ()
        return item.model_copy(update=updates)

    knowledge = package.knowledge.model_copy(
        update={"knowledge": tuple(update_item(item) for item in package.knowledge.knowledge)}
    )
    indexes = package.knowledge_indexes.model_copy(
        update={
            "by_id": {
                **package.knowledge_indexes.by_id,
                **{item_id: update_item(package.knowledge_indexes.by_id[item_id]) for item_id in knowledge_ids},
            }
        }
    )
    return package.model_copy(update={"knowledge": knowledge, "knowledge_indexes": indexes})


def _activate_card_reading(state: RuntimeState) -> None:
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-B")
    assert world_for(PACKAGE, state.facts).move("player_laptop", "player").ok


def _activate_card_reading_at_laptop(state: RuntimeState, package=PACKAGE) -> None:
    _activate_card_reading(state)
    assert world_for(package, state.facts).move("player", "truck_driver_seat").ok


AUTHORED_DELIVERY = sw_frozen(
    "$friend.first's $key_evidence.noun from under the drawer holds a damaged recording that "
) + sw_frozen("warns $player.first not to trust emergency broadcasts.")


def _staged_scene_1a_state(package=PACKAGE) -> RuntimeState:
    state = RuntimeState.bootstrap(package)
    engine = RuntimeEngine(state, lambda *_args, **_kwargs: {"segments": []})
    engine._activate_pacing()
    for _ in range(2):
        state.turn_index += 1
        engine._activate_pacing()
    return state


def _authored_handoff_package():
    knowledge_id = "k_sl_1a_b_r2"
    knowledge = next(item for item in PACKAGE.knowledge.knowledge if item.id == knowledge_id)
    authored = knowledge.model_copy(update={"delivery_text": AUTHORED_DELIVERY})
    catalog = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(authored if item.id == knowledge_id else item for item in PACKAGE.knowledge.knowledge),
        }
    )
    indexes = PACKAGE.knowledge_indexes.model_copy(
        update={"by_id": {**PACKAGE.knowledge_indexes.by_id, knowledge_id: authored}}
    )
    return PACKAGE.model_copy(update={"knowledge": catalog, "knowledge_indexes": indexes})


def _groupless_3c_package():
    knowledge_id = "k_sl_3c_a_r1"
    knowledge = next(item for item in PACKAGE.knowledge.knowledge if item.id == knowledge_id)
    groupless = knowledge.model_copy(update={"earn_when": None, "action_evidence": (), "delivery_text": None})
    catalog = PACKAGE.knowledge.model_copy(
        update={
            "knowledge": tuple(groupless if item.id == knowledge_id else item for item in PACKAGE.knowledge.knowledge),
        }
    )
    indexes = PACKAGE.knowledge_indexes.model_copy(
        update={"by_id": {**PACKAGE.knowledge_indexes.by_id, knowledge_id: groupless}}
    )
    return PACKAGE.model_copy(update={"knowledge": catalog, "knowledge_indexes": indexes})


def _assert_memory_card_in_custody(state: RuntimeState) -> None:
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))


def _rendered_character_line(character_id: str) -> str:
    character = next(item for item in PACKAGE.characters if item.id == character_id)
    bio = character.bio
    article = next((item for item in ("A ", "An ") if bio.startswith(item)), None)
    return f"{character.name} is {article.lower()}{bio[len(article) :]}" if article else f"{character.name}: {bio}"


def test_scene_1a_context_uses_only_authored_physical_evidence() -> None:
    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "1A")
    reveal = PACKAGE.knowledge_indexes.by_id["k_sl_1a_a_r1"]

    assert "facedown" not in frame.situation.casefold()
    assert "blood" not in reveal.statement.casefold()
    for detail in ("splinters", "deadbolt"):
        assert detail in reveal.statement.casefold()
    # The player reads these on arrival, so the back door find does not list them a second time.
    opening = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "1A").metadata.entry_text.casefold()
    for detail in ("chair", "manuscript pages", "tablet", "work bag"):
        assert detail in opening


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def test_transport_sends_bounded_context_and_optional_token(monkeypatch, compiled_package) -> None:
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    captured: dict[str, object] = {}
    attempts: list[int] = []

    def open_request(request, timeout):
        attempts.append(1)
        captured["headers"] = dict(request.header_items())
        captured["payload"] = json.loads(request.data)
        captured["timeout"] = timeout
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"A valid proposal."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(package)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="secret", state=state)

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "A valid proposal."}]}

    assert len(attempts) == 1
    assert state.last_turn_delivery.beats_projected == ()
    assert captured["headers"]["Authorization"] == "Bearer secret"
    assert "Mozilla/5.0" in captured["headers"]["User-agent"]
    assert captured["payload"]["max_tokens"] == 1024
    assert captured["payload"]["response_format"] == {"type": "json_object"}
    context = captured["payload"]["user"]
    assert "k_sl_1a_b_r0" not in context
    assert "Show what happens right after the player acts." in captured["payload"]["user"]
    instruction = captured["payload"]["system"]
    instruction_lines = instruction.splitlines()
    describe_line = "Describe each scene in 2-3 paragraphs of 2-3 short sentences, then stop immediately."
    write_line = "Write each paragraph as one segment and return only JSON in this form:"
    assert instruction_lines[instruction_lines.index(describe_line) + 1] == NARRATION_ONLY_RULE
    assert instruction_lines[instruction_lines.index(NARRATION_ONLY_RULE) + 1] == write_line
    assert instruction.count(NARRATION_ONLY_RULE) == 1
    # Arm C keeps Arm B's subtraction of beat prose AND Arm A's prohibitions.
    assert "Do not say anything that goes against the SCENE section." in captured["payload"]["user"]
    prohibition = "- Do not make up new objects, clues, or things inside containers."
    assert prohibition in captured["payload"]["user"]
    assert (
        "Everything in the SCENE section is true, but the player finds a clue only when their action reaches it."
        in captured["payload"]["user"]
    )
    assert "at most two sentences" not in instruction
    assert "selected_knowledge_ids" in captured["payload"]["system"]
    assert "Do not copy sentences from the SCENE section." in captured["payload"]["user"]
    # The sections prompt carries the scene as authored situation, never as a runtime id.
    assert "1A" not in context
    assert context.startswith("CHARACTERS:")
    assert "\n\nSCENE:\n" in context and "\n\nCONSTRAINTS:\n" in context
    serialized = context.casefold()
    for forbidden in ("janus", "plot_beats", "active_storylets", "narrative_history"):
        assert forbidden not in serialized
    _assert_memory_card_in_custody(state)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider("Inspect the gate after the patrol leaves.")
    drawer_context = captured["payload"]["user"]
    assert "k_sl_1a_c_r2 in selected_knowledge_ids" in drawer_context
    assert "k_sl_1a_c_r1 in selected_knowledge_ids" in drawer_context
    assert "If you reveal k_sl_1a_c_r2, you must say this: reflective tape" in drawer_context
    assert provider.last_projection is not None
    assert "reflective tape" in next(
        item.statement for item in provider.last_projection.candidates if item.id == "k_sl_1a_c_r2"
    )
    unbeat_context = provider._serialized_player_context({"beats": []})
    assert "statement" in next(item for item in unbeat_context["candidates"] if item["id"] == "k_sl_1a_c_r2")


@pytest.mark.nightly
def test_recalled_earlier_knowledge_has_its_own_prompt_section(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    advance_state_to_scene(PACKAGE, state, "2C")
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_2a_c_r5", value="true"))
    for effect in PACKAGE.knowledge_indexes.by_id["k_sl_2a_c_r5"].establishes:
        state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value="true"))
    captured: dict[str, object] = {}

    def open_request(request, timeout):
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"Fixture."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    provider(sw_frozen("Ask $theorist.first about the infrastructure corridors."))

    user = captured["payload"]["user"]
    statement = PACKAGE.knowledge_indexes.by_id["k_sl_2a_c_r5"].statement
    earlier = user.split("EARLIER IN THE STORY:\n", 1)[1].split("\n\nCONSTRAINTS:", 1)[0]
    scene = user.split("SCENE:\n", 1)[1].split("\n\nEARLIER IN THE STORY:", 1)[0]
    assert f"- {statement}" in earlier
    assert statement not in scene


def test_moving_knowledge_stays_in_constraints_but_not_scene(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def open_request(request, **_kwargs: object) -> _Response:
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"ok"}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "3B"
    state.phase = next(scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == "3B")
    state._assert_scene_entry_fact("3B")
    state.facts.assert_fact(Fact(predicate="human_security_control", subject="story", value="true"))
    for fact_id in ("executive_office_reached", "records_chime_given", "case_recovered"):
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject="k_sl_3b_e_r1", value="true"))

    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider("Inspect the executive office.")

    statement = PACKAGE.knowledge_indexes.by_id["k_sl_3b_e_r1"].statement
    situation = next(item.situation for item in PACKAGE.knowledge.scene_frames if item.scene_id == "3B")
    user_prompt = captured["payload"]["user"]
    scene = user_prompt.split("\n\nCONSTRAINTS:\n", 1)[0]
    constraints = user_prompt.split("\n\nCONSTRAINTS:\n", 1)[1]
    assert statement not in scene
    assert situation not in scene
    assert f"- {sw('$friend.full')} may say this aloud: {statement}" in constraints
    assert f"- {sw('$theorist.full')} may say this aloud: {statement}" in constraints


def test_transport_caps_long_reply_and_records_telemetry(monkeypatch) -> None:
    reply = {"segments": [{"kind": "narration", "text": f"Opening {index}."} for index in range(9)]}
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    result = provider("Look around.")

    assert [segment["text"] for segment in result["segments"]] == [f"Opening {i}." for i in range(5)]
    assert state.last_turn_delivery.segments_truncated is True


def test_transport_leaves_short_reply_untouched(monkeypatch) -> None:
    reply = {"segments": [{"kind": "narration", "text": f"Paragraph {index}."} for index in range(3)]}
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    result = provider("Listen.")

    assert result == reply
    assert state.last_turn_delivery.segments_truncated is False


@pytest.mark.parametrize(
    "bad_segment",
    [
        "a bare string",
        {"type": "object", "items": {"type": "string"}, "selected_knowledge_ids": []},
    ],
)
def test_transport_salvages_valid_segments_around_malformed_entry(monkeypatch, bad_segment) -> None:
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            bad_segment,
            {"kind": "narration", "text": "Dust spills across the floor."},
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    assert provider("Search the drawer.") == {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"kind": "narration", "text": "Dust spills across the floor."},
        ],
        "selected_knowledge_ids": [],
    }
    assert state.last_turn_delivery.segments_dropped == 1


def test_transport_logs_invalid_segment_kind(monkeypatch, caplog) -> None:
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"kind": "thought", "text": "A private thought."},
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"):
        provider("Search the drawer.")

    assert "object(keys=kind,text;kind='thought')" in caplog.records[-1].getMessage()


def test_transport_caps_and_sanitizes_invalid_segment_kind(monkeypatch, caplog) -> None:
    kind = "x" * 20 + "\n\t" + "y" * 180
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"kind": kind, "text": "A private thought."},
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"):
        provider("Search the drawer.")

    message = caplog.records[-1].getMessage()
    expected_kind = "x" * 20 + " " + "y" * 19
    assert f"kind={expected_kind!r}" in message
    assert "\n" not in message
    assert "\t" not in message
    assert len(expected_kind) == 40


def test_transport_does_not_log_dropped_segment_values(monkeypatch, caplog) -> None:
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {
                "kind": "thought",
                "text": "NEVER_LOG_THIS_TEXT",
                "grounding_ids": ["NEVER_LOG_THIS_GROUNDING_ID"],
            },
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"):
        provider("Search the drawer.")

    message = caplog.records[-1].getMessage()
    assert "NEVER_LOG_THIS_TEXT" not in message
    assert "NEVER_LOG_THIS_GROUNDING_ID" not in message


def test_transport_logs_keys_only_for_valid_kind_missing_text(monkeypatch, caplog) -> None:
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"kind": "dialogue"},
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"):
        provider("Search the drawer.")

    message = caplog.records[-1].getMessage()
    assert "object(keys=kind)" in message
    assert ";kind=" not in message


def test_transport_logs_keys_only_for_non_string_kind(monkeypatch, caplog) -> None:
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"kind": 7, "text": "A private thought."},
        ]
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"):
        provider("Search the drawer.")

    message = caplog.records[-1].getMessage()
    assert "object(keys=kind,text)" in message
    assert ";kind=" not in message


def test_transport_refuses_salvage_when_selected_reveal_is_in_malformed_segment(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    reply = {
        "segments": [
            {"kind": "narration", "text": "The drawer opens."},
            {"grounding_ids": ["k_sl_1a_b_r1"]},
        ],
        "selected_knowledge_ids": ["k_sl_1a_b_r1"],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    with pytest.raises(NarrationProviderError, match="invalid proposal"):
        provider("Search the drawer.")
    assert state.last_turn_delivery.segments_dropped == 0


def test_transport_refuses_reply_with_only_malformed_segments(monkeypatch) -> None:
    reply = {"segments": ["not a segment", {"type": "object"}]}
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with pytest.raises(NarrationProviderError, match="invalid proposal"):
        provider("Search the drawer.")


def test_transport_keeps_selected_reveal_delivery_after_segment_cap(monkeypatch, compiled_package) -> None:
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    filler = [{"kind": "narration", "text": f"Filler {index}."} for index in range(MAX_TURN_SEGMENTS + 1)]
    delivery = {
        "kind": "narration",
        "text": _story_sentence("claim:k_sl_1a_c_r2.says", package=package),
        "grounding_ids": ["k_sl_1a_c_r2"],
    }
    reply = {"segments": [*filler, delivery], "selected_knowledge_ids": ["k_sl_1a_c_r2"]}
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    result = provider("Search under the drawers.")

    assert len(result["segments"]) == MAX_TURN_SEGMENTS + 1
    assert result["segments"][-1]["grounding_ids"] == ["k_sl_1a_c_r2"]
    assert "reflective tape" in result["segments"][-1]["text"]


def test_beat_covered_candidate_without_must_convey_keeps_its_statement(compiled_package) -> None:
    package = compiled_package({"k_sl_1a_c_r1"}, strip_must_convey=True)
    state = RuntimeState.bootstrap(package)
    _assert_memory_card_in_custody(state)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider.last_projection = provider.projector.project(state, PLAYER_AUDIENCE, "Search the desk drawer.")

    scene_setting = provider._scene_setting()
    context = provider._serialized_player_context(scene_setting)
    candidate = next(item for item in context["candidates"] if item["id"] == "k_sl_1a_c_r1")

    assert candidate["must_convey"] == []
    assert candidate["statement"] == package.knowledge_indexes.by_id["k_sl_1a_c_r1"].statement


def test_candidate_beats_project_the_1b_dead_drop_for_offered_candidates() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(
        candidates=(SimpleNamespace(id="k_sl_1b_a_r1"), SimpleNamespace(id="k_sl_1b_a_r2"))
    )

    assert tuple(beat.anchor for beat in provider._candidate_beats()) == ("scene-1b1--friends-dead-drop",)


def test_runtime_owned_later_beat_is_not_projected_while_merely_eligible() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(
        candidates=(SimpleNamespace(id="k_sl_1a_b_r2", action_evidence=(("read",),), delivery_text="reveal"),)
    )

    assert provider._candidate_beats() == ()


def test_runtime_owned_later_beat_is_projected_on_its_matched_handoff() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(
        candidates=(SimpleNamespace(id="k_sl_1a_b_r2", action_evidence=(("read",),), delivery_text="reveal"),)
    )
    provider.authored_handoff = SimpleNamespace(candidate=SimpleNamespace(id="k_sl_1a_b_r2"))

    assert tuple(beat.anchor for beat in provider._candidate_beats()) == ("scene-1a3--the-interrupted-message",)


def test_runtime_owned_opening_beat_is_still_projected() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(
        candidates=(SimpleNamespace(id="k_sl_1a_a_r1", action_evidence=(("search",),), delivery_text="reveal"),)
    )

    assert tuple(beat.anchor for beat in provider._candidate_beats()) == ("scene-1a1--friend-is-gone",)


@pytest.mark.parametrize(
    ("candidate_id", "expected_anchor"),
    [
        pytest.param(
            "k_sl_1a_b_r2",
            "scene-1a3--the-interrupted-message",
            id="narrator_selected_candidates_keep_projecting_all_source_beats",
        ),
        pytest.param(
            "k_sl_1c_c_reach_her",
            "scene-1c2--proof-of-the-captives",
            id="candidate_beats_use_each_realization_source_beats_only",
        ),
        pytest.param(
            "k_sl_1b_a_r1",
            "scene-1b1--friends-dead-drop",
            id="candidate_beats_omit_unoffered_storylet_realizations",
        ),
    ],
)
def test_candidate_beats_project_only_offered_source_beats(candidate_id: str, expected_anchor: str) -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(candidates=(SimpleNamespace(id=candidate_id),))

    assert tuple(beat.anchor for beat in provider._candidate_beats()) == (expected_anchor,)


def test_turn_scene_details_omit_unrevealed_items_but_keep_other_details() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(
        candidates=(SimpleNamespace(id="k_sl_1a_b_r1"),), established_entity_ids=()
    )
    beat = provider._candidate_beats()[0]

    details = provider._scene_setting()["beats"][0]["details"]

    assert sw_frozen("$friend.first's $key_evidence.noun") not in details
    assert any(detail in details for detail in beat.details if sw_frozen("$key_evidence.noun") not in detail.casefold())


def test_opening_scene_details_omit_unrevealed_items(monkeypatch) -> None:
    scene = PACKAGE.scenes[0]
    opening_beat = scene.opening_beat.model_copy(
        update={"details": (sw_frozen("$friend.first's $key_evidence.noun"), sw_frozen("$friend.first's phone"))}
    )
    package = PACKAGE.model_copy(
        update={"scenes": (scene.model_copy(update={"opening_beat": opening_beat}), *PACKAGE.scenes[1:])}
    )
    captured: dict[str, object] = {}

    def open_request(request, **_kwargs: object) -> _Response:
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house is quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(package)
    ).opening()

    opening_beat_prompt = captured["payload"]["user"]
    assert sw_frozen("$friend.first's $key_evidence.noun") not in opening_beat_prompt
    assert sw_frozen("$friend.first's phone") in opening_beat_prompt


def test_established_item_details_are_kept() -> None:
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE))
    provider.last_projection = SimpleNamespace(established_entity_ids=("key_evidence",))

    assert provider._revealed_details((sw_frozen("$friend.first's $key_evidence.noun"),)) == [
        sw_frozen("$friend.first's $key_evidence.noun")
    ]


def test_migrated_recording_candidates_remain_absent_after_route_is_eligible(monkeypatch) -> None:
    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs):
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"A valid proposal."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider("Inspect the back door.")
    provider(sw_frozen("Examine $friend.first's phone."))
    _assert_memory_card_in_custody(state)
    state.active_event_ids.clear()
    _activate_card_reading_at_laptop(state)
    provider(sw_frozen("Recover $friend.first's $key_evidence.noun and read the saved files."))

    contexts = [payload["user"] for payload in captured]
    migrated = {"k_sl_1a_b_r1", "k_sl_1a_b_r2"}
    assert migrated.isdisjoint(provider.prompt_candidate_ids)
    assert all(all(candidate_id not in context for candidate_id in migrated) for context in contexts)

    storylet = next(storylet for storylet in PACKAGE.storylets if storylet.id == "SL-1A-B")
    beats = {anchor: beat for scene in PACKAGE.scenes for anchor, beat in scene.beats.items()}

    def _bare(value: str) -> str:
        return " ".join(value.replace("*", "").replace(">", "").replace("#", "").split())

    assert all(all(f"- {d}" in contexts[2] for d in beats[link].details) for link in storylet.source_links[1:])
    assert all(_bare(beats[link].prose) not in _bare(contexts[2]) for link in storylet.source_links[1:])
    assert provider.last_projection is not None
    assert migrated <= {candidate.id for candidate in provider.last_projection.candidates}
    assert state.last_turn_delivery.beats_projected == storylet.source_links
    assert len(storylet.source_links[1:]) < len(PACKAGE.scenes[0].beats)


def test_transport_unwraps_the_workers_narration_envelope(monkeypatch) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {
                "narration": '{"segments":[{"kind":"narration","text":"A valid proposal."}]}',
                "model": "worker-model",
                "trace_id": "trace-123",
            }
        ),
    )

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "A valid proposal."}]}


def test_transport_extracts_one_prose_wrapped_worker_object_without_recovery(monkeypatch) -> None:
    reply = (
        "Since there are no new names in the command, the response would be:\n\n"
        '{"refers": [], "same_as": {}, "kind": {}}'
    )
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"narration": reply})
    )

    assert provider._request({"system": "", "user": ""}) == {
        "refers": [],
        "same_as": {},
        "kind": {},
    }
    assert provider.recovery_count == 0


def test_transport_still_salvages_a_truncated_segments_reply(monkeypatch) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )
    reply = (
        '{"segments":[{"kind":"narration","text":"She opens the drawer."},{"kind":"narration","text":"The card is co'
    )

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"narration": reply})
    )

    assert provider._request({"system": "", "user": ""}) == {
        "segments": [{"kind": "narration", "text": "She opens the drawer."}]
    }
    assert provider.recovery_count == 1


def test_transport_leaves_a_clean_worker_reply_untouched(monkeypatch) -> None:
    reply = '{"segments":[{"kind":"narration","text":"A valid proposal."}]}'
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"narration": reply})
    )

    assert provider._request({"system": "", "user": ""}) == {
        "segments": [{"kind": "narration", "text": "A valid proposal."}]
    }
    assert provider.recovery_count == 0


def test_transport_drops_empty_unknown_reply_keys_but_keeps_nonempty_extras(monkeypatch) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {"narration": json.dumps({"segments": [{"kind": "narration", "text": "Valid."}], "known": []})}
        ),
    )

    reply = provider._request({"system": "", "user": ""})

    assert reply == {"segments": [{"kind": "narration", "text": "Valid."}]}
    assert provider.reply_keys_dropped == {"known": 1}
    assert parse_turn_proposal(reply).segments

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {"segments": [{"kind": "narration", "text": "Valid."}], "grounding_ids": ["bad"]}
        ),
    )
    with pytest.raises(RuntimeContractError):
        parse_turn_proposal(provider._request({"system": "", "user": ""}))


def test_transport_is_unavailable_without_url_or_on_bad_worker_responses(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    monkeypatch.delenv("CLOUDFLARE_WORKER_URL", raising=False)
    with pytest.raises(NarrationProviderError, match="unavailable"):
        CloudflareTurnProvider.from_environment(state)

    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    monkeypatch.setenv("CLOUDFLARE_WORKER_TOKEN", " token ")
    configured = CloudflareTurnProvider.from_environment(state)
    assert configured.worker_url == "https://worker.example/turn"
    assert configured.token == "token"

    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"status": "error"})
    )
    with pytest.raises(NarrationProviderError, match="failed"):
        provider("Listen.")

    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: (_ for _ in ()).throw(URLError("offline"))
    )
    with pytest.raises(NarrationProviderError, match="unavailable"):
        provider("Listen.")


def test_transport_retries_once_without_json_mode_after_worker_rejection(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )

    def open_request(request, timeout):
        payload = json.loads(request.data)
        payloads.append(payload)
        if len(payloads) == 1:
            raise HTTPError(
                "https://worker.example/turn",
                502,
                "json mode rejected",
                {},
                BytesIO(b'{"status":"error","code":"AI_JSON_MODE_REJECTED"}'),
            )
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"A recovered proposal."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "A recovered proposal."}]}
    assert payloads[0]["response_format"] == {"type": "json_object"}
    assert "response_format" not in payloads[1]


def test_transport_recovers_once_from_a_malformed_provider_envelope(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response({"narration": '{"segments":[]}'})
        return _Response(
            {"narration": sw_frozen('{"segments":[{"kind":"action","text":"$player.first checks the door."}]}')}
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    assert provider("Listen.") == {
        "segments": [{"kind": "action", "text": sw_frozen("$player.first checks the door.")}]
    }
    assert len(payloads) == 2


def test_transport_keeps_the_finished_segments_of_a_truncated_reply(monkeypatch) -> None:
    """A reply cut off mid-word still costs the player nothing but its unfinished tail."""

    payloads: list[dict[str, object]] = []
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(
            {
                "narration": (
                    '{"segments":[{"kind":"narration","text":"She opens the drawer."},'
                    '{"kind":"narration","text":"The card is co'
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "She opens the drawer."}]}
    assert len(payloads) == 1
    assert state.last_turn_delivery.recovery_used


def test_transport_completes_a_reply_missing_its_final_brace(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = (
        '{"segments":[{"kind":"narration","text":"She lifts the phone."},'
        '{"kind":"narration","text":"The screen catches the light."}],'
        + sw_frozen('"item_facts":{"$friend.first\'s phone":{"place":"in the man\'s hand",')
        + '"condition":["cracked screen"]}}'
    )
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"narration": reply})
    )

    result = provider._request({"system": "", "user": ""})

    assert len(result["segments"]) == 2
    assert result["item_facts"][sw_frozen("$friend.first's phone")]["condition"] == ["cracked screen"]
    assert state.last_turn_delivery.segments_truncated is False
    assert state.last_turn_delivery.recovery_used is False


@pytest.mark.parametrize(
    ("fixture", "speech_texts"),
    [
        (
            FIXTURE_1,
            (
                sw_frozen('She says to herself, "I need to find some clues about $friend.nickname\'s disappearance."'),
                'She reaches for her laptop, saying, "Maybe I can find something on here."',
            ),
        ),
        (
            FIXTURE_2,
            (
                sw_frozen(
                    'She says to herself, "I should check if I have any messages from $friend.nickname," and reaches for the laptop.'  # noqa: E501
                ),
            ),
        ),
        (
            FIXTURE_3,
            (sw_frozen('She says to herself, "I should check if I have any messages from $friend.nickname."'),),
        ),
    ],
)
def test_transport_repairs_unescaped_speech_quotes_without_reasking(monkeypatch, caplog, fixture, speech_texts) -> None:
    payloads: list[dict[str, object]] = []
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response({"narration": sw_frozen(fixture)})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    result = provider._request({"system": "", "user": ""})

    assert [segment["text"] for segment in result["segments"] if segment["text"] in speech_texts] == list(speech_texts)
    assert result["item_facts"] == {
        sw_frozen("$player.first"): {"place": "driver's seat"},
        sw_frozen("$player.first's laptop"): {"place": "passenger seat"},
    }
    assert len(payloads) == 1
    assert provider.request_count == 1
    assert state.last_turn_delivery.recovery_used is False
    repair_logs = [record for record in caplog.records if "unescaped quotes" in record.message]
    assert len(repair_logs) == 1
    assert repair_logs[0].message == "Narration reply had unescaped quotes; repaired (worker host=worker.example)"


def test_transport_repairs_then_salvages_a_truncated_quoted_reply(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = (
        '{"segments":[{"kind":"narration","text":"She opens the drawer."},'
        '{"kind":"narration","text":"She says, "I need clues and rea'
    )

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response({"narration": reply})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "She opens the drawer."}]}
    assert len(payloads) == 1
    assert provider.request_count == 1
    assert state.last_turn_delivery.recovery_used is True


def test_transport_completes_a_reply_missing_two_closing_delimiters(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = '{"segments":[{"kind":"narration","text":"She lifts the phone."}'
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response({"narration": reply})
    )

    result = provider._request({"system": "", "user": ""})

    assert result == {"segments": [{"kind": "narration", "text": "She lifts the phone."}]}
    assert state.last_turn_delivery.segments_truncated is False
    assert state.last_turn_delivery.recovery_used is False


def test_transport_recovers_once_from_a_reply_with_no_salvageable_segment(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response({"narration": '{"segments":[{"kind":"narration","text":"cut off befo'})
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"Recovered."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "Recovered."}]}
    assert len(payloads) == 2
    assert "Your last answer was not valid." in payloads[1]["system"]


def test_transport_recovers_once_when_provider_selects_unavailable_knowledge(monkeypatch, compiled_package) -> None:
    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_a_r1"})
    state = RuntimeState.bootstrap(package)
    _assert_memory_card_in_custody(state)
    state.active_event_ids.add("SL-1A-A")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response(
                {
                    "narration": (
                        '{"segments":[{"kind":"narration","text":"An invalid reveal."}],'
                        '"selected_knowledge_ids":["k_future_unavailable"]}'
                    )
                }
            )
        return _Response(
            {
                "narration": json.dumps(
                    {
                        "segments": [
                            {
                                "kind": "narration",
                                "text": package.knowledge_indexes.by_id["k_sl_1a_a_r1"].statement,
                                "grounding_ids": ["k_sl_1a_a_r1"],
                            }
                        ],
                        "selected_knowledge_ids": ["k_sl_1a_a_r1"],
                    }
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Search the kitchen for signs of what happened.")

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_a_r1"]
    assert len(payloads) == 2
    assert "last answer was not valid" in payloads[1]["system"]
    assert "k_future_unavailable" in payloads[1]["system"]
    # The retry must lead with the response that always validates. Offering only a menu
    # lets the model keep reaching for the reveal the player's intent implies.
    assert "empty list" in payloads[1]["system"]


def test_transport_recovers_once_when_provider_grounds_on_unselected_knowledge(monkeypatch, compiled_package) -> None:
    """Bad grounding must spend the single recovery, not fail the player's turn with HTTP 409."""

    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_a_r1"})
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.add("SL-1A-A")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response(
                {
                    "narration": json.dumps(
                        {
                            "segments": [
                                {
                                    "kind": "narration",
                                    "text": "A recording plays.",
                                    "grounding_ids": ["k_sl_1a_a_r1"],
                                }
                            ],
                            "selected_knowledge_ids": [],
                        }
                    )
                }
            )
        return _Response(
            {
                "narration": (
                    '{"segments":[{"kind":"narration","text":"The drawer sticks, then gives."}],'
                    '"selected_knowledge_ids":[]}'
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Search the kitchen for signs of what happened.")

    assert proposal["segments"][0]["text"] == "The drawer sticks, then gives."
    assert len(payloads) == 2
    assert "last answer was not valid" in payloads[1]["system"]
    # The retry must name the offending ID; a blind retry repeats the same mistake.
    assert "k_sl_1a_a_r1" in payloads[1]["system"]
    assert "grounding_ids" in payloads[1]["system"]


def test_transport_derives_grounding_without_a_recovery_request(monkeypatch, compiled_package) -> None:
    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(
            {
                "narration": (
                    json.dumps(
                        {
                            "segments": [{"kind": "narration", "text": _story_sentence("claim:k_sl_1a_c_r2.says")}],
                        }
                    )[:-1]
                    + ","
                    '"selected_knowledge_ids":["k_sl_1a_c_r2"]}'
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Inspect the gate after the patrol leaves.")

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_c_r2"]
    assert len(payloads) == 1
    assert state.last_turn_delivery.recovery_used is False


def test_transport_auto_selects_one_candidate_when_narration_proves_it(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": (f"{CLAIM_B_R2_SAYS} Her warning is not to trust emergency broadcasts."),
            }
        ],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider(CLAIM_B_R2_SAYS)

    assert result["selected_knowledge_ids"] == ["k_sl_1a_b_r2"]
    assert result["segments"][0]["grounding_ids"] == ["k_sl_1a_b_r0", "k_sl_1a_b_r2"]
    assert result["segments"][1]["text"] == PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r2"].delivery_text
    assert result["segments"][1]["grounding_ids"] == ["k_sl_1a_b_r2", "k_sl_1a_b_r0"]
    assert provider.model_selected_knowledge_ids == ()
    assert provider.recovery_count == 0


def test_authored_handoff_composes_delivery_and_ignores_model_selection(monkeypatch) -> None:
    package = _authored_handoff_package()
    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": sw_frozen("$player.first turns toward the desk."),
                "grounding_ids": ["k_future_unavailable"],
            }
        ],
        "selected_knowledge_ids": ["k_future_unavailable"],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider(CLAIM_B_R2_SAYS)

    assert result["selected_knowledge_ids"] == ["k_sl_1a_b_r2"]
    assert result["segments"] == [
        {
            "kind": "narration",
            "text": sw_frozen("$player.first turns toward the desk."),
            "speaker_id": None,
            "grounding_ids": [],
        },
        {
            "kind": "narration",
            "text": AUTHORED_DELIVERY,
            "speaker_id": None,
            "grounding_ids": ["k_sl_1a_b_r2", "k_sl_1a_b_r0"],
        },
    ]
    assert provider.model_selected_knowledge_ids == ("k_future_unavailable",)
    assert provider.recovery_count == 0


def test_authored_handoff_uses_normal_validation_and_commits_atomically(monkeypatch) -> None:
    package = _authored_handoff_package()
    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {"segments": [{"kind": "narration", "text": "The room settles."}], "selected_knowledge_ids": []}
        ),
    )
    before = state.snapshot()

    proposal = RuntimeEngine(state, provider).turn(CLAIM_B_R2_SAYS)

    assert proposal.selected_knowledge_ids == ("k_sl_1a_b_r2",)
    assert proposal.segments[-1].text == AUTHORED_DELIVERY
    assert Fact(predicate="friend_warning_known", subject="story", value="true") in state.facts.asserted

    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response(
            {
                "segments": [{"kind": "narration", "text": sw_frozen("$theorist.first reveals the protected future.")}],
                "selected_knowledge_ids": [],
            }
        ),
    )

    with pytest.raises(ProposalValidationError):
        RuntimeEngine(state, provider).turn(CLAIM_B_R2_SAYS)

    assert state.snapshot() == before


def test_authored_handoff_prompt_hides_candidate_contract(monkeypatch) -> None:
    package = _authored_handoff_package()
    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant={
            "output_example": (
                '{"segments":[{"kind":"narration","text":"The room settles."}],"selected_knowledge_ids":[]}'
            ),
        },
    )
    captured: list[dict[str, object]] = []

    def open_request(request, timeout):
        captured.append(json.loads(request.data))
        return _Response({"segments": [{"kind": "narration", "text": "The room settles."}]})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    result = provider(CLAIM_B_R2_SAYS)

    assert result["segments"][-1]["text"] == AUTHORED_DELIVERY
    assert len(captured) == 1
    prompt = f"{captured[0]['system']}\n{captured[0]['user']}"
    candidate = next(item for item in package.knowledge.knowledge if item.id == "k_sl_1a_b_r2")
    assert candidate.id not in prompt
    assert candidate.statement not in prompt
    assert "must_convey" not in prompt
    assert "selected_knowledge_ids" not in captured[0]["user"]
    assert "grounding_ids" not in captured[0]["user"]
    assert f"Right after your story, the game will add this: {AUTHORED_DELIVERY}" in prompt
    assert sw_frozen("Write only what leads up to it. Do not have $player.first find anything else.") in prompt


def test_authored_handoff_recovery_keeps_candidate_contract_hidden(monkeypatch) -> None:
    package = _authored_handoff_package()
    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    captured: list[dict[str, object]] = []
    responses = iter(
        [
            {"segments": [{"kind": "narration"}]},
            {"segments": [{"kind": "narration", "text": "The room settles."}]},
        ]
    )

    def open_request(request, timeout):
        captured.append(json.loads(request.data))
        return _Response(next(responses))

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    result = provider(CLAIM_B_R2_SAYS)

    assert result["segments"][-1]["text"] == AUTHORED_DELIVERY
    assert provider.recovery_count == 1
    assert len(captured) == 2
    recovery_system = captured[1]["system"]
    candidate = next(item for item in package.knowledge.knowledge if item.id == "k_sl_1a_b_r2")
    assert candidate.id not in recovery_system
    assert candidate.statement not in recovery_system
    assert "grounding_ids" not in recovery_system
    assert "Do not select a fact." in recovery_system
    assert f"Right after your story, the game will add this: {AUTHORED_DELIVERY}" in recovery_system
    assert sw_frozen("Write only what leads up to it. Do not have $player.first find anything else.") in recovery_system


def test_normal_turn_prompt_omits_authored_handoff_rules(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    captured: dict[str, object] = {}

    def open_request(request, timeout):
        captured["payload"] = json.loads(request.data)
        return _Response({"segments": [{"kind": "narration", "text": "The room settles."}]})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    provider("Search the kitchen for signs of a struggle.")

    prompt = f"{captured['payload']['system']}\n{captured['payload']['user']}"
    assert AUTHORED_DELIVERY not in prompt
    assert "Right after your story, the game will add this: " not in prompt
    assert sw_frozen("Write only what leads up to it. Do not have $player.first find anything else.") not in prompt


def test_authored_handoff_with_positive_selection_example_uses_the_default_example() -> None:
    package = _authored_handoff_package()
    state = RuntimeState.bootstrap(package)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(
        worker_url="",
        token="",
        state=state,
        prompt_variant={"positive_selection_example": True},
    )

    prompt = provider.assemble_turn_prompt(CLAIM_B_R2_SAYS)

    assert DEFAULT_OUTPUT_EXAMPLE in prompt["system"]
    assert "k_sl_1a_b_r2" not in prompt["system"]


def test_harness_selected_candidate_still_uses_the_normal_runtime_resolver(monkeypatch, compiled_package) -> None:
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": _story_sentence("claim:k_sl_1a_c_r2.says", package=package),
            }
        ],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    player_input = "Inspect the gate after the patrol leaves."
    provider_proposal = provider(player_input)
    RuntimeEngine(state, lambda _: provider_proposal).turn(player_input)

    assert "SL-1A-C" in state.fired_event_ids


def test_transport_leaves_ambiguous_or_incomplete_candidates_unselected(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [{"kind": "narration", "text": sw_frozen("$player.first searches the desk and finds a card.")}],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider("Search the desk.")

    assert result["selected_knowledge_ids"] == []
    assert "grounding_ids" not in result["segments"][0]


def test_transport_harness_selection_can_be_disabled_for_comparison(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        prompt_variant={"auto_select_unambiguous_candidates": False},
    )
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": sw_frozen(
                    "$player.first finds $friend.first's hidden $key_evidence.noun and plays the damaged recording."
                ),
            }
        ],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider("Search the desk drawer for evidence.")

    assert result["selected_knowledge_ids"] == []


def test_transport_attributes_a_groupless_statement_and_records_telemetry(monkeypatch) -> None:
    state = RuntimeState.bootstrap(_groupless_3c_package())
    state.current_scene_id = "3C"
    state.facts.assert_fact(Fact(predicate="broadcast_started", subject="story", value="true"))
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {"kind": "narration", "text": "The chamber fills with static."},
            {
                "kind": "narration",
                "text": sw_frozen(
                    "$friend.first broadcasts the captives and $secret_system records to independent networks."
                ),
            },
        ],
        "selected_knowledge_ids": ["k_sl_3c_a_r1"],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider("We broadcast the evidence.")

    assert result["segments"][1]["grounding_ids"] == ["k_sl_3c_a_r1"]
    assert provider.grounding_attributions == ("k_sl_3c_a_r1",)


def test_transport_drops_an_ungrounded_groupless_selection(monkeypatch) -> None:
    state = RuntimeState.bootstrap(_groupless_3c_package())
    state.current_scene_id = "3C"
    state.facts.assert_fact(Fact(predicate="broadcast_started", subject="story", value="true"))
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [{"kind": "narration", "text": "She waits in the corridor and listens to the vents."}],
        "selected_knowledge_ids": ["k_sl_3c_a_r1"],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider("Inspect the corridor.")

    assert result["selected_knowledge_ids"] == []
    assert result["segments"][0].get("grounding_ids", []) == []
    assert provider.grounding_attributions == ()


def test_transport_auto_attributes_a_committed_known_term(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": sw_frozen("$player.first examines $friend.first's phone on the kitchen floor."),
            }
        ],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider(sw_frozen("Look carefully at $friend.first's phone."))

    assert "k_scene_1a_entry" in result["segments"][0]["grounding_ids"]
    assert provider.model_grounding_ids == ()


def test_authored_handoff_auto_attributes_a_committed_known_term() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider.assemble_turn_prompt("Look at the kitchen floor.")
    provider.authored_handoff = SimpleNamespace(candidate=SimpleNamespace(id="k_scene_1a_entry"))
    response = {
        "segments": [{"kind": "narration", "text": sw_frozen("$player.first kneels by the kitchen floor.")}],
        "selected_knowledge_ids": [],
    }

    proposal = provider._parse_eligible_proposal(response)

    assert proposal.segments[0].grounding_ids == ("k_scene_1a_entry",)


def test_authored_handoff_does_not_attribute_an_uncommitted_future_term() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider.assemble_turn_prompt("Search the grounds.")
    provider.authored_handoff = SimpleNamespace(candidate=SimpleNamespace(id="k_scene_1a_entry"))
    future_term = "facility entrance"
    future_owner_ids = PACKAGE.knowledge_indexes.term_to_knowledge[future_term]
    response = {
        "segments": [{"kind": "narration", "text": sw_frozen(f"$player.first approaches the {future_term}.")}],
        "selected_knowledge_ids": [],
    }

    proposal = provider._parse_eligible_proposal(response)

    assert future_owner_ids[0] not in proposal.segments[0].grounding_ids


def test_authored_handoff_clears_model_proposed_selection() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider.assemble_turn_prompt("Look at the kitchen floor.")
    provider.authored_handoff = SimpleNamespace(candidate=SimpleNamespace(id="k_scene_1a_entry"))
    response = {
        "segments": [{"kind": "narration", "text": sw_frozen("$player.first kneels by the kitchen floor.")}],
        "selected_knowledge_ids": ["k_scene_1a_entry"],
    }

    proposal = provider._parse_eligible_proposal(response)

    assert proposal.selected_knowledge_ids == ()


def test_transport_does_not_attribute_an_unavailable_future_term(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    future_term = "facility entrance"
    future_owner_ids = PACKAGE.knowledge_indexes.term_to_knowledge[future_term]
    committed_ids = {item.id for item in KnowledgeProjector().project(state, PLAYER_AUDIENCE, "").committed_knowledge}
    assert len(future_owner_ids) == 1
    assert future_owner_ids[0] not in committed_ids
    reply = {
        "segments": [{"kind": "narration", "text": f"The {future_term} waits beyond the trees."}],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider("Search the grounds.")

    assert future_owner_ids[0] not in result["segments"][0].get("grounding_ids", [])


def test_transport_does_not_duplicate_existing_committed_grounding(monkeypatch) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    RuntimeEngine(state, lambda *args, **kwargs: {"segments": []})._activate_pacing()
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    reply = {
        "segments": [
            {
                "kind": "narration",
                "text": sw_frozen("$friend.first's phone remains on the kitchen floor."),
                "grounding_ids": ["k_scene_1a_entry"],
            }
        ],
        "selected_knowledge_ids": [],
    }
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: _Response(reply))

    result = provider(sw_frozen("Check $friend.first's phone."))

    assert result["segments"][0]["grounding_ids"].count("k_scene_1a_entry") == 1


def test_transport_retries_a_reveal_the_narration_never_delivers(monkeypatch, compiled_package) -> None:
    """Selecting a candidate without telling it must cost a guided retry, not the player's turn."""

    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response(
                {
                    "narration": (
                        '{"segments":[{"kind":"narration","text":"A faint scratch and a few loose screws."}],'
                        '"selected_knowledge_ids":["k_sl_1a_c_r2"]}'
                    )
                }
            )
        return _Response(
            {
                "narration": json.dumps(
                    {
                        "segments": [
                            {
                                "kind": "narration",
                                "text": _story_sentence("claim:k_sl_1a_c_r2.says", package=package),
                                "grounding_ids": ["k_sl_1a_c_r2"],
                            }
                        ],
                        "selected_knowledge_ids": ["k_sl_1a_c_r2"],
                    }
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Inspect the gate after the patrol leaves.")

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_c_r2"]
    assert len(payloads) == 2
    assert "k_sl_1a_c_r2" in payloads[1]["system"]
    # The correction must say what is missing: the telling, not just the ID.
    assert "would never learn it" in payloads[1]["system"]


def test_transport_retries_a_partially_conveyed_reveal(monkeypatch, compiled_package) -> None:
    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_d_r1"})
    state = RuntimeState.bootstrap(package)
    _assert_memory_card_in_custody(state)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-D")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response(
                {
                    "narration": (
                        sw_frozen(
                            '{"segments":[{"kind":"narration","text":"$friend.first fears the emergency broadcasts.",'
                        )
                        + '"grounding_ids":["k_sl_1a_d_r1"]}],"selected_knowledge_ids":["k_sl_1a_d_r1"]}'
                    )
                }
            )
        return _Response(
            {
                "narration": json.dumps(
                    {
                        "segments": [
                            {
                                "kind": "narration",
                                "text": package.knowledge_indexes.by_id["k_sl_1a_d_r1"].statement,
                                "grounding_ids": ["k_sl_1a_d_r1"],
                            }
                        ],
                        "selected_knowledge_ids": ["k_sl_1a_d_r1"],
                    }
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider(sw_frozen("Read $friend.first's research files."))

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_d_r1"]
    assert len(payloads) == 2
    assert sw_frozen("$key_evidence.noun") in payloads[1]["system"]
    assert "must_convey" in payloads[1]["system"]
    assert state.last_turn_delivery.must_convey_misses == ("k_sl_1a_d_r1",)
    assert state.last_turn_delivery.recovery_used is True
    assert state.last_turn_delivery.fallback_used is False


def test_transport_drops_a_reveal_it_will_not_narrate_rather_than_committing_it(monkeypatch) -> None:
    """A provider that never delivers the reveal loses the selection, not the turn."""

    payloads: list[dict[str, object]] = []
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(
            {
                "narration": (
                    '{"segments":[{"kind":"narration","text":"A faint scratch and a few loose screws."}],'
                    '"selected_knowledge_ids":["k_sl_1a_b_r2"]}'
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Look under the workstation.")

    assert proposal["selected_knowledge_ids"] == []
    assert proposal["segments"][0]["text"] == "A faint scratch and a few loose screws."
    assert len(payloads) == 2


def test_transport_accepts_grounding_on_the_selected_candidate(monkeypatch, compiled_package) -> None:
    payloads: list[dict[str, object]] = []
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(
            {
                "narration": json.dumps(
                    {
                        "segments": [
                            {
                                "kind": "narration",
                                "text": _story_sentence("claim:k_sl_1a_c_r2.says", package=package),
                                "grounding_ids": ["k_sl_1a_c_r2"],
                            }
                        ],
                        "selected_knowledge_ids": ["k_sl_1a_c_r2"],
                    }
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Inspect the gate after the patrol leaves.")

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_c_r2"]
    assert len(payloads) == 1, "grounding on the selected candidate must not spend a recovery"


@pytest.mark.parametrize(
    ("segments", "selected"),
    [
        pytest.param(
            [{"kind": "narration", "text": "Two reveals at once."}],
            ["k_sl_1a_b_r1", "k_sl_1a_b_r2"],
            id="more than one selection",
        ),
        pytest.param(
            [{"kind": "narration", "text": "An unearned reveal."}],
            ["k_future_unavailable"],
            id="selection outside this turn's candidates",
        ),
        pytest.param(
            [{"kind": "narration", "text": "A grounded claim.", "grounding_ids": ["k_sl_1a_b_r2"]}],
            [],
            id="grounding that is neither committed nor selected",
        ),
    ],
)
def test_transport_precheck_mirrors_the_resolver_rules(segments, selected) -> None:
    """Every provider-facing rule the resolver enforces must also fail the transport pre-check.

    A rule the resolver rejects but the transport accepts reaches the player as a
    hard turn failure instead of spending the transport's one recovery attempt.
    """

    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    projector = KnowledgeProjector()
    projection = projector.project(state, PLAYER_AUDIENCE, "Search the drawer.")
    provider_proposal = parse_turn_proposal({"segments": segments, "selected_knowledge_ids": selected})

    with pytest.raises(ProposalValidationError):
        SelectedRevealResolver(PACKAGE).resolve(state, projection, provider_proposal, projector, "Search the drawer.")

    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    provider.last_projection = projection
    with pytest.raises(RuntimeContractError):
        provider._parse_eligible_proposal({"segments": segments, "selected_knowledge_ids": selected})


def test_turn_prompt_matches_what_the_turn_actually_offers(monkeypatch, compiled_package) -> None:
    """A quiet turn must not invite a selection, and an offered reveal must be claimed.

    Inventing an ID on a quiet turn costs the player the turn; declining an earned
    reveal costs the story its progress and stalls the scene.
    """

    payloads: list[dict[str, object]] = []

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The room stays quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    package = compiled_package({"k_sl_1a_c_r1", "k_sl_1a_c_r2"})
    state = RuntimeState.bootstrap(package)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    provider("Inspect the room.")
    assert provider.last_projection is not None and provider.last_projection.candidates == ()
    quiet_prompt = payloads[-1]["user"]
    assert "This turn has no candidates." in quiet_prompt
    assert (
        "When one or more offered candidates match the player's action, randomly pick one candidate" not in quiet_prompt
    )
    assert '"grounding_ids":[' not in payloads[-1]["system"]
    assert '"selected_knowledge_ids":[]' in payloads[-1]["system"]

    state.facts.assert_fact(Fact(predicate="friend_warning_known", subject="story", value="true"))
    state.active_event_ids.add("SL-1A-C")
    provider("Inspect the gate after the patrol leaves.")
    offered_prompt = payloads[-1]["user"]
    # An offered reveal is a duty, not an option: permissive wording let the model
    # narrate the earned moment without committing it, stalling the scene.
    assert (
        "When one or more offered candidates match the player's action, randomly pick one candidate" in offered_prompt
    )
    assert "k_sl_1a_c_r2" in payloads[-1]["user"], "the offered candidate IDs must be named"
    assert "you must say this" in offered_prompt
    assert "This turn has no candidates." not in offered_prompt
    offered_id = provider.last_projection.candidates[0].id
    assert offered_id in payloads[-1]["user"], "the offered candidate must still reach the model"
    # The coupled selection example remains a bench-only experiment until its
    # live selection rate meets the reliability bar. Ordinary play retains the
    # neutral example.
    assert '"grounding_ids":[' not in offered_prompt
    assert '"selected_knowledge_ids":[]' in payloads[-1]["system"]


def test_recovery_hint_tells_the_provider_a_quiet_turn_offers_nothing(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response(
                {
                    "narration": (
                        '{"segments":[{"kind":"narration","text":"An invented reveal."}],'
                        '"selected_knowledge_ids":["k_sl_3c_e_r1"]}'
                    )
                }
            )
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The room stays quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    provider("Inspect the room.")

    assert len(payloads) == 2
    assert "This turn has no candidates." in payloads[1]["user"]


def test_persistently_ineligible_selection_keeps_the_narration_and_commits_nothing(monkeypatch) -> None:
    """A provider that will not correct itself must not cost the player the turn.

    The narration is kept, the selection and grounding are dropped, so the runtime
    can commit nothing unearned and the player still gets a story beat.
    """

    payloads: list[dict[str, object]] = []
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(
            {
                "narration": (
                    '{"segments":[{"kind":"narration","text":"The drawer scrapes open.",'
                    '"grounding_ids":["k_future_unavailable"]}],'
                    '"selected_knowledge_ids":["k_future_unavailable"]}'
                )
            }
        )

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = provider("Open the drawer under the workstation.")

    assert len(payloads) == 2, "the provider still gets exactly one guided recovery"
    assert proposal["selected_knowledge_ids"] == []
    assert proposal["segments"] == [{"kind": "narration", "text": "The drawer scrapes open."}]

    # The sanitized shape must satisfy the runtime rule that rejected it.
    projector = KnowledgeProjector()
    projection = projector.project(state, PLAYER_AUDIENCE, "Open the drawer under the workstation.")
    resolved, _ = SelectedRevealResolver(PACKAGE).resolve(
        state, projection, parse_turn_proposal(proposal), projector, "Open the drawer under the workstation."
    )
    assert resolved.selected_knowledge_ids == ()
    assert resolved.events == ()


def test_unparseable_reply_is_still_refused(monkeypatch) -> None:
    """Sanitizing an ineligible selection must not soften a reply we cannot read at all."""

    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response({"narration": '{"segments":[]}'}),
    )

    with pytest.raises(NarrationProviderError, match="invalid proposal"):
        provider("Listen.")


def test_transport_reports_safe_contract_shape_after_failed_recovery(monkeypatch) -> None:
    payloads: list[dict[str, object]] = []
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    with pytest.raises(NarrationProviderError) as caught:
        provider("Listen.")

    assert caught.value.status_code == 502
    assert caught.value.error_code == "INVALID_PROPOSAL"
    assert caught.value.message.endswith("segments:too_short)")
    assert len(payloads) == 2


def test_transport_preserves_worker_capacity_classification(monkeypatch, caplog) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )
    error = HTTPError(
        "https://worker.example/turn",
        429,
        "capacity",
        {},
        BytesIO(b'{"status":"error","code":"AI_CAPACITY_EXCEEDED"}'),
    )
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: (_ for _ in ()).throw(error))

    with (
        caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"),
        pytest.raises(NarrationProviderError) as caught,
    ):
        provider("Listen.")
    assert caught.value.status_code == 429
    assert caught.value.message == "narration service is at capacity"
    assert any("AI_CAPACITY_EXCEEDED" in record.getMessage() for record in caplog.records)


def test_transport_marks_untyped_worker_errors_for_diagnosis(monkeypatch) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )
    error = HTTPError("https://worker.example/turn", 502, "failure", {}, None)
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: (_ for _ in ()).throw(error))

    with pytest.raises(NarrationProviderError) as caught:
        provider("Listen.")
    assert caught.value.error_code == "UNKNOWN"


def test_unsalvageable_worker_response_fails_closed_after_one_recovery_and_logs_decode_cause(
    monkeypatch, caplog
) -> None:
    payloads: list[dict[str, object]] = []
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )

    def open_request(request, **_kwargs):
        payloads.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"cut off befo'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    with (
        caplog.at_level(logging.WARNING, logger="storygame.runtime.cloudflare"),
        pytest.raises(NarrationProviderError, match="unavailable"),
    ):
        provider("Listen.")

    assert len(payloads) == 2
    assert "Your last answer was not valid." in payloads[1]["system"]
    assert payloads[1]["system"].count(NARRATION_ONLY_RULE) == 1
    assert any(
        record.levelno >= logging.WARNING and "JSONDecodeError" in record.getMessage() for record in caplog.records
    )


@pytest.mark.parametrize(("status", "expected"), ((429, 429), (500, 502)))
def test_transport_maps_http_failures(monkeypatch, status, expected) -> None:
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=RuntimeState.bootstrap(PACKAGE),
    )
    error = HTTPError("https://worker.example/turn", status, "failure", {}, None)
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", lambda *_args, **_kwargs: (_ for _ in ()).throw(error))

    with pytest.raises(NarrationProviderError) as caught:
        provider("Listen.")
    assert caught.value.status_code == expected


def test_opening_prompt_carries_the_authored_scene_frame_without_player_input(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def open_request(request, timeout):
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house is silent."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    assert provider.opening() == {"segments": [{"kind": "narration", "text": "The house is silent."}]}
    assert (
        "The player already read the entry text. Write only what comes next. Keep the same voice and tense."
        in captured["payload"]["user"]
    )
    opening_instruction = captured["payload"]["system"]
    opening_lines = opening_instruction.splitlines()
    describe_line = "Describe each scene in 2-3 paragraphs of 2-3 short sentences, then stop immediately."
    write_line = "Write each paragraph as one segment and return only JSON in this form:"
    assert opening_lines[opening_lines.index(describe_line) + 1] == NARRATION_ONLY_RULE
    assert opening_lines[opening_lines.index(NARRATION_ONLY_RULE) + 1] == write_line
    assert opening_instruction.count(NARRATION_ONLY_RULE) == 1
    assert "Do not say anything that goes against the entry text or the beat details." in captured["payload"]["user"]
    assert "Do not make up new objects, clues, or things inside containers." in captured["payload"]["user"]
    assert "When the player gives a thing to someone, that person takes it." not in captured["payload"]["user"]
    assert "Keep each object where the scene puts it." in captured["payload"]["user"]
    assert sw_frozen("$friend.first's phone is on the kitchen floor.") in captured["payload"]["user"]
    user = captured["payload"]["user"]
    assert "<player_input>" not in user
    beat = PACKAGE.scenes[0].opening_beat
    assert _rendered_character_line("player") in user
    assert sw_frozen("The scene takes place at $friend.first's kitchen.") in user
    objective = PACKAGE.scenes[0].metadata.objective
    assert f"objective is to {objective[0].lower()}{objective[1:]}." in user

    def _bare_beat(value: str) -> str:
        return " ".join(value.replace("*", "").replace(">", "").replace("#", "").split())

    assert all(f"- {d}" in user for d in beat.details)
    assert _bare_beat(beat.prose) not in _bare_beat(user)
    assert "1A" not in user


def test_request_size_stays_flat_as_the_story_accumulates(monkeypatch) -> None:
    """A late-game turn must not carry a multiple of an early turn's context.

    Context grew three ways at once: committed knowledge accumulated for the whole
    story, the identical list was repeated as sayable_knowledge, and every speaker
    carried another full projection. Together they timed out Act 3 turns.
    """

    captured: list[dict[str, object]] = []

    def open_request(request, timeout):
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"ok"}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    def context_bytes(scene_id: str, established: bool) -> int:
        state = RuntimeState.bootstrap(PACKAGE)
        state.current_scene_id = scene_id
        state.phase = next(
            scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id
        )
        if established:
            for fact_id in sorted(PACKAGE.world.facts):
                state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)("Act.")
        context = captured[-1]["user"]
        return len(context.encode())

    opening = context_bytes("1A", established=False)
    endgame = context_bytes("3C", established=True)

    assert endgame < 12_000, f"late-game context grew to {endgame} bytes"
    assert endgame < opening * 12, "late-game context must not balloon relative to the opening"

    # The player context must not repeat the speakers' dialogue basis.
    context = captured[-1]["user"]
    assert "sayable_knowledge" not in context
    assert "may say this aloud:" in context


def test_prompts_forbid_echoing_the_request(monkeypatch) -> None:
    """A provider that echoed the request back cost the player a turn with HTTP 502.

    The reply carried knowledge_context, player_input and response_schema instead of
    a proposal, which is unparseable and so cannot be salvaged after the fact.
    """

    payloads: list[dict[str, object]] = []

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        if len(payloads) == 1:
            return _Response({"narration": '{"player_input":"x","knowledge_context":{},"response_schema":{}}'})
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"A recovered proposal."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "A recovered proposal."}]}
    assert "Do not repeat the request's labels back." in payloads[0]["user"]
    assert "Do not repeat the request's labels." in payloads[1]["system"]


def test_one_transient_connection_failure_does_not_lose_the_turn(monkeypatch) -> None:
    """A momentary connection failure ended a thirty-turn playthrough on its third turn."""

    attempts: list[int] = []

    def open_request(request, timeout):
        attempts.append(1)
        if len(attempts) == 1:
            raise URLError("connection reset")
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The corridor holds."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    assert provider("Listen.") == {"segments": [{"kind": "narration", "text": "The corridor holds."}]}
    assert len(attempts) == 2


def test_a_sustained_outage_still_fails_closed(monkeypatch) -> None:
    attempts: list[int] = []

    def open_request(request, timeout):
        attempts.append(1)
        raise URLError("offline")

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    with pytest.raises(NarrationProviderError, match="unavailable"):
        provider("Listen.")
    assert len(attempts) == 2, "exactly one retry, never an unbounded loop"


def test_turn_omits_the_scene_entry_text_and_its_protected_beat(monkeypatch) -> None:
    """The player already read the entry text when the scene opened.

    Resending it every turn made the narrator re-arrive at the scene. Protected beats
    and terms must still stay out.
    """

    captured: list[dict[str, object]] = []

    def open_request(request, timeout):
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"ok"}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    for scene_id in ("1A", "2B", "3C"):
        state = RuntimeState.bootstrap(PACKAGE)
        state.current_scene_id = scene_id
        state.phase = next(
            scene.metadata.freytag_phase for scene in PACKAGE.scenes if scene.metadata.scene_id == scene_id
        )
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)("Act.")
        user = captured[-1]["user"]
        scene = next(item for item in PACKAGE.scenes if item.metadata.scene_id == scene_id)

        assert scene.metadata.entry_text.strip().splitlines()[0] not in user, f"{scene_id} resent its entry text"
        assert scene.opening_beat.prose not in user, f"{scene_id} leaked its opening beat prose"
        assert "janus" not in user.casefold(), f"{scene_id} leaked protected knowledge into an ordinary turn"


def test_instruction_points_at_the_statement_for_a_candidate_with_no_groups(monkeypatch, compiled_package) -> None:
    """A reveal with no must_convey groups must still be deliverable.

    Fifty-three of the story's sixty-one reveals declare no groups. An earlier
    instruction told the model to convey a candidate "through the beat plus its
    must_convey groups", which names nothing at all for those reveals, and
    scene 3C - whose ten reveals all declare no groups - stalled twice in
    hosted playthroughs because nothing ever committed.
    """

    package = compiled_package({"k_sl_1a_a_r1"}, strip_must_convey=True)
    state = RuntimeState.bootstrap(package)
    _assert_memory_card_in_custody(state)
    state.active_event_ids.add("SL-1A-A")
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    captured: dict[str, object] = {}

    def open_request(request, *_args, **_kwargs):
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"A reply."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider("Search the kitchen for signs of what happened.")

    assert "Candidate k_sl_1a_a_r1" in captured["payload"]["user"]
    assert (
        "What the player learns: " + package.knowledge_indexes.by_id["k_sl_1a_a_r1"].statement
        in captured["payload"]["user"]
    )
    assert "must say this" not in captured["payload"]["user"]


def _instruction_for(prompt_variant, candidates) -> str:
    """Build a turn's rule block directly, without a worker or a live projection."""

    provider = CloudflareTurnProvider.__new__(CloudflareTurnProvider)
    provider.state = RuntimeState.bootstrap(PACKAGE)
    provider.prompt_variant = prompt_variant
    provider.last_projection = SimpleNamespace(candidates=candidates, handoff_deliveries=())
    return "\n".join(CloudflareTurnProvider._turn_rules(provider))


NO_CANDIDATE_RULE = "This turn has no candidates. Leave selected_knowledge_ids empty."


def test_turn_rules_name_possessive_items_in_the_current_scene() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    rules = provider._turn_rules()

    assert (
        sw_frozen(
            "Say who owns a thing the first time you name it: $friend.first's phone, $player.first's phone, "
            "$player.first's laptop, $player.first's watch."
        )
        in rules
    )
    assert (
        sw_frozen(
            "$friend.first's phone stores only $friend.first's things. $player.first's phone stores only "
            "$player.first's things. $player.first's laptop stores only $player.first's things. "
            "$player.first's watch stores only $player.first's things."  # noqa: E501
        )
        in rules
    )


def test_turn_rules_omit_unplaced_possessive_scene_item() -> None:
    memory_card = next(item for item in PACKAGE.world.items if item.id == "key_evidence")
    custom_card = memory_card.model_copy(update={"name": "Avery's hidden card"})
    custom_world = PACKAGE.world.model_copy(
        update={"items": tuple(custom_card if item.id == memory_card.id else item for item in PACKAGE.world.items)}
    )
    provider = CloudflareTurnProvider(
        worker_url="", token="", state=RuntimeState.bootstrap(PACKAGE.model_copy(update={"world": custom_world}))
    )

    rules = provider._turn_rules()

    assert "Avery's hidden card" not in " ".join(rules)
    assert (
        sw_frozen(
            "Say who owns a thing the first time you name it: $friend.first's phone, $player.first's phone, "
            "$player.first's laptop, $player.first's watch."
        )
        in rules
    )


def test_turn_rules_omit_guarded_placement_after_fact_is_asserted() -> None:
    archive = next(item for item in PACKAGE.world.items if item.id == "evidence_case")
    custom_archive = archive.model_copy(update={"name": sw_frozen("$executive.first's $evidence_case.noun")})
    custom_world = PACKAGE.world.model_copy(
        update={"items": tuple(custom_archive if item.id == archive.id else item for item in PACKAGE.world.items)}
    )
    scene = next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "3C")
    metadata = scene.metadata.model_copy(
        update={
            "item_ids": (*scene.metadata.item_ids, "evidence_case"),
            "item_placements": {
                "evidence_case": ItemPlacement(
                    placement=sw_frozen("with $executive.first in her hands"), while_fact_false="case_secured"
                )
            },
        }
    )
    package = PACKAGE.model_copy(update={"world": custom_world})
    package = package.model_copy(
        update={
            "scenes": tuple(
                scene.model_copy(update={"metadata": metadata}) if item is scene else item for item in package.scenes
            )
        }
    )
    state = RuntimeState.bootstrap(package)
    state.current_scene_id = "3C"
    refusals = apply_scene_placements(package, state.facts, "3C")
    assert refusals == ()
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    assert (
        sw_frozen("$executive.first's $evidence_case.noun is with $executive.first in her hands.")
        in provider._turn_rules()
    )

    state.facts.assert_fact(Fact(predicate="case_secured", subject="story", value="true"))
    apply_world_effects(package, state.facts)

    assert not any(sw_frozen("$executive.first's $evidence_case.noun") in rule for rule in provider._turn_rules())


def test_opening_rules_omit_unplaced_memory_card(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def open_request(request, **_kwargs: object) -> _Response:
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house is quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(
        worker_url="https://worker.example/turn", token="", state=RuntimeState.bootstrap(PACKAGE)
    )

    provider.opening()

    assert sw_frozen("$friend.first's $key_evidence.noun") not in captured["payload"]["user"]
    assert (
        sw_frozen(
            "Say who owns a thing the first time you name it: $friend.first's phone, $player.first's phone, "
            "$player.first's laptop, $player.first's watch."
        )
        in captured["payload"]["user"]
    )
    assert (
        sw_frozen(
            "$friend.first's phone stores only $friend.first's things. $player.first's phone stores only "
            "$player.first's things. $player.first's laptop stores only $player.first's things. "
            "$player.first's watch stores only $player.first's things."  # noqa: E501
        )
        in captured["payload"]["user"]
    )


def test_opening_rules_omit_ownership_rule_when_scene_items_are_not_possessive(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def open_request(request, **_kwargs: object) -> _Response:
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house is quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = "2A"
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)

    provider.opening()

    assert "stores only" not in captured["payload"]["user"]


@pytest.mark.parametrize(
    ("absent_rule_text", "scene_id"),
    [
        pytest.param(
            "owner",
            "2A",
            id="turn_rules_omit_owner_rule_when_scene_items_are_not_possessive",
        ),
        pytest.param(
            "kitchen floor",
            "2A",
            id="turn_rules_omit_item_placement_when_scene_has_none",
        ),
    ],
)
def test_turn_rules_omit_inapplicable_scene_rules(absent_rule_text: str, scene_id: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    state.current_scene_id = scene_id
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    assert not any(absent_rule_text in rule for rule in provider._turn_rules())


def test_turn_rules_derive_owner_name_from_the_package() -> None:
    phone = next(item for item in PACKAGE.world.items if item.id == "friend_phone")
    custom_phone = phone.model_copy(update={"name": "Avery's handset"})
    custom_world = PACKAGE.world.model_copy(
        update={"items": tuple(custom_phone if item.id == phone.id else item for item in PACKAGE.world.items)}
    )
    custom_package = PACKAGE.model_copy(update={"world": custom_world})
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(custom_package))

    rules = provider._turn_rules()

    assert "Avery's handset" in next(rule for rule in rules if "Say who owns" in rule)


@pytest.mark.parametrize(
    "expected_rule",
    [
        pytest.param(
            sw_frozen("$friend.first's phone is on the kitchen floor."),
            id="turn_rules_include_authored_item_placement",
        ),
        pytest.param(
            sw_frozen("$player.first's laptop is on the center console of $player.first's truck."),
            id="turn_rules_include_players_laptop_placement",
        ),
    ],
)
def test_turn_rules_include_authored_item_placements(expected_rule: str) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    assert expected_rule in provider._turn_rules()


def test_item_placement_rule_uses_package_name_and_placement() -> None:
    phone = next(item for item in PACKAGE.world.items if item.id == "friend_phone")
    custom_phone = phone.model_copy(update={"name": "Avery's handset"})
    custom_world = PACKAGE.world.model_copy(
        update={"items": tuple(custom_phone if item.id == phone.id else item for item in PACKAGE.world.items)}
    )
    scene = PACKAGE.scenes[0]
    custom_metadata = scene.metadata.model_copy(update={"item_placements": {"friend_phone": "beneath the window"}})
    custom_scene = scene.model_copy(update={"metadata": custom_metadata})
    custom_package = PACKAGE.model_copy(update={"world": custom_world, "scenes": (custom_scene, *PACKAGE.scenes[1:])})
    provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(custom_package))

    assert "Avery's handset is beneath the window." in provider._turn_rules()


def test_guarded_item_placement_rule_tracks_guard_fact() -> None:
    scene = PACKAGE.scenes[0]
    synthetic_item = next(item for item in PACKAGE.world.items if item.id == "friend_phone").model_copy(
        update={"id": "synthetic_item", "name": "Test item"}
    )
    custom_world = PACKAGE.world.model_copy(update={"items": (*PACKAGE.world.items, synthetic_item)})
    metadata = scene.metadata.model_copy(
        update={
            "item_ids": (*scene.metadata.item_ids, "synthetic_item"),
            "item_placements": {
                "synthetic_item": ItemPlacement(
                    placement="beneath the test desk",
                    while_fact_false="key_evidence_recovered",
                )
            },
        }
    )
    custom_package = PACKAGE.model_copy(
        update={"world": custom_world, "scenes": (scene.model_copy(update={"metadata": metadata}), *PACKAGE.scenes[1:])}
    )
    state = RuntimeState.bootstrap(custom_package)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    assert "Test item is beneath the test desk." in provider._turn_rules()

    _assert_memory_card_in_custody(state)
    assert "Test item is beneath the test desk." not in provider._turn_rules()


def test_true_guarded_item_placement_rule_appears_after_fact() -> None:
    scene = PACKAGE.scenes[0]
    synthetic_item = next(item for item in PACKAGE.world.items if item.id == "friend_phone").model_copy(
        update={"id": "synthetic_item", "name": "Test item"}
    )
    custom_world = PACKAGE.world.model_copy(update={"items": (*PACKAGE.world.items, synthetic_item)})
    metadata = scene.metadata.model_copy(
        update={
            "item_ids": (*scene.metadata.item_ids, "synthetic_item"),
            "item_placements": {
                "synthetic_item": ItemPlacement(
                    placement=sw_frozen("with $player.first"), while_fact_true="key_evidence_recovered"
                )
            },
        }
    )
    custom_package = PACKAGE.model_copy(
        update={"world": custom_world, "scenes": (scene.model_copy(update={"metadata": metadata}), *PACKAGE.scenes[1:])}
    )
    state = RuntimeState.bootstrap(custom_package)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    assert sw_frozen("Test item is with $player.first.") not in provider._turn_rules()
    _assert_memory_card_in_custody(state)
    assert sw_frozen("Test item is with $player.first.") in provider._turn_rules()


def test_setting_facts_follow_placements_in_opening_and_turn_rules(monkeypatch) -> None:
    scene = PACKAGE.scenes[0]
    metadata = scene.metadata.model_copy(
        update={
            "item_placements": {"friend_phone": "beneath the test window"},
            "setting_facts": ("The test shutters are closed.",),
        }
    )
    custom_package = PACKAGE.model_copy(
        update={"scenes": (scene.model_copy(update={"metadata": metadata}), *PACKAGE.scenes[1:])}
    )
    state = RuntimeState.bootstrap(custom_package)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    rules = provider._turn_rules()

    assert rules.index(sw_frozen("$friend.first's phone is beneath the test window.")) < rules.index(
        "The test shutters are closed."
    )

    captured: dict[str, object] = {}

    def open_request(request, **_kwargs: object) -> _Response:
        captured["payload"] = json.loads(request.data)
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The room is still."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider.opening()
    user = captured["payload"]["user"]
    assert user.index(sw_frozen("$friend.first's phone is beneath the test window.")) < user.index(
        "The test shutters are closed."
    )

    unset_metadata = metadata.model_copy(update={"item_placements": {}, "setting_facts": ()})
    unset_package = PACKAGE.model_copy(
        update={"scenes": (scene.model_copy(update={"metadata": unset_metadata}), *PACKAGE.scenes[1:])}
    )
    unset_provider = CloudflareTurnProvider(worker_url="", token="", state=RuntimeState.bootstrap(unset_package))
    assert "The test shutters are closed." not in unset_provider._turn_rules()


def _capture_scene_1a_pre_reveal_prompts(monkeypatch) -> list[dict[str, object]]:
    payloads: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        payloads.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house is quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(
        state, CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    )
    engine.opening()
    engine.turn("Search the kitchen.")
    engine.turn("Check the back door.")
    return payloads


def test_real_scene_1a_pre_reveal_prompts_keep_the_card_location_out(monkeypatch) -> None:
    payloads = _capture_scene_1a_pre_reveal_prompts(monkeypatch)

    for payload in payloads:
        body = json.dumps(payload, ensure_ascii=False).casefold()
        assert "taped" not in body
        assert sw_frozen("hidden $key_evidence.noun") not in body
        assert "hidden card" not in body
        assert "under a drawer" not in body
        assert "beneath a drawer" not in body
        assert "under the drawer" not in body
        assert "beneath the drawer" not in body
        assert "drawer carved with" not in body
        assert "drawer is shut.".casefold() not in body


def test_real_scene_1a_rejects_unearned_initials_on_unrelated_turns(monkeypatch) -> None:
    visible_carving = sw_frozen(
        sw(
            "$player.first's initials, $player.initials.upper, are newly carved into a drawer"
            " of $friend.first's workstation. $player.first did not carve them."
        )  # noqa: E501
    )

    reply_text = visible_carving

    def open_request(_request, **_kwargs: object) -> _Response:
        return _Response({"narration": json.dumps({"segments": [{"kind": "narration", "text": reply_text}]})})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(
        state, CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    )

    commands = (
        "Search the kitchen.",
        "Check the back door.",
        "Look at the overturned chair.",
        "Look around the living room.",
    )
    for turn_index, player_input in enumerate(commands):
        reply_text = visible_carving
        with pytest.raises(ProposalValidationError, match="guarded term"):
            engine.turn(player_input)
        assert state.turn_index == turn_index
        assert not state.facts.matching("drawer_initials_found", subject="story")
        reply_text = "The house remains quiet."
        engine.turn(player_input)
        assert state.turn_index == turn_index + 1


def test_scene_1a_hidden_canon_stays_out_of_beats_and_pre_reveal_prompts(monkeypatch) -> None:
    scene_source = yaml.safe_load(
        Path("data/stories/continuity-initiative/source/scenes/1A.yaml").read_text(encoding="utf-8")
    )
    hidden_canon = next(line for line in scene_source["brief"].splitlines() if line.startswith("**Hidden canon:**"))
    scene = PACKAGE.scenes[0]
    beat_text = " ".join(f"{beat.prose} {' '.join(beat.details)}" for beat in scene.beats.values()).casefold()
    assert hidden_canon.casefold() not in beat_text

    payloads = _capture_scene_1a_pre_reveal_prompts(monkeypatch)
    assert all(
        hidden_canon.casefold() not in json.dumps(payload, ensure_ascii=False).casefold() for payload in payloads
    )


def test_reveal_delivery_locates_card_and_clears_card_placement_rules(monkeypatch) -> None:
    state = _staged_scene_1a_state()
    _activate_card_reading(state)
    payloads: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        payloads.append(json.loads(request.data))
        return _Response({"segments": [{"kind": "narration", "text": "The drawer opens."}]})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    proposal = provider(sw_frozen("Play the damaged recording on $friend.first's $key_evidence.noun."))

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_b_r2"]
    assert "emergency broadcasts" in proposal["segments"][-1]["text"]
    assert sw("$player.initials.upper") not in proposal["segments"][-1]["text"]
    assert any(
        sw_frozen("$friend.first's $key_evidence.noun is with $player.first.") in rule
        for rule in provider._turn_rules()
    )


def test_turn_rules_sharpen_the_authored_place_rule() -> None:
    rules = _instruction_for(None, ()).splitlines()

    assert "Use the places and details the story gives you." in rules
    assert "Keep each object where the scene puts it." in rules
    assert "Finish each action the player gives." in rules
    assert "A thing the player holds is in their hand until the story puts it away." in rules
    assert "When the player gives a thing to someone, that person takes it." in rules
    assert (
        rules[rules.index("When the player gives a thing to someone, that person takes it.") + 1]
        == "When the player talks to someone, that person answers."
    )
    assert sw_frozen("Only show $player.first doing what the player said.") in rules
    assert (
        "Finish each action the player gives." + " " + sw_frozen("Only show $player.first doing what the player said.")
    ) not in rules
    assert sw_frozen("Answer what the player did. Only show $player.first doing what the player said.") not in rules


def test_turn_rules_keep_held_thing_in_hand() -> None:
    rules = _instruction_for(None, ()).splitlines()
    held_thing_rule = "A thing the player holds is in their hand until the story puts it away."

    finish_index = rules.index("Finish each action the player gives.")
    assert rules[finish_index + 1] == held_thing_rule

    provider = CloudflareTurnProvider.__new__(CloudflareTurnProvider)
    provider.state = RuntimeState.bootstrap(PACKAGE)
    assert held_thing_rule not in provider._constant_opening_rules()


def test_selection_duty_uses_one_random_choice_rule() -> None:
    rules = _instruction_for(None, ("k_candidate",)).splitlines()

    assert (
        rules.count(
            "When one or more offered candidates match the player's action, randomly pick one candidate from that "
            "list and put its ID in selected_knowledge_ids."
        )
        == 1
    )


def test_candidate_prompt_includes_earning_cue_and_a_selected_example(compiled_package) -> None:
    package = compiled_package({"k_sl_1a_a_r1"})
    state = RuntimeState.bootstrap(package)
    engine = RuntimeEngine(state, lambda *_args, **_kwargs: {"segments": []})
    engine._activate_pacing()
    state.turn_index = 1
    engine._activate_pacing()
    provider = CloudflareTurnProvider(
        worker_url="", token="", state=state, prompt_variant={"positive_selection_example": True}
    )

    prompt = provider.assemble_turn_prompt("Inspect the back door.")

    assert (
        "Earn it when the player examines the back door, its frame or its deadbolt."
        in provider._section_user_prompt(prompt["context"])
    )
    assert '"selected_knowledge_ids":["k_sl_1a_a_r1"]' in prompt["system"]
    assert '"grounding_ids":["k_sl_1a_a_r1"]' in prompt["system"]


def test_nonmatching_turn_hides_migrated_candidates_but_keeps_projection() -> None:
    state = _staged_scene_1a_state()
    _activate_card_reading_at_laptop(state)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt("Search the kitchen for signs of a struggle.")

    migrated = {"k_sl_1a_b_r1", "k_sl_1a_b_r2"}
    assert provider.last_projection is not None
    assert migrated <= {candidate.id for candidate in provider.last_projection.candidates}
    assert migrated.isdisjoint(provider.prompt_candidate_ids)
    user = provider._section_user_prompt(prompt["context"])
    assert all(f"Candidate {candidate_id}" not in user for candidate_id in migrated)
    assert all(f"Put {candidate_id}" not in user for candidate_id in migrated)


def test_model_selection_of_migrated_candidate_on_nonmatching_turn_does_not_commit(monkeypatch) -> None:
    state = _staged_scene_1a_state(_package_without_authored_fields(PACKAGE, {"k_sl_1a_a_r1"}))
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    response = {
        "segments": [
            {
                "kind": "narration",
                "text": sw_frozen("$player.first searches the room and finds nothing useful."),
                "grounding_ids": ["k_sl_1a_b_r1"],
            }
        ],
        "selected_knowledge_ids": ["k_sl_1a_b_r1"],
    }
    payloads: list[dict[str, object]] = []

    def open_request(request, timeout):
        payloads.append(json.loads(request.data))
        return _Response(response)

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)

    proposal = RuntimeEngine(state, provider).turn("Search the kitchen for signs of a struggle.")

    assert proposal.selected_knowledge_ids == ()
    assert Fact(predicate="key_evidence_recovered", subject="story", value="true") not in state.facts.asserted
    assert provider.recovery_count == 1
    assert len(payloads) == 2
    assert "k_sl_1a_b_r1" not in payloads[1]["system"]


def test_matcher_composes_migrated_reveal_on_the_action_that_earns_it(monkeypatch) -> None:
    state = _staged_scene_1a_state()
    _activate_card_reading_at_laptop(state)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response({"segments": [{"kind": "narration", "text": "The drawer opens."}]}),
    )

    proposal = provider(sw_frozen("Recover $friend.first's $key_evidence.noun and read the saved files."))

    assert proposal["selected_knowledge_ids"] == ["k_sl_1a_b_r1"]
    assert proposal["segments"][-1]["text"] == PACKAGE.knowledge_indexes.by_id["k_sl_1a_b_r1"].delivery_text


@pytest.mark.parametrize(
    ("candidate_id", "storylet_id", "player_input", "fact_ids"),
    [
        pytest.param("k_sl_1a_a_r1", "SL-1A-A", "Inspect the back door.", (), id="door-inspection"),
        pytest.param(
            "k_sl_1a_c_r1",
            "SL-1A-C",
            "Listen to the officers ask about her research.",
            ("friend_warning_known", "patrol_in_house"),
            id="officers-research",
        ),
        pytest.param(
            "k_sl_1a_c_r2",
            "SL-1A-C",
            "Check the front gate after the patrol leaves.",
            ("friend_warning_known",),
            id="front-gate",
        ),
        pytest.param(
            "k_sl_1a_d_r1",
            "SL-1A-D",
            "Read the rest of the files.",
            ("friend_warning_known", "key_evidence_recovered"),
            id="remaining-files",
        ),
    ],
)
def test_scene_1a_migrated_reveal_composes_through_engine(
    monkeypatch, candidate_id: str, storylet_id: str, player_input: str, fact_ids: tuple[str, ...]
) -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    for fact_id in fact_ids:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    state.active_event_ids.add(storylet_id)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response({"segments": [{"kind": "narration", "text": "The room settles."}]}),
    )

    proposal = RuntimeEngine(state, provider).turn(player_input)
    candidate = PACKAGE.knowledge_indexes.by_id[candidate_id]

    segment = next(segment for segment in proposal.segments if segment.text == candidate.delivery_text)
    assert segment.grounding_ids[0] == candidate_id
    assert proposal.selected_knowledge_ids == (candidate_id,)
    assert provider.model_selected_knowledge_ids == ()
    for effect in candidate.establishes:
        value = str(effect.value).lower()
        assert Fact(predicate=effect.fact_id, subject="story", value=value) in state.facts.asserted


@pytest.mark.parametrize(
    ("candidate_id", "storylet_id", "fact_ids", "player_input", "model_text"),
    [
        pytest.param(
            "k_sl_1a_c_r2",
            "SL-1A-C",
            ("friend_warning_known",),
            "Check the front gate after the patrol leaves.",
            sw_frozen("$player.first walks out to the front gate after the patrol leaves."),
            id="front-gate",
        ),
        pytest.param(
            "k_sl_1a_b_r2",
            None,
            (),
            sw_frozen("Play the damaged recording on $friend.first's $key_evidence.noun."),
            sw_frozen("$player.first finds the damaged recording and listens."),
            id="damaged-recording",
        ),
    ],
)
def test_authored_handoff_grounds_echoed_prose_on_the_matched_candidate(
    monkeypatch,
    candidate_id: str,
    storylet_id: str | None,
    fact_ids: tuple[str, ...],
    player_input: str,
    model_text: str,
) -> None:
    state = _staged_scene_1a_state() if storylet_id is None else RuntimeState.bootstrap(PACKAGE)
    if storylet_id is None:
        _activate_card_reading(state)
    for fact_id in fact_ids:
        state.facts.assert_fact(Fact(predicate=fact_id, subject="story", value="true"))
    if storylet_id is not None:
        state.active_event_ids.add(storylet_id)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    monkeypatch.setattr(
        "storygame.runtime.cloudflare.urlopen",
        lambda *_args, **_kwargs: _Response({"segments": [{"kind": "narration", "text": model_text}]}),
    )

    proposal = RuntimeEngine(state, provider).turn(player_input)
    candidate = PACKAGE.knowledge_indexes.by_id[candidate_id]

    assert candidate_id in proposal.segments[0].grounding_ids
    assert candidate.delivery_text in {segment.text for segment in proposal.segments}
    assert proposal.selected_knowledge_ids == (candidate_id,)
    for effect in candidate.establishes:
        value = str(effect.value).lower()
        assert Fact(predicate=effect.fact_id, subject="story", value=value) in state.facts.asserted


@pytest.mark.parametrize(
    ("candidate_id", "storylet_id", "player_input", "model_text"),
    [
        pytest.param(
            "k_sl_1a_c_r1",
            "SL-1A-C",
            "Listen to the officers ask about her research.",
            sw_frozen("The officer asks about $friend.full's research"),
            id="officers",
        ),
        pytest.param(
            "k_sl_1a_d_r1",
            "SL-1A-D",
            "Read the rest of the files.",
            sw_frozen("$player.first reads the rest of $friend.full's files."),
            id="files",
        ),
    ],
)
def test_authored_handoff_prefers_the_committed_owner_of_a_shared_term(
    monkeypatch,
    candidate_id: str,
    storylet_id: str,
    player_input: str,
    model_text: str,
) -> None:
    state = _staged_scene_1a_state()
    _activate_card_reading(state)
    if candidate_id == "k_sl_1a_c_r1":
        state.facts.assert_fact(Fact(predicate="patrol_in_house", subject="story", value="true"))
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    request_count = 0

    def open_request(*_args, **_kwargs):
        nonlocal request_count
        text = sw_frozen("$player.first finds the damaged recording and listens.") if request_count == 0 else model_text
        request_count += 1
        return _Response({"segments": [{"kind": "narration", "text": text}]})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    engine = RuntimeEngine(state, provider)

    first = engine.turn(sw_frozen("Play the damaged recording on $friend.first's $key_evidence.noun."))
    assert first.selected_knowledge_ids == ("k_sl_1a_b_r2",)
    state.scene_entered_at_turn = state.turn_index + 1
    if storylet_id not in state.active_event_ids:
        state.active_event_ids.add(storylet_id)

    candidate = PACKAGE.knowledge_indexes.by_id[candidate_id]
    proposal = engine.turn(player_input)

    assert "k_sl_1a_b_r2" not in proposal.segments[0].grounding_ids
    assert proposal.selected_knowledge_ids == (candidate_id,)
    assert proposal.segments[-1].text == candidate.delivery_text
    for effect in candidate.establishes:
        value = str(effect.value).lower()
        assert Fact(predicate=effect.fact_id, subject="story", value=value) in state.facts.asserted


def test_unmatched_action_does_not_receive_an_offered_candidate_as_an_example() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(
        worker_url="", token="", state=state, prompt_variant={"positive_selection_example": True}
    )

    prompt = provider.assemble_turn_prompt("Inspect the room for signs of a struggle.")

    assert '"selected_knowledge_ids":[]' in prompt["system"]
    assert '"k_sl_1a_b_r1"' not in prompt["system"]


def test_shadow_matcher_records_a_unique_candidate_without_changing_the_prompt() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    _activate_card_reading(state)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    prompt = provider.assemble_turn_prompt(
        sw_frozen("Play the damaged recording on $friend.first's $key_evidence.noun.")
    )

    assert provider.shadow_matched_candidate_id == "k_sl_1a_b_r2"
    assert "action_evidence" not in prompt["system"]
    assert "action_evidence" not in provider._section_user_prompt(prompt["context"])


def test_shadow_narrowing_hides_other_candidates_from_the_prompt_not_the_resolver(compiled_package) -> None:
    package = compiled_package({"k_sl_1a_b_r1", "k_sl_1a_b_r2"})
    state = RuntimeState.bootstrap(package)
    _activate_card_reading_at_laptop(state, package)
    provider = CloudflareTurnProvider(
        worker_url="", token="", state=state, prompt_variant={"narrow_to_shadow_match": True}
    )

    prompt = provider.assemble_turn_prompt(
        sw_frozen("Play the damaged recording on $friend.first's $key_evidence.noun.")
    )
    user = provider._section_user_prompt(prompt["context"])

    assert provider.shadow_matched_candidate_id == "k_sl_1a_b_r2"
    assert provider.prompt_candidate_ids == ("k_sl_1a_b_r2",)
    assert {candidate.id for candidate in provider.last_projection.candidates} == {"k_sl_1a_b_r1", "k_sl_1a_b_r2"}
    assert "k_sl_1a_b_r2" in user
    assert "k_sl_1a_b_r1" not in user


def test_the_no_candidate_rule_is_stated_once_not_twice() -> None:
    """The default rules already carry it; appending again repeated it to the narrator.

    A prompt variant REPLACES the rules block, so that case still needs the
    turn-specific rule appended - but the default path must not double it.
    """

    assert _instruction_for(None, ()).count(NO_CANDIDATE_RULE) == 1
    assert _instruction_for(None, ("k_candidate",)).count(NO_CANDIDATE_RULE) == 0


def test_a_replaced_rules_block_still_gets_the_turn_specific_no_candidate_rule() -> None:
    variant = {"rules": ["Show what happens right after the player acts."]}
    assert _instruction_for(variant, ()).count(NO_CANDIDATE_RULE) == 1
    assert _instruction_for(variant, ("k_candidate",)).count(NO_CANDIDATE_RULE) == 0


def test_a_malformed_rules_block_is_rejected_rather_than_sent() -> None:
    """A variation is authored by hand, so a typo must fail loudly, not reach the narrator."""

    with pytest.raises(ValueError, match="non-empty strings"):
        _instruction_for({"rules": ["Narrate the consequence.", ""]}, ())
    with pytest.raises(ValueError, match="non-empty strings"):
        _instruction_for({"rules": ["Narrate the consequence.", 7]}, ())


def test_a_non_string_output_example_is_rejected() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(
        worker_url="", token="", state=state, prompt_variant={"output_example": {"segments": []}}
    )

    with pytest.raises(ValueError, match="output_example must be a string"):
        provider._system_prompt()


def test_omitting_the_output_example_drops_only_that_block() -> None:
    """The example is the last two lines of the system prompt; the rest must not move."""

    state = RuntimeState.bootstrap(PACKAGE)
    kept = CloudflareTurnProvider(worker_url="", token="", state=state)._system_prompt()
    dropped = CloudflareTurnProvider(
        worker_url="", token="", state=state, prompt_variant={"include_output_example": False}
    )._system_prompt()

    assert DEFAULT_OUTPUT_EXAMPLE in kept
    assert DEFAULT_OUTPUT_EXAMPLE not in dropped
    assert dropped.count(NARRATION_ONLY_RULE) == 1
    dropped_lines = dropped.splitlines()
    describe_line = "Describe each scene in 2-3 paragraphs of 2-3 short sentences, then stop immediately."
    assert dropped_lines[dropped_lines.index(describe_line) + 1] == NARRATION_ONLY_RULE
    assert "Send back only JSON" not in dropped
    assert dropped_lines == kept.splitlines()[: len(dropped_lines)]


def test_sections_prompt_introduces_only_the_characters_this_scene_involves() -> None:
    """A package's cast is written for a reader who finished the story.

    Sending all of it would hand the narrator characters the player has not met
    and motives the plot has not reached, so only the scene's own participants
    are introduced.
    """

    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)
    RuntimeEngine(state, provider)._activate_pacing()

    user = provider._section_user_prompt(provider.assemble_turn_prompt("Look around the kitchen.")["context"])
    characters = user.split("SCENE:")[0]

    assert _rendered_character_line("player") in characters
    assert _rendered_character_line("friend") in characters
    for absent in (sw_frozen("$antagonist.full"), sw_frozen("$executive.full"), sw_frozen("$theorist.full")):
        assert absent not in characters, f"{absent} does not appear in Scene 1A"


def test_shipped_provider_player_block_contains_only_the_command() -> None:
    state = RuntimeState.bootstrap(PACKAGE)
    provider = CloudflareTurnProvider(worker_url="", token="", state=state)

    user = provider._section_user_prompt(provider.assemble_turn_prompt("Look around the kitchen.")["context"])

    assert user.rsplit("PLAYER:\n", 1)[1] == "- Look around the kitchen."


def test_a_characters_concealed_history_never_reaches_the_narrator() -> None:
    sw_frozen("""Authored character history may state what a character hides; the narrator may not be told it.

    $theorist.full's authored biography names the involvement he conceals, and
    that is theorist_history, which the source catalog declares protected. Protected
    knowledge is otherwise enforced only against fact mutation, so nothing but
    this substitution keeps it out of the prompt.
    """)

    brandoｎ = next(item for item in PACKAGE.characters if item.id == "theorist")
    catalog_source = yaml.safe_load(
        Path("data/stories/continuity-initiative/source/catalog.yaml").read_text(encoding="utf-8")
    )
    theorist_source = catalog_source["characters"]["theorist"]["narrator_bio"]

    assert "goes quiet about his own past" in theorist_source
    assert "theorist_history" in PACKAGE.world.protected_knowledge
    assert "conceals" not in brandoｎ.bio
    assert "AI software" not in brandoｎ.bio
