from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.facts import Fact
from storygame.runtime.state import RuntimeSnapshot, RuntimeState
from storygame.runtime.world_model import apply_world_effects, world_for
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.scene_harness import authored_handoff, scene_engine
from tests.story_words import sw

ROOT = Path("data/stories/continuity-initiative")


PACKAGE = load_story_package(ROOT)
NEW_THINGS = {
    "wrist_tags": "wrist tags",
    "checkpoint_reader": "checkpoint reader",
}
NEW_FACTS = {
    "wrist_tags_read",
    "radio_loop_known",
    "friend_private_proof",
    "checkpoint_opened",
    "lemon_cake_calendar_read",
}
ARRIVED = ("friend_reached", "uprising_prepared")
OLD_A_R1_STATEMENT = sw(
    "$player.first reaches $friend.first alive, and the two share one unhurried moment before $friend.first returns to directing prisoners through $secret_channel.plural and secret messages."  # noqa: E501
)
OLD_A_R2_STATEMENT = sw(
    "$friend.first shares one unhurried moment with $player.first, then explains that freeing this block means little without exposing the other sites."  # noqa: E501
)
OLD_A_R1_LENGTH = 169
OLD_A_R2_LENGTH = 135
NEW_A_R1_STATEMENT = story_text("claim:k_sl_3a_a_r1.says")
NEW_A_R2_STATEMENT = story_text("claim:k_sl_3a_a_r2.says")
A_R1_DELIVERY = story_text("claim:k_sl_3a_a_r1.text")
A_R2_DELIVERY = story_text("claim:k_sl_3a_a_r2.text")


def _sentence(address: str, index: int) -> str:
    return re.split(r"(?<=[.!?])\s+", story_text(address))[index]


def _scene():
    return next(scene for scene in PACKAGE.scenes if scene.metadata.scene_id == "3A").metadata


def _entries() -> dict:
    return {entry.id: entry for entry in PACKAGE.knowledge.knowledge}


def _source_scene(scene_id: str) -> dict:
    path = ROOT / "source" / "scenes" / f"{scene_id}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _reveal_variant(scene: dict, claim_id: str) -> dict:
    for reveal in scene["reveals"]:
        for variant in reveal["variants"].values():
            if variant.get("claim_id") == claim_id:
                return variant
    raise AssertionError(f"claim not found: {claim_id}")


def _routes() -> dict:
    return {route.id: route for route in PACKAGE.storylet_routes.storylets}


def _engine(*, true_facts: tuple[str, ...] = (), turn_index: int = 0) -> tuple[RuntimeState, RuntimeEngine]:
    return scene_engine(PACKAGE, "3A", true_facts=true_facts, turn_index=turn_index)


def _handoff(engine: RuntimeEngine, state: RuntimeState, command: str):
    return authored_handoff(engine, state, command)


def _opening_prompt(monkeypatch):
    captured: list[dict[str, object]] = []

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return json.dumps(
                {"narration": json.dumps({"segments": [{"kind": "narration", "text": "Fixture."}]})}
            ).encode()

    def open_request(request, **_kwargs):
        captured.append(json.loads(request.data))
        return _Response()

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state, _engine_instance = _engine()
    CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state).opening()
    return captured[0]["user"]


def _requirement_pairs(requirements):
    return tuple((requirement.fact_id, requirement.equals) for requirement in requirements)


def _establish_pairs(operations):
    return tuple((operation.fact_id, operation.value) for operation in operations)


def _authored_provider(*knowledge_ids: str):
    queue = list(knowledge_ids)

    def provider(_command: str):
        knowledge_id = queue.pop(0)
        entry = PACKAGE.knowledge_indexes.by_id[knowledge_id]
        return {
            "segments": [{"kind": "narration", "text": entry.delivery_text, "grounding_ids": [knowledge_id]}],
            "selected_knowledge_ids": [knowledge_id],
        }

    return provider


def _turn_text(result) -> str:
    return " ".join(segment.text for segment in result.segments)


def test_3a_a_r1_delivery_uses_the_join_wording_exactly() -> None:
    delivery = _entries()["k_sl_3a_a_r1"].delivery_text
    assert delivery == A_R1_DELIVERY
    assert sw("finds $friend.first alive") not in delivery
    assert _sentence("claim:k_sl_3a_a_r1.text", 1) in delivery
    assert _sentence("claim:k_sl_3a_a_r1.text", 5) in delivery


def test_3a_a_variants_keep_their_literal_dependencies_and_a_r2_delivery() -> None:
    entries = _entries()
    assert _requirement_pairs(entries["k_sl_3a_a_r1"].requires) == ()
    assert _establish_pairs(entries["k_sl_3a_a_r1"].establishes) == (
        ("friend_reached", True),
        ("uprising_prepared", True),
    )
    assert _requirement_pairs(entries["k_sl_3a_a_r2"].requires) == ()
    assert _establish_pairs(entries["k_sl_3a_a_r2"].establishes) == (
        ("friend_reached", True),
        ("uprising_prepared", True),
    )
    assert entries["k_sl_3a_a_r2"].delivery_text == A_R2_DELIVERY


def test_3a_reunion_deliveries_preserve_the_opening_and_canonical_statements() -> None:
    entries = _entries()
    assert all("embrace" in entries[entry_id].delivery_text for entry_id in ("k_sl_3a_a_r1", "k_sl_3a_a_r2"))
    assert all(
        not any(word in entries[entry_id].delivery_text for word in (sw("$friend.nickname"), sw("$friend.nickname,")))
        for entry_id in ("k_sl_3a_a_r1", "k_sl_3a_a_r2")
    )
    delivery = next(item for item in PACKAGE.deliveries if item.fact_id == "friend_reached")
    assert delivery.cue_text == sw("$friend.first speaks into a $secret_channel.noun beside the captives.")
    assert entries["k_sl_3a_a_r1"].statement == NEW_A_R1_STATEMENT
    assert entries["k_sl_3a_a_r2"].statement == NEW_A_R2_STATEMENT


def test_3a_a_statements_change_together_without_changing_their_contracts() -> None:
    entries = _entries()
    expected_contracts = {
        "k_sl_3a_a_r1": {
            "delivery_text": A_R1_DELIVERY,
            "must_convey": (),
            "requires": (),
            "establishes": (("friend_reached", True), ("uprising_prepared", True)),
            "action_evidence": (
                (
                    "look",
                    "search",
                    "check",
                    "examine",
                    "inspect",
                    "read",
                    "study",
                    "find",
                    "trace",
                    "follow",
                    "enter",
                    "listen",
                    "free",
                    "help",
                    "use",
                    "organize",
                    "coordinate",
                    "rescue",
                    "ask",
                    "talk to",
                    "speak to",
                    "go to",
                    "call to",
                    "open",
                    "release",
                    "unlock",
                    "let out",
                ),
                (
                    sw("$friend.first"),
                    sw("$friend.first's voice"),
                    "radio voice",
                    "the radio voice",
                    sw("$secret_channel.noun"),
                    sw("$secret_channel.plural"),
                    "secret message",
                    "secret messages",
                    "holding block",
                    "holding blocks",
                    "captives",
                    "the captives",
                    "prisoners",
                    "the prisoners",
                    "prisoner escape",
                    "the prisoner escape",
                    "detention block",
                    "detention cells",
                    "cells",
                    "holding cells",
                    "cell doors",
                    "the detention cells",
                ),
            ),
            "earn_when": sw(
                "finds $friend.first in detention, goes to her or speaks to her, "
                "frees the captives, or helps $friend.first"
            ),
        },
        "k_sl_3a_a_r2": {
            "delivery_text": A_R2_DELIVERY,
            "must_convey": (),
            "requires": (),
            "establishes": (("friend_reached", True), ("uprising_prepared", True)),
            "action_evidence": (
                (
                    "ask",
                    "question",
                    "talk",
                    "speak",
                    "tell",
                    "press",
                    "discuss",
                    "inquire",
                    "probe",
                    "consult",
                    "listen",
                    "hear",
                ),
                (sw("$friend.first"),),
                (
                    "other site",
                    "other sites",
                    "the other sites",
                    "more sites",
                    "other facility",
                    "hidden sites",
                    "the sites",
                ),
            ),
            "earn_when": sw("asks $friend.first about other sites"),
        },
    }
    for entry_id, expected in expected_contracts.items():
        entry = entries[entry_id]
        assert entry.statement == {"k_sl_3a_a_r1": NEW_A_R1_STATEMENT, "k_sl_3a_a_r2": NEW_A_R2_STATEMENT}[entry_id]
        assert len(entry.statement) < {"k_sl_3a_a_r1": OLD_A_R1_LENGTH, "k_sl_3a_a_r2": OLD_A_R2_LENGTH}[entry_id]
        assert not any(
            term in entry.statement for term in ("unhurried", "share", "shares", sw("reaches $friend.first alive"))
        )
        assert entry.delivery_text == expected["delivery_text"]
        assert entry.must_convey == expected["must_convey"]
        assert _requirement_pairs(entry.requires) == expected["requires"]
        assert _establish_pairs(entry.establishes) == expected["establishes"]
        assert entry.action_evidence == expected["action_evidence"]
        assert entry.earn_when == expected["earn_when"]


def test_3a_opening_does_not_earn_arrival_but_freeing_captives_does() -> None:
    state, engine = _engine()
    assert not any(state.facts.matching(fact_id, "story") for fact_id in ARRIVED)

    engine.provider = _authored_provider("k_sl_3a_a_r1")
    engine.turn("Free the captives.")
    assert all(state.facts.matching(fact_id, "story") for fact_id in ARRIVED)


def test_3a_authored_a_turn_does_not_repeat_the_quiet_moment() -> None:
    for command, entry_id in (
        ("Free the captives.", "k_sl_3a_a_r1"),
        (sw("Ask $friend.first about other sites."), "k_sl_3a_a_r2"),
    ):
        state, engine = _engine()
        engine.provider = _authored_provider(entry_id)
        text = _turn_text(engine.turn(command)).casefold()
        assert text.count("unhurried moment") <= 1

    state, engine = _engine(turn_index=12)
    engine._activate_pacing()
    first = _turn_text(engine.turn("Wait and watch the block.")).casefold()
    text = (
        first
        + " "
        + (_turn_text(engine.turn("Wait and watch the block.")).casefold() if state.current_scene_id == "3A" else "")
    )
    assert state.current_scene_id == "3B"
    assert "two detention blocks never opened behind them" in text
    assert text.count("unhurried moment") <= 1


def test_3a_josephine_cue_is_not_reoffered_after_save_load_and_revisit() -> None:
    state, engine = _engine()
    engine.provider = _authored_provider("k_sl_3a_a_r1")
    engine.turn("Free the captives.")

    restored = RuntimeState.bootstrap(PACKAGE)
    restored.restore_snapshot(RuntimeSnapshot.model_validate_json(state.snapshot().model_dump_json()))
    restored.current_scene_id = "3A"
    restored_engine = RuntimeEngine(
        restored,
        lambda _command: {"segments": [{"kind": "narration", "text": "The block is quiet."}]},
    )
    restored_engine._activate_pacing()
    assert restored.staged_cue_fact_id != "friend_reached"
    assert sw("$friend.first speaks into a $secret_channel.noun beside the captives.") not in {
        segment.text for segment in restored_engine.turn("Look around.").segments
    }


def test_3a_wording_and_runtime_contracts_are_unchanged_except_for_the_requested_objective() -> None:
    frame = next(item for item in PACKAGE.knowledge.scene_frames if item.scene_id == "3A")
    assert frame.pressure == "Give the signal that starts the uprising"
    assert frame.situation.endswith(sw("$friend.first is beside the captives."))
    assert _entries()["k_scene_3a_entry"].statement == story_text("claim:k_scene_3a_entry.says")
    assert _scene().objective == "Give the signal that starts the uprising"


def test_3a_josephine_handoff_delivery_is_unchanged() -> None:
    delivery = next(item for item in PACKAGE.deliveries if item.fact_id == "friend_reached")
    assert delivery.cue_text == sw("$friend.first speaks into a $secret_channel.noun beside the captives.")
    assert delivery.fallback_text == (
        sw(
            "$player.first reaches $friend.first among the holding blocks in the detention sector. They embrace and share one unhurried moment before $friend.first turns back to the radio and the rescue."  # noqa: E501
        )
    )
    assert delivery.must_convey == (
        (
            sw("$player.first reaches $friend.first"),
            sw("reunion with $friend.first"),
            sw("$friend.first is reached"),
            sw("$player.first finds $friend.first"),
            "they are reunited",
            sw("$player.first reaches her"),
        ),
        (
            "detention sector",
            "holding blocks",
            sw("$friend.first's cell"),
            "prisoner block",
            "detention holding block",
            "the cell block",
        ),
    )


def test_3a_reveal_ids_and_dependencies_match_the_three_decision_paths() -> None:
    entries = _entries()
    assert {
        entry_id for entry_id in entries if entry_id.startswith("k_sl_3a_") and entry_id != "k_sl_3a_k_route_effects"
    } == {
        "k_sl_3a_a_r1",
        "k_sl_3a_a_r2",
        "k_sl_3a_b_r1",
        "k_sl_3a_b_r2",
        "k_sl_3a_c_r1",
        "k_sl_3a_c_r2",
        "k_sl_3a_c_r3",
        "k_sl_3a_f_r1",
        "k_sl_3a_g_r1",
        "k_sl_3a_h_r1",
        "k_sl_3a_i_r1",
        "k_sl_3a_j_r1",
        "k_sl_3a_j_r2",
        "k_sl_3a_j_r3",
        "k_sl_3a_l_r1",
        "k_sl_3a_m_r1",
        "k_sl_3a_m_r2",
        "k_sl_3a_p_r1",
        "k_sl_3a_p_r2",
        "k_sl_3a_p_r3",
        "k_sl_3a_n_r1",
        "k_sl_3a_o_r1",
        "k_sl_3a_o_r2",
    }
    expected = {
        "k_sl_3a_b_r1": (
            (("friend_reached", True),),
            (("behavioral_experiments_known", True), ("conditioned_release_plan_known", True)),
        ),
        "k_sl_3a_b_r2": (
            (),
            (("behavioral_experiments_known", True),),
        ),
        "k_sl_3a_j_r1": (
            (),
            (
                ("official_believes", True),
                ("military_override_codes_available", True),
                ("override_codes_deadline_known", True),
            ),
        ),
        "k_sl_3a_j_r2": (
            (("friend_reached", True),),
            (
                ("official_believes", True),
                ("military_override_codes_available", True),
                ("override_codes_deadline_known", True),
            ),
        ),
        "k_sl_3a_j_r3": (
            (("radio_loop_known", True),),
            (
                ("official_believes", True),
                ("military_override_codes_available", True),
                ("override_codes_deadline_known", True),
            ),
        ),
        "k_sl_3a_a_r1": ((), (("friend_reached", True), ("uprising_prepared", True))),
        "k_sl_3a_a_r2": ((), (("friend_reached", True), ("uprising_prepared", True))),
        "k_sl_3a_c_r1": (
            (("friend_reached", True), ("military_override_codes_available", True), ("official_freed_3a", True)),
            (
                ("detention_uprising_started", True),
                ("signal_given_by_player", True),
                ("blocks_sealed_late", True),
                ("antagonist_framed_officials_known", True),
            ),
        ),
        "k_sl_3a_c_r2": (
            (
                ("friend_reached", True),
                ("military_override_codes_available", True),
                ("official_freed_3a", False),
                ("blocks_sealed_late", False),
            ),
            (("detention_uprising_started", True), ("signal_given_by_player", True), ("official_left_behind", True)),
        ),
        "k_sl_3a_c_r3": (
            (
                ("friend_reached", True),
                ("military_override_codes_available", True),
                ("official_freed_3a", False),
                ("blocks_sealed_late", True),
            ),
            (("detention_uprising_started", True),),
        ),
        "k_sl_3a_m_r1": (
            (
                ("friend_reached", True),
                ("military_override_codes_available", False),
            ),
            (("signal_refusal_heard", True),),
        ),
        "k_sl_3a_m_r2": (
            (("friend_reached", False),),
            (("signal_refusal_heard", True),),
        ),
        "k_sl_3a_p_r1": (
            (
                ("military_override_codes_available", True),
                ("detention_uprising_started", False),
            ),
            (("authorization_door_refused_3a", True),),
        ),
        "k_sl_3a_p_r2": (
            (
                ("military_override_codes_available", True),
                ("detention_uprising_started", False),
            ),
            (("authorization_door_refused_3a", True),),
        ),
        "k_sl_3a_p_r3": (
            (
                ("official_freed_3a", True),
                ("detention_uprising_started", False),
            ),
            (("authorization_door_refused_3a", True),),
        ),
        "k_sl_3a_n_r1": (
            (("official_believes", True),),
            (
                ("official_freed_3a", True),
                ("antagonist_framed_officials_known", True),
                ("detention_lockdown_spreading", True),
                ("blocks_sealed_late", True),
            ),
        ),
        "k_sl_3a_o_r1": (
            (("official_believes", False), ("detention_lockdown_spreading", False)),
            (("official_refusal_heard", True),),
        ),
        "k_sl_3a_o_r2": (
            (("detention_lockdown_spreading", True), ("official_freed_3a", False)),
            (("official_refusal_heard", True),),
        ),
    }
    for entry_id, (requires, establishes) in expected.items():
        entry = entries[entry_id]
        assert _requirement_pairs(entry.requires) == requires
        assert _establish_pairs(entry.establishes) == establishes


def test_3a_scene_entry_does_not_auto_complete_reveals() -> None:
    state, _engine_instance = _engine()
    assert not any(
        state.facts.matching(fact_id, "story")
        for fact_id in ("friend_reached", "uprising_prepared", "detention_uprising_started")
    )


def test_3a_opening_keeps_the_recorded_character_names(monkeypatch) -> None:
    prompt = _opening_prompt(monkeypatch)
    characters = prompt.split("CHARACTERS:\n", 1)[1].split("\n\n", 1)[0]
    names = {line[2:].split(" is ", 1)[0] for line in characters.splitlines()}
    assert names == {sw("$player.full"), sw("$friend.full"), sw("$theorist.full"), "Imprisoned senior official"}


def test_the_wrist_tags_and_the_checkpoint_reader_are_declared_plainly_and_placed_in_3a():
    items = {item.id: item for item in PACKAGE.world.items}
    for item_id, name in NEW_THINGS.items():
        assert item_id in items, f"missing world item {item_id}"
        item = items[item_id]
        assert item.name == name
        assert item.fixed is True
        assert item.kind == "thing"
        assert item.owner is None and "'s " not in item.name
        assert item_id in _scene().item_ids and item_id in _scene().item_placements, item_id
    assert items["wrist_tags"].scoped_aliases == ("tags", "tag", "wrist tag")
    assert items["checkpoint_reader"].scoped_aliases == ("reader", "card reader")
    placements = _scene().item_placements
    assert all(placements[item_id].text for item_id in NEW_THINGS)
    assert all(placements[item_id].parent == "detention_level" for item_id in NEW_THINGS)
    assert set(PACKAGE.world.facts) >= NEW_FACTS


def test_the_calendar_and_photograph_reveals_in_1a_earn_the_lemon_cake_fact():
    entries = _entries()
    earning = [
        entry.id
        for entry in entries.values()
        if any(operation.fact_id == "lemon_cake_calendar_read" for operation in entry.establishes)
    ]
    assert earning == ["k_sl_1a_g_r2", "k_sl_1a_l_r2"]
    for entry_id in earning:
        facts = {(operation.fact_id, operation.value) for operation in entries[entry_id].establishes}
        assert facts == {("lemon_cake_calendar_read", True)}


def test_four_new_optional_storylets_share_their_beats_windows_and_conditions():
    routes = _routes()
    expected = {
        "SL-3A-F": ({("friend_reached", True)}, "scene-3a1--the-detention-block"),
        "SL-3A-G": ({("friend_reached", True)}, "scene-3a1--the-detention-block"),
        "SL-3A-H": (
            {("behavioral_experiments_known", True), ("lemon_cake_calendar_read", True), ("friend_reached", True)},
            "scene-3a2--the-experiments",
        ),
        "SL-3A-I": ({("friend_reached", True)}, "scene-3a4--the-uprising-begins"),
    }
    for storylet_id, (conditions, source_beat) in expected.items():
        route = routes[storylet_id]
        assert route.scene_id == "3A"
        assert len(route.realizations) == 1
        realization = route.realizations[0]
        assert (route.earliest_turn, route.target_turn, route.latest_turn) == (0, 8, 9)
        actual = {(item.fact_id, item.equals) for item in route.activation_conditions}
        assert actual == conditions
        assert realization.id == f"{storylet_id}-R1"
        assert realization.source_beats == (source_beat,)
        assert realization.protected_knowledge_boundaries == ("secret_system_phase_two",)


def test_the_new_reveals_are_quiet_short_and_exact():
    entries = _entries()
    expected = {
        "k_sl_3a_f_r1": (
            "wrist_tags_read",
            {("friend_reached", True)},
            (
                ["read", "look at", "check", "examine", "inspect", "study"],
                ["wrist tags", "wrist tag", "tags", "tag"],
            ),
            ["wrist_tags"],
            ("player", "wrist_tags", "captives", "friend"),
            (sw("$friend.first").casefold(), "held", "tag"),
        ),
        "k_sl_3a_g_r1": (
            "radio_loop_known",
            {("friend_reached", True)},
            (
                [
                    "listen to",
                    "listen",
                    "hear",
                    "tune",
                    "study",
                    "check",
                    "examine",
                    "trace",
                    "inspect",
                    "look at",
                    "tune in",
                    "tune in to",
                    "turn on",
                ],
                [
                    sw("$secret_channel.noun"),
                    sw("the $secret_channel.noun"),
                    "radio",
                    "radios",
                    "announcement",
                    "announcements",
                    "secret message",
                    "secret messages",
                    "loop",
                    "radio message",
                    "radio messages",
                    "message",
                    "messages",
                    "radio loop",
                    "the loop",
                    "loop message",
                ],
            ),
            ["secret_channel"],
            ("player", "secret_channel", "friend"),
            ("one word", "guards", "stops"),
        ),
        "k_sl_3a_h_r1": (
            "friend_private_proof",
            {
                ("friend_reached", True),
                ("behavioral_experiments_known", True),
                ("lemon_cake_calendar_read", True),
            },
            (
                ["ask", "test", "question", "quiz", "press", "probe"],
                ["lemon cake", "the lemon cake", "calendar", "the calendar", "kitchen calendar", "birthday"],
            ),
            [],
            ("player", "friend"),
            ("lemon cake", "saturday"),
        ),
        "k_sl_3a_i_r1": (
            "checkpoint_opened",
            {("friend_reached", True)},
            (
                ["watch", "check", "examine", "study", "look at", "inspect"],
                ["checkpoint reader", "the checkpoint reader", "reader", "card reader", "checkpoint door"],
            ),
            ["checkpoint_reader"],
            ("player", "theorist", "checkpoint_reader"),
            ("first pass", sw("$theorist.first").casefold(), "watch"),
        ),
    }
    forbidden = ("phase two", "uprising", "broadcast", "sensor fault", "ticket header", "ninety seconds")
    for entry_id, (fact_id, required, evidence, reach_entity_ids, entity_ids, phrases) in expected.items():
        entry = entries[entry_id]
        assert entry.audience.kind == "public" and entry.audience.player_visible is True
        assert entry.available_in_scenes == ("3A",)
        assert entry.voiceable is False and entry.relevance.priority == -1
        assert {(item.fact_id, item.equals) for item in entry.requires} == required
        assert [list(group) for group in entry.action_evidence] == [*evidence]
        assert entry.reach_entity_ids == tuple(reach_entity_ids)
        assert entry.entity_ids == entity_ids
        assert entry.must_convey and len(entry.statement) <= 90
        text = entry.delivery_text.casefold()
        assert not any(word in text for word in forbidden), entry_id
        assert all(phrase in text for phrase in phrases), entry_id
        assert {(operation.fact_id, operation.value) for operation in entry.establishes} == {(fact_id, True)}


def test_the_probe_defects_are_cured_at_the_source():
    entries = _entries()
    placements = _scene().item_placements
    # Echo: what the narrator would write before the delivery lives in the thing's placement text, so the
    # delivery says only what is new (the 1C door and 2B badge technique).
    assert "same transfer date" in placements["wrist_tags"].text and "already past" in placements["wrist_tags"].text
    assert "repeat" in placements["secret_channel"].text
    tags = entries["k_sl_3a_f_r1"]
    assert "already past" not in tags.delivery_text.casefold()
    assert all("already past" not in variant.text.casefold() for variant in tags.delivery_variants)
    assert [list(group) for group in tags.must_convey] == [["tag", "wrist tag"], ["held"]]
    loop = entries["k_sl_3a_g_r1"]
    assert "on repeat" not in loop.delivery_text.casefold()
    assert [list(group) for group in loop.must_convey] == [["code words", "secret messages"], ["one word"]]
    assert "code words" in loop.delivery_text.casefold()
    assert all("code words" in variant.text.casefold() for variant in loop.delivery_variants)
    proof = entries["k_sl_3a_h_r1"]
    assert "Saturday, circled, K, lemon cake" not in proof.delivery_text
    # Echo: the narrator writes Josephine's feeling itself (2 of 4 replicates), so the delivery says only that the
    # details are right.
    proof_text = proof.delivery_text.casefold()
    assert not any(word in proof_text for word in ("sorry", "wall", "missed", "facility"))
    assert "never saw" in proof.statement and "kitchen calendar" in proof.statement
    # Rejected turn: the narrator must carry the cake and one of the day or the birthday, not all three words.
    assert [list(group) for group in proof.must_convey] == [["lemon cake"], ["Saturday", "birthday"]]
    # Contradiction: the narrator invents a keypad stare, so the reveal must not name the keypad at all.
    reader = entries["k_sl_3a_i_r1"]
    texts = [reader.statement, reader.delivery_text, *(variant.text for variant in reader.delivery_variants)]
    assert not any("keypad" in text.casefold() for text in texts)
    assert not any("keypad" in term.casefold() for group in reader.must_convey for term in group)
    assert [list(group) for group in reader.must_convey] == [["checkpoint reader", "reader"], ["first pass"]]
    assert "reader" in reader.delivery_text.casefold()


def test_sl_3a_a_text_when_with_reach() -> None:
    entry = _entries()["k_sl_3a_a_r1"]
    variant = next(item for item in entry.delivery_variants if item.requires == ("possible_friend_reached",))

    assert "watch is on her wrist" in variant.text
    assert "intake tag" in variant.text
    assert "the watch I gave you" in variant.text


def test_sl_3a_a_text_when_without_reach() -> None:
    entries = _entries()
    variants = [
        variant
        for entry_id in ("k_sl_3a_a_r1", "k_sl_3a_a_r2")
        for variant in entries[entry_id].delivery_variants
        if variant.requires == ("possible_friend_unreached",)
    ]

    assert len(variants) == 2
    assert all("the watch I gave you" not in variant.text for variant in variants)
    assert "watch is on her wrist" not in variants[0].text
    assert "sees the intake tag on" in variants[0].text


def test_watch_gift_is_planted_before_it_pays_off() -> None:
    catalog = yaml.safe_load((ROOT / "source" / "catalog.yaml").read_text(encoding="utf-8"))
    scene_1a = _source_scene("1A")
    scene_1c = _source_scene("1C")
    scene_3a = _source_scene("3A")

    assert "birthday gift from $friend" in scene_1a["placements"]["player_watch"]["text"]
    description = catalog["items"]["player_watch"]["description"]
    assert "birthday gift" in description
    assert "engraved on the back" in description

    handoff = _reveal_variant(scene_1c, "k_sl_1c_c_reach_her")
    success_texts = [handoff["text"], *(item["text"] for item in handoff["text_when"])]
    assert all("birthday watch, engraved on the back" in text for text in success_texts)
    assert all("$friend" not in text for text in success_texts)

    reached_texts = [
        text_when["text"]
        for claim_id in ("k_sl_3a_a_r1", "k_sl_3a_a_r2")
        for variant in [_reveal_variant(scene_3a, claim_id)]
        for text_when in variant["text_when"]
        if text_when["when"] == ["possible_friend_reached"]
    ]
    assert len(reached_texts) == 2
    assert all("the watch I gave you" in text for text in reached_texts)


def test_guarded_terms_are_said_only_by_the_variants_that_require_their_facts():
    entries = _entries()
    wrist_tags = entries["k_sl_3a_f_r1"]
    assert not wrist_tags.delivery_variants
    assert "sensor fault" not in wrist_tags.delivery_text.casefold()
    expected = {
        "k_sl_3a_g_r1": ("broadcast_loop_confirmed", "ninety seconds"),
        "k_sl_3a_i_r1": ("badge_craft_noted", "gate"),
    }
    for entry_id, (fact_id, phrase) in expected.items():
        entry = entries[entry_id]
        variants = [variant for variant in entry.delivery_variants if fact_id in variant.requires]
        assert len(variants) == 1, entry_id
        assert phrase in variants[0].text.casefold(), entry_id
        assert phrase not in entry.delivery_text.casefold(), entry_id
    assert not entries["k_sl_3a_h_r1"].delivery_variants


def test_the_wrist_tags_are_read_after_arriving_and_not_before():
    command = "Read the wrist tags."
    state, engine = _engine(true_facts=ARRIVED)
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_f_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, command)
    assert handoff is None or handoff.candidate.id != "k_sl_3a_f_r1"


def test_the_radios_give_up_their_loop_after_arriving():
    command = sw("Listen to the $secret_channel.noun.")
    state, engine = _engine(true_facts=ARRIVED)
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_g_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, command)
    assert handoff is None or handoff.candidate.id != "k_sl_3a_g_r1"


def test_the_uprising_signal_puts_the_stolen_radio_in_claires_hands():
    state, _ = _engine()
    before = world_for(PACKAGE, state.facts)
    assert before.holder("secret_channel") is None
    state.facts.assert_fact(Fact(predicate="detention_uprising_started", subject="story", value="true"))
    assert apply_world_effects(PACKAGE, state.facts) == ()
    after = world_for(PACKAGE, state.facts)
    assert after.holder("secret_channel") == "player"


def test_josephines_proof_needs_experiment_knowledge_and_the_kitchen_calendar():
    command = sw("Ask $friend.first about the lemon cake.")
    facts = (*ARRIVED, "behavioral_experiments_known", "lemon_cake_calendar_read")
    state, engine = _engine(true_facts=facts)
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_h_r1"
    for missing in ("behavioral_experiments_known", "lemon_cake_calendar_read"):
        state, engine = _engine(true_facts=tuple(fact for fact in facts if fact != missing))
        handoff = _handoff(engine, state, command)
        assert handoff is None or handoff.candidate.id != "k_sl_3a_h_r1", missing


def test_the_checkpoint_reader_can_be_watched_after_arriving():
    command = "Check the checkpoint reader."
    state, engine = _engine(true_facts=ARRIVED)
    handoff = _handoff(engine, state, command)
    assert handoff is not None and handoff.candidate.id == "k_sl_3a_i_r1"
    state, engine = _engine()
    handoff = _handoff(engine, state, command)
    assert handoff is None or handoff.candidate.id != "k_sl_3a_i_r1"
