"""Focused tests for exact recent evidence and reference-binding contracts."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.recent_cue import EvidenceRecord, collect_recent_evidence
from storygame.runtime.reference_binding import (
    REFERENCE_RULES,
    ReferenceDecision,
    ReferenceRequest,
    ReferenceTarget,
    build_reference_request,
    choose_reference,
    decision_applies,
    reference_prompt_section,
    resolved_referent,
    unresolved_reference,
    validate_reference_reply,
)
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _normal_response(_request: object, **_kwargs: object) -> _Response:
    return _Response(
        {
            "narration": json.dumps(
                {
                    "segments": [{"kind": "narration", "text": sw("$player.first looks at the gap.")}],
                    "selected_knowledge_ids": [],
                }
            )
        }
    )


def _state(monkeypatch: pytest.MonkeyPatch) -> RuntimeState:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", _normal_response)
    provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
    RuntimeEngine(state, provider).turn("Open the drawer.")
    return state


def _request(
    *,
    command: str = "inspect the mark",
    explicit_spans: tuple[tuple[int, int, str], ...] = (),
    explicit_entity_ids: frozenset[str] = frozenset(),
    character_words: frozenset[str] = frozenset(),
) -> ReferenceRequest:
    evidence = EvidenceRecord("knowledge_mark", "reveal", "A mark is on the box.", 2, 1, ("box",), ())
    return ReferenceRequest(
        command=command,
        turn_index=3,
        scene_entered_at_turn=1,
        scene_id="scene_a",
        evidence=(("E1", evidence),),
        targets=(ReferenceTarget("T1", "box", "box"),),
        supports=(("E1", ("T1",)),),
        explicit_spans=explicit_spans,
        explicit_entity_ids=explicit_entity_ids,
        character_words=character_words,
    )


def test_presented_reveal_text_is_recorded_and_survives_save_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state = _state(monkeypatch)
    source_id = next(iter(PACKAGE.knowledge_indexes.by_id))
    state.turn_records[-1] = state.turn_records[-1].model_copy(
        update={"presented_reveal_texts": ((source_id, "The exact presented variant."),), "reveal_ids": (source_id,)}
    )
    evidence = collect_recent_evidence(state)
    assert evidence[0].text == "The exact presented variant."

    from storygame.runtime.persistence import RuntimeStateSqliteStore

    store = RuntimeStateSqliteStore(tmp_path / "state.sqlite")
    store.save("session", state)
    restored = store.load("session", PACKAGE)
    assert collect_recent_evidence(restored)[0].text == "The exact presented variant."


@pytest.mark.parametrize(
    ("proposal", "rejection"),
    (
        (None, "missing_reference"),
        ([], "malformed"),
        ({"status": "maybe"}, "malformed"),
        ({"status": "resolved", "words": "mark", "target": "T1"}, "malformed"),
        ({"status": "none", "target": "T1"}, "contradictory"),
        ({"status": "resolved", "words": "not there", "target": "T1", "line": "E1"}, "unknown_words"),
        ({"status": "resolved", "words": "the", "target": "T1", "line": "E1"}, "no_descriptive_words"),
        ({"status": "resolved", "words": "mark", "target": "bad", "line": "E1"}, "unknown_target"),
        ({"status": "resolved", "words": "mark", "target": "T1", "line": "bad"}, "unknown_line"),
    ),
)
def test_untrusted_replies_refuse_without_raising(proposal: object, rejection: str) -> None:
    decision = validate_reference_reply(_request(), proposal)
    assert decision.status == "none"
    assert decision.rejection == rejection
    assert decision.bindings == ()


def test_resolved_ambiguous_and_explicit_target_contracts() -> None:
    request = _request()
    resolved = validate_reference_reply(request, {"status": "resolved", "words": "mark", "target": "T1", "line": "E1"})
    assert resolved.status == "resolved"
    assert resolved.bindings[0].source_id == "knowledge_mark"
    assert validate_reference_reply(request, {"status": "none"}).rejection is None

    ambiguous = ReferenceRequest(
        **{
            **request.__dict__,
            "targets": (ReferenceTarget("T1", "box", "box"), ReferenceTarget("T2", "drawer", "drawer")),
            "supports": (("E1", ("T1", "T2")),),
        }
    )
    decision = validate_reference_reply(
        ambiguous,
        {
            "status": "ambiguous",
            "words": "mark",
            "choices": [{"target": "T1", "line": "E1"}, {"target": "T2", "line": "E1"}],
        },
    )
    assert decision.status == "ambiguous"
    assert tuple(binding.entity_id for binding in decision.bindings) == ("box", "drawer")

    explicit = _request(explicit_spans=((12, 16, "box"),), explicit_entity_ids=frozenset({"box"}))
    assert (
        validate_reference_reply(
            explicit, {"status": "resolved", "words": "mark", "target": "T1", "line": "E1"}
        ).rejection
        == "explicit_target"
    )


def test_support_isolated_and_owner_contents_are_separate() -> None:
    first = EvidenceRecord("first", "reveal", "A box holds a mark.", 2, 1, ("place",), ("box",))
    second = EvidenceRecord("second", "reveal", "The drawer is nearby.", 2, 1, ("drawer",), ())
    request = ReferenceRequest(
        "inspect the mark",
        3,
        1,
        "scene_a",
        (("E1", first), ("E2", second)),
        (
            ReferenceTarget("T1", "place", "place"),
            ReferenceTarget("T2", "box", "box"),
            ReferenceTarget("T3", "drawer", "drawer"),
        ),
        (("E1", ("T1", "T2")), ("E2", ("T3",))),
        (),
        frozenset(),
        frozenset(),
    )
    unsupported = validate_reference_reply(
        request, {"status": "resolved", "words": "mark", "target": "T1", "line": "E2"}
    )
    assert unsupported.rejection == "unsupported_target"
    selected = validate_reference_reply(request, {"status": "resolved", "words": "mark", "target": "T2", "line": "E1"})
    assert selected.status == "resolved"


def test_expression_uses_first_occurrence_outside_explicit_span() -> None:
    request = _request(
        command="inspect mark, then inspect mark",
        explicit_spans=((8, 12, "other"),),
        explicit_entity_ids=frozenset({"other"}),
    )
    decision = validate_reference_reply(request, {"status": "resolved", "words": "mark", "target": "T1", "line": "E1"})
    assert decision.status == "resolved"
    assert decision.expression == "mark"
    assert decision.bindings[0].entity_id == "box"


def test_cross_genre_words_and_prompt_layout() -> None:
    request = _request(command="ask Orla about the banner", character_words=frozenset({"orla", "orla's"}))
    assert (
        validate_reference_reply(
            request, {"status": "resolved", "words": "Orla", "target": "T1", "line": "E1"}
        ).rejection
        == "no_descriptive_words"
    )
    group_request = _request(command="inspect the guild banner")
    section = reference_prompt_section(group_request)
    assert section == "EARLIER:\n- E1 (about T1): A mark is on the box.\n\nTARGETS:\n- T1: box"
    assert "entity_id" not in section
    assert "There is one more job." in REFERENCE_RULES


@pytest.mark.parametrize(
    ("command", "words", "character_words", "expected"),
    (
        ("Examine the brass light.", "brass light", frozenset(), "resolved"),
        ("Examine Orla.", "Orla", frozenset({"orla"}), "none"),
        ("Examine her.", "her", frozenset(), "none"),
    ),
)
def test_descriptive_reference_words_work_in_a_synthetic_fantasy_setting(
    command: str, words: str, character_words: frozenset[str], expected: str
) -> None:
    evidence = EvidenceRecord(
        "lantern_clue",
        "reveal",
        "The lantern is a brass light beside the old bridge.",
        2,
        1,
        ("lantern",),
        (),
    )
    request = ReferenceRequest(
        command,
        3,
        1,
        "fantasy_village",
        (("E1", evidence),),
        (ReferenceTarget("T1", "lantern", "lantern"),),
        (("E1", ("T1",)),),
        (),
        frozenset(),
        character_words,
    )

    proposal = {"status": "resolved", "words": words, "target": "T1", "line": "E1"}
    decision = validate_reference_reply(request, proposal)

    assert decision.status == expected
    if expected == "resolved":
        assert decision.bindings[0].entity_id == "lantern"


def test_choose_and_stale_decisions() -> None:
    request = _request()
    chosen = choose_reference(request, "box")
    assert chosen.status == "resolved"
    assert chosen.bindings[0].source_id == "knowledge_mark"
    assert choose_reference(request, "missing").rejection == "unknown_target"
    state = SimpleNamespace(turn_index=4, scene_entered_at_turn=1, current_scene_id="scene_a")
    decision = ReferenceDecision("resolved", request.command, 3, 1, "scene_a", bindings=chosen.bindings)
    assert decision_applies(state, request.command, decision) is False
    assert resolved_referent(state, request.command, decision) == ""
    unresolved = unresolved_reference(state, request.command, "unknown_words")
    assert unresolved.rejection == "unknown_words"


def test_real_engine_request_preserves_existing_legacy_gating(monkeypatch: pytest.MonkeyPatch) -> None:
    state = _state(monkeypatch)
    source_id = next(iter(PACKAGE.knowledge_indexes.by_id))
    state.turn_records[-1] = state.turn_records[-1].model_copy(
        update={
            "presented_reveal_texts": ((source_id, "A presented line."),),
            "reveal_ids": (source_id,),
            "transition_id": "transition",
        }
    )
    assert build_reference_request(state, "Search the gap.") is None
