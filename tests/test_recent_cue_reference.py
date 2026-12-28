"""Stage 4 reproduction for a follow-up command missing a recently introduced referent."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path

import pytest

from storygame.runtime.capture import WorldCapture
from storygame.runtime.cloudflare import CloudflareTurnProvider, NarrationProviderError
from storygame.runtime.engine import ClarificationTurn, RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.persistence import RuntimeStateSqliteStore
from storygame.runtime.state import RuntimeState
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
from tests.story_words import sw, sw_frozen

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CARD_REVEAL = "k_sl_1a_b_r0"
POINTER_REVEAL = "k_sl_1a_f_r1"


class _Response:
    def __init__(self, body: object) -> None:
        self.body = json.dumps(body).encode()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


def _state() -> RuntimeState:
    state = RuntimeState.bootstrap(PACKAGE)
    state.facts.assert_fact(Fact(predicate="back_door_examined", subject="story", value="true"))
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    return state


def _has_fact(state: RuntimeState, fact_id: str) -> bool:
    return any(fact.predicate == fact_id and fact.value == "true" for fact in state.facts.asserted)


def _normal_response(_request: object, **_kwargs: object) -> _Response:
    return _Response(
        {
            "narration": json.dumps(
                {
                    "segments": [{"kind": "narration", "text": sw_frozen("$player.first looks at the gap.")}],
                    "selected_knowledge_ids": [],
                }
            )
        }
    )


def _reference_handles(user: str) -> tuple[dict[str, str], dict[str, tuple[str, ...]]]:
    targets = {
        match.group(1): match.group(2).strip()
        for line in user.splitlines()
        if (match := re.match(r"- (T\d+): (.+)$", line))
    }
    supports = {
        match.group(1): tuple(match.group(2).split(", "))
        for line in user.splitlines()
        if (match := re.match(r"- (E\d+) \(about (.+)\):", line))
    }
    return targets, supports


def _reference_for_names(
    user: str, names: tuple[str, ...], *, status: str = "resolved", words: str = "gap"
) -> dict[str, object]:
    targets, supports = _reference_handles(user)
    handles = {
        name: next(
            handle
            for handle, target_name in targets.items()
            if target_name.casefold() == name.casefold() or target_name.casefold().endswith(f" {name.casefold()}")
        )
        for name in names
    }
    lines = {
        name: next(line for line, supported in supports.items() if handle in supported)
        for name, handle in handles.items()
    }
    if status == "ambiguous":
        return {
            "status": status,
            "words": words,
            "choices": [{"target": handles[name], "line": lines[name]} for name in names],
        }
    return {"status": status, "words": words, "target": handles[names[0]], "line": lines[names[0]]}


def _engine(
    monkeypatch: pytest.MonkeyPatch,
    state: RuntimeState,
    captured: list[dict[str, object]] | None = None,
    *,
    with_capture: bool = False,
    match_reply: list[str] | None = None,
    reference_mode: str = "normal",
    request_log: list[dict[str, object]] | None = None,
    narration_script: list[object] | None = None,
    item_facts: dict[str, object] | None = None,
    item_facts_mode: str = "single_call",
) -> RuntimeEngine:
    def transport(request: object, **kwargs: object) -> _Response:
        payload = json.loads(request.data)
        if captured is not None:
            captured.append(payload)
        if request_log is not None:
            request_log.append(payload)
        if "\nTARGETS:\n" in payload.get("user", ""):
            command = payload["user"].split("COMMAND:\n- ", 1)[1].split("\n", 1)[0]
            if reference_mode == "raises":
                raise OSError("reference unavailable")
            if reference_mode == "none":
                reference = {"status": "none"}
            elif reference_mode == "malformed":
                reference = {"status": "resolved", "words": "not in command"}
            elif reference_mode == "ambiguous" and "examine the thing" in command.casefold():
                reference = _reference_for_names(
                    payload["user"], ("drawer", sw_frozen("$key_evidence.noun")), status="ambiguous", words="thing"
                )
            elif reference_mode == "hostile" and "phone" in command.casefold():
                reference = _reference_for_names(payload["user"], ("drawer",), words=sw_frozen("$friend.first's phone"))
            elif reference_mode == "hostile":
                reference = _reference_for_names(payload["user"], ("drawer",), words="truck")
            elif (
                "gap" in command.casefold()
                or "initials" in command.casefold()
                or sw("$player.initials.lower") in command.casefold()
            ):
                words = (
                    "gap"
                    if "gap" in command.casefold()
                    else ("initials" if "initials" in command.casefold() else sw("$player.initials.upper"))
                )
                reference = _reference_for_names(payload["user"], ("drawer",), words=words)
            elif "text again" in command.casefold():
                reference = _reference_for_names(payload["user"], (sw_frozen("$friend.first's phone"),), words="text")
            else:
                reference = {"status": "none"}
            if payload.get("system", "").startswith("You match names"):
                refers = match_reply if match_reply is not None else []
                return _Response(
                    {"narration": json.dumps({"refers": refers, "same_as": {}, "kind": {}, "reference": reference})}
                )
            return _Response({"narration": json.dumps({"reference": reference})})
        if narration_script and payload.get("system", "").startswith("You are the narrator"):
            response = narration_script.pop(0)
            if isinstance(response, BaseException):
                raise response
            if response == "malformed":
                return _Response({"narration": "not valid json"})
        return _normal_response(request, **kwargs)

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", transport)
    if not with_capture:
        provider = CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state)
        return RuntimeEngine(state, provider)
    provider = ItemFactsProvider(
        worker_url="https://worker.example/turn",
        token="",
        state=state,
        item_facts=item_facts or {},
        mode=item_facts_mode,
        seed_from_package=True,
        held_by=True,
    )
    capture = WorldCapture(provider, lambda _state, questions: {next(iter(questions)): True})
    return RuntimeEngine(state, provider, capture=capture)


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_explicit_owner_follow_up_earns_memory_card(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    second = engine.turn("Search the gap beneath the drawer.")

    assert second.selected_knowledge_ids == (CARD_REVEAL,)
    assert _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_gap_without_prior_cue_earns_nothing(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    result = _engine(monkeypatch, state).turn("Search the gap.")

    assert result.selected_knowledge_ids == ()
    assert not _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
@pytest.mark.parametrize("command", ("Search the initials beneath.", sw("Search beneath $player.initials.upper.")))
def test_staged_cue_referent_follow_up_earns_memory_card(
    monkeypatch: pytest.MonkeyPatch, semantic: str, command: str
) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    cue_text = next(item.cue_text for item in PACKAGE.deliveries if item.fact_id == "federal_program_known")
    result = engine.turn(command)

    assert first.selected_knowledge_ids == ()
    assert cue_text in tuple(segment.text for segment in first.segments)
    assert state.cue_stages[-1].last_turn == state.turn_index - 1
    assert result.selected_knowledge_ids == (CARD_REVEAL,)
    assert _has_fact(state, "key_evidence_recovered")


def test_recent_cue_owner_is_rendered_in_the_narrator_player_line(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, captured, with_capture=True)

    engine.turn("Go in the house.")
    engine.turn(sw("Search beneath $player.initials.upper."))

    assert captured[-1]["user"].endswith(sw("- Search beneath $player.initials.upper. (meaning the drawer)"))


@pytest.mark.parametrize("with_capture", (False, True))
def test_ambiguous_recent_cue_question_is_non_mutating_and_narrator_free(
    monkeypatch: pytest.MonkeyPatch, with_capture: bool
) -> None:
    request_log: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, with_capture=with_capture, reference_mode="ambiguous", request_log=request_log)

    engine.turn("Open the drawer.")
    engine.turn("Search the gap beneath the drawer.")
    before = (
        state.turn_index,
        tuple(state.turn_records),
        frozenset(state.facts.asserted),
        tuple(state.cue_stages),
    )
    request_count = len(request_log)

    result = engine.turn("Examine the thing.")
    assert isinstance(result, ClarificationTurn)
    assert result.clarification.original_command == "Examine the thing."
    assert {name for _entity_id, name in result.clarification.options} == {
        "drawer",
        sw_frozen("$friend.first's $key_evidence.noun"),
    }
    assert (
        state.turn_index,
        tuple(state.turn_records),
        frozenset(state.facts.asserted),
        tuple(state.cue_stages),
    ) == before
    assert all(
        "\nTARGETS:\n" in str(payload.get("user", "")) or payload.get("system", "").startswith("You match names")
        for payload in request_log[request_count:]
    )


@pytest.mark.parametrize("with_capture", (False, True))
@pytest.mark.parametrize("choice", ("drawer", sw_frozen("$friend.first's $key_evidence.noun")))
def test_ambiguous_answer_runs_original_command_for_chosen_target(
    monkeypatch: pytest.MonkeyPatch, with_capture: bool, choice: str
) -> None:
    request_log: list[dict[str, object]] = []
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(
        monkeypatch,
        state,
        captured,
        with_capture=with_capture,
        reference_mode="ambiguous",
        request_log=request_log,
    )

    engine.turn("Open the drawer.")
    engine.turn("Search the gap beneath the drawer.")
    original = "Examine the thing."
    question = engine.turn(original)
    assert isinstance(question, ClarificationTurn)
    request_count = len(request_log)

    result = engine.turn(choice, clarifies=original)

    assert not isinstance(result, ClarificationTurn)
    assert state.pending_reference_question is None
    assert engine.last_player_command == original
    assert engine.provider.last_reveal_selection["recent_cue_owner"] == choice
    if with_capture:
        match_requests = [
            payload
            for payload in request_log[request_count:]
            if payload.get("system", "").startswith("You match names")
        ]
        assert len(match_requests) == 1
        assert captured[-1]["user"].endswith(f"- {original} (meaning the {choice})")
    else:
        assert not any("\nTARGETS:\n" in str(payload.get("user", "")) for payload in request_log[request_count:])


def test_pending_reference_question_survives_save_load_and_old_payloads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state = _state()
    engine = _engine(monkeypatch, state, reference_mode="ambiguous")
    engine.turn("Open the drawer.")
    engine.turn("Search the gap beneath the drawer.")
    question = engine.turn("Examine the thing.")
    assert isinstance(question, ClarificationTurn)

    store = RuntimeStateSqliteStore(tmp_path / "state.sqlite")
    store.save("current", state)
    restored = store.load("current", PACKAGE)
    assert restored.pending_reference_question == state.pending_reference_question

    with sqlite3.connect(tmp_path / "state.sqlite") as connection:
        payload = connection.execute(
            "SELECT payload FROM runtime_snapshots WHERE session_id = ?", ("current",)
        ).fetchone()[0]
        old_payload = json.loads(payload)
        old_payload.pop("pending_reference_question")
        old_payload_text = json.dumps(old_payload, sort_keys=True, separators=(",", ":"))
        connection.execute(
            "UPDATE runtime_snapshots SET payload = ?, payload_hash = ? WHERE session_id = ?",
            (old_payload_text, hashlib.sha256(old_payload_text.encode()).hexdigest(), "current"),
        )

    assert store.load("current", PACKAGE).pending_reference_question is None


@pytest.mark.parametrize(
    ("answer", "clarifies"),
    (("not an option", "Examine the thing."), ("Search the kitchen.", None)),
)
def test_invalid_or_different_command_drops_pending_reference_without_reusing_old_command(
    monkeypatch: pytest.MonkeyPatch, answer: str, clarifies: str | None
) -> None:
    request_log: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, reference_mode="ambiguous", request_log=request_log)
    engine.turn("Open the drawer.")
    engine.turn("Search the gap beneath the drawer.")
    original = "Examine the thing."
    assert isinstance(engine.turn(original), ClarificationTurn)

    result = engine.turn(answer, clarifies=clarifies)

    assert not isinstance(result, ClarificationTurn)
    assert state.pending_reference_question is None
    assert engine.last_player_command == answer
    assert engine.last_player_command != original

    result = engine.turn("drawer", clarifies=original)

    assert not isinstance(result, ClarificationTurn)
    assert engine.last_player_command == "drawer"
    assert engine.last_player_command != original


@pytest.mark.parametrize("with_capture", (False, True))
def test_failed_reference_answer_can_be_retried_with_same_answer(
    monkeypatch: pytest.MonkeyPatch, with_capture: bool
) -> None:
    state = _state()
    narration_script: list[object] = []
    engine = _engine(
        monkeypatch,
        state,
        with_capture=with_capture,
        reference_mode="ambiguous",
        narration_script=narration_script,
    )
    engine.turn("Open the drawer.")
    engine.turn("Search the gap beneath the drawer.")
    original = "Examine the thing."
    assert isinstance(engine.turn(original), ClarificationTurn)
    narration_script.extend((OSError("offline"), OSError("offline")))

    with pytest.raises(NarrationProviderError):
        engine.turn("drawer", clarifies=original)

    assert state.pending_reference_question is not None
    result = engine.turn("drawer", clarifies=original)

    assert not isinstance(result, ClarificationTurn)
    assert state.pending_reference_question is None
    assert engine.last_player_command == original


@pytest.mark.parametrize("with_capture", (False, True))
@pytest.mark.parametrize("with_evidence", (False, True))
def test_reference_budget_is_one_match_per_capture_turn_and_one_plain_reference_only_with_evidence(
    monkeypatch: pytest.MonkeyPatch, with_capture: bool, with_evidence: bool
) -> None:
    request_log: list[dict[str, object]] = []
    narration_script: list[object] = []
    state = _state()
    engine = _engine(
        monkeypatch,
        state,
        with_capture=with_capture,
        request_log=request_log,
        narration_script=narration_script,
        item_facts={"untracked clue": {"place": "house", "condition": []}} if not with_evidence else None,
    )
    if with_evidence:
        engine.turn("Open the drawer.")
        engine.turn("Close the drawer.")
        command = "Search the gap."
    else:
        command = sw_frozen("Read the messages on $friend.first's phone.")
    request_count = len(request_log)
    narration_script.extend((OSError("offline"), "valid"))

    engine.turn(command)

    recent = request_log[request_count:]
    match_requests = [payload for payload in recent if payload.get("system", "").startswith("You match names")]
    target_requests = [payload for payload in recent if "\nTARGETS:\n" in str(payload.get("user", ""))]
    reference_requests = [
        payload for payload in target_requests if not payload.get("system", "").startswith("You match names")
    ]
    narrator_requests = [
        payload
        for payload in recent
        if payload.get("system", "").startswith("You are the narrator")
        and "\nTARGETS:\n" not in str(payload.get("user", ""))
    ]
    if with_capture:
        assert len(match_requests) == 1
        assert not reference_requests
    else:
        assert len(reference_requests) == int(with_evidence)
    assert len(narrator_requests) == 2


@pytest.mark.parametrize(
    ("command", "seed"),
    (
        ("Search the gap.", "drawer"),
        ("Feel along the gap.", "drawer"),
        ("Check the gap.", "drawer"),
        ("Search the initials beneath.", "initials"),
        (sw("Search beneath $player.initials.upper."), "initials"),
        ("Read the text again.", "phone"),
    ),
)
@pytest.mark.parametrize("reference_mode", ("none", "malformed", "raises"))
@pytest.mark.parametrize("with_capture", (False, True))
def test_unusable_recent_reference_stays_plain_and_earns_no_reference_only_reveal(
    monkeypatch: pytest.MonkeyPatch,
    command: str,
    seed: str,
    reference_mode: str,
    with_capture: bool,
) -> None:
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, captured, with_capture=with_capture, reference_mode=reference_mode)
    if seed == "drawer":
        engine.turn("Open the drawer.")
        engine.turn("Close the drawer.")
    elif seed == "initials":
        engine.turn("Go in the house.")
    else:
        engine.turn(sw_frozen("Read the messages on $friend.first's phone."))

    result = engine.turn(command)

    if command == sw("Search beneath $player.initials.upper."):
        # The command's own words meet the written action evidence.
        assert CARD_REVEAL in result.selected_knowledge_ids
        assert _has_fact(state, "key_evidence_recovered")
    elif command == "Read the text again.":
        assert result.selected_knowledge_ids == ()
    else:
        assert CARD_REVEAL not in result.selected_knowledge_ids
        assert not _has_fact(state, "key_evidence_recovered")
    if with_capture:
        assert "(meaning the " not in captured[-1]["user"]
    else:
        assert engine.provider.last_reveal_selection["recent_cue_owner"] is None


@pytest.mark.parametrize("semantic", ("0", "1"))
@pytest.mark.parametrize("match_reply", ([], ["not tracked"], [sw_frozen("$friend.first's phone")]))
@pytest.mark.parametrize("reference_mode", ("none", "hostile"))
def test_character_name_does_not_bridge_recent_phone_reveal_to_work_bag(
    monkeypatch: pytest.MonkeyPatch, semantic: str, match_reply: list[str], reference_mode: str
) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(
        monkeypatch,
        state,
        captured,
        with_capture=True,
        match_reply=match_reply,
        reference_mode=reference_mode,
    )

    first = engine.turn(sw_frozen("Read the messages on $friend.first's phone."))
    assert first.selected_knowledge_ids == ("k_sl_1a_j_r1",)
    entity_ids_before = set(world_for(state.package, state.facts).entity_ids())

    command = sw_frozen("Search for $friend.first's work bag and any clue to where she went.")
    engine.turn(command)

    entity_ids_after = set(world_for(state.package, state.facts).entity_ids())
    assert entity_ids_after == entity_ids_before
    assert any(request.get("system", "").startswith("You match names") for request in captured)
    assert "(meaning the " not in captured[-1]["user"]
    assert captured[-1]["user"].endswith(f"- {command}")


@pytest.mark.parametrize(
    "command", ("Search the kitchen.", "Look around.", "Search the house.", sw_frozen("Call $friend.first."))
)
def test_unresolved_recent_cue_keeps_the_plain_narrator_player_line(
    monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, captured, with_capture=True)

    engine.turn("Go in the house.")
    engine.turn(command)

    assert captured[-1]["user"].endswith(f"- {command}")
    assert "(meaning the " not in captured[-1]["user"]


@pytest.mark.parametrize("with_capture", (False, True))
def test_hostile_reference_proposals_stay_plain_for_both_consumers(
    monkeypatch: pytest.MonkeyPatch, with_capture: bool
) -> None:
    captured: list[dict[str, object]] = []
    request_log: list[dict[str, object]] = []
    state = _state()
    engine = _engine(
        monkeypatch,
        state,
        captured,
        with_capture=with_capture,
        reference_mode="hostile",
        request_log=request_log,
    )
    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    recovered = engine.turn("Search the gap beneath the drawer.")
    assert recovered.selected_knowledge_ids == (CARD_REVEAL,)

    drive = engine.turn("Drive the truck.")

    assert drive.selected_knowledge_ids == ()
    drive_requests = [payload for payload in request_log if "Drive the truck." in str(payload.get("user", ""))]
    assert any("\nTARGETS:\n" in str(payload.get("user", "")) for payload in drive_requests)
    assert engine.provider.turn_reference.rejection == "explicit_target"
    if with_capture:
        assert captured[-1]["user"].endswith("- Drive the truck.")
    else:
        assert engine.provider.last_reveal_selection["recent_cue_owner"] is None

    state = _state()
    captured = []
    request_log = []
    engine = _engine(
        monkeypatch,
        state,
        captured,
        with_capture=with_capture,
        reference_mode="hostile",
        request_log=request_log,
    )
    engine.turn("Check the kitchen floor.")
    phone = engine.turn(sw_frozen("Read $friend.first's phone."))

    assert phone.selected_knowledge_ids == ("k_sl_1a_j_r1",)
    phone_requests = [
        payload for payload in request_log if sw_frozen("Read $friend.first's phone.") in str(payload.get("user", ""))
    ]
    assert any("\nTARGETS:\n" in str(payload.get("user", "")) for payload in phone_requests)
    assert engine.provider.turn_reference.rejection == "explicit_target"
    if with_capture:
        assert captured[-1]["user"].endswith(sw_frozen("- Read $friend.first's phone."))
    else:
        assert engine.provider.last_reveal_selection["recent_cue_owner"] is None


@pytest.mark.parametrize(
    ("seed", "command", "owner"),
    (
        ("drawer", "Search the gap.", "drawer"),
        ("initials", "Search the initials beneath.", "drawer"),
        ("phone", "Read the text again.", sw_frozen("$friend.first's phone")),
    ),
)
def test_capture_reference_owner_and_narrator_line_agree(
    monkeypatch: pytest.MonkeyPatch, seed: str, command: str, owner: str
) -> None:
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, captured, with_capture=True)
    if seed == "drawer":
        engine.turn("Open the drawer.")
        engine.turn("Close the drawer.")
    elif seed == "initials":
        engine.turn("Go in the house.")
    else:
        engine.turn(sw_frozen("Read the messages on $friend.first's phone."))

    engine.turn(command)

    assert engine.provider.last_reveal_selection["recent_cue_owner"] == owner
    assert captured[-1]["user"].endswith(f"- {command} (meaning the {owner})")


def test_rejected_resolved_reference_does_not_bind_a_later_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[dict[str, object]] = []
    narration_script: list[object] = []
    state = _state()
    engine = _engine(
        monkeypatch,
        state,
        captured,
        with_capture=True,
        narration_script=narration_script,
    )
    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    narration_script.extend((OSError("offline"), OSError("offline")))

    with pytest.raises(NarrationProviderError):
        engine.turn("Search the gap.")

    engine.turn("Look around.")

    assert captured[-1]["user"].endswith("- Look around.")
    assert "(meaning the " not in captured[-1]["user"]


def test_skipped_matcher_turn_has_no_reference_binding(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[dict[str, object]] = []
    state = _state()
    engine = _engine(monkeypatch, state, captured, with_capture=True, item_facts_mode="second_call")

    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    request_count = len(captured)
    engine.turn("Search the gap.")

    assert not any("\nTARGETS:\n" in str(payload.get("user", "")) for payload in captured[request_count:])
    assert captured[-1]["user"].endswith("- Search the gap.")
    assert "(meaning the " not in captured[-1]["user"]
    assert engine.provider.last_reveal_selection["recent_cue_owner"] is None


@pytest.mark.parametrize("semantic", ("0", "1"))
@pytest.mark.parametrize("command", ("Search the gap.", "Feel along the gap.", "Check the gap."))
def test_recent_cue_referent_follow_up_earns_memory_card(
    monkeypatch: pytest.MonkeyPatch, semantic: str, command: str
) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    engine.turn("Open the drawer.")
    engine.turn("Close the drawer.")
    result = engine.turn(command)

    assert result.selected_knowledge_ids == (CARD_REVEAL,)
    assert _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_unrelated_follow_up_does_not_use_recent_cue(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    result = engine.turn("Read the receipt.")

    assert first.selected_knowledge_ids == ()
    assert result.selected_knowledge_ids == ()
    assert not _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_unrelated_referent_never_resolves(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    result = engine.turn("Search the kitchen.")

    assert first.selected_knowledge_ids == ()
    assert result.selected_knowledge_ids == ()
    assert not _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_staged_cue_referent_expires_after_unrelated_turn(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    unrelated = engine.turn("Search the kitchen.")
    result = engine.turn("Feel in the gap.")

    assert first.selected_knowledge_ids == ()
    assert unrelated.selected_knowledge_ids == ()
    assert result.selected_knowledge_ids == ()
    assert not _has_fact(state, "key_evidence_recovered")


@pytest.mark.parametrize("semantic", ("0", "1"))
def test_staged_cue_does_not_select_recovered_card(monkeypatch: pytest.MonkeyPatch, semantic: str) -> None:
    monkeypatch.setenv("FREYTAG_SEMANTIC_REVEAL", semantic)
    state = _state()
    engine = _engine(monkeypatch, state)

    first = engine.turn("Go in the house.")
    state.facts.assert_fact(Fact(predicate="key_evidence_recovered", subject="story", value="true"))
    result = engine.turn("Feel in the gap.")

    assert first.selected_knowledge_ids == ()
    assert result.selected_knowledge_ids == ()
