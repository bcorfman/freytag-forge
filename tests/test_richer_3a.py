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
A_R1_DELIVERY = story_text("claim:k_sl_3a_a_r1.text")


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


def test_3a_opening_does_not_earn_arrival_but_freeing_captives_does() -> None:
    state, engine = _engine()
    assert not any(state.facts.matching(fact_id, "story") for fact_id in ARRIVED)

    engine.provider = _authored_provider("k_sl_3a_a_r1")
    engine.turn("Free the captives.")
    assert all(state.facts.matching(fact_id, "story") for fact_id in ARRIVED)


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


def test_sl_3a_a_text_when_with_reach() -> None:
    entry = _entries()["k_sl_3a_a_r1"]
    variant = next(item for item in entry.delivery_variants if item.requires == ("possible_friend_reached",))

    assert "watch is on her wrist" in variant.text
    assert "intake tag" in variant.text
    assert "the watch I gave you" in variant.text


def test_the_uprising_signal_puts_the_stolen_radio_in_claires_hands():
    state, _ = _engine()
    before = world_for(PACKAGE, state.facts)
    assert before.holder("secret_channel") is None
    state.facts.assert_fact(Fact(predicate="detention_uprising_started", subject="story", value="true"))
    assert apply_world_effects(PACKAGE, state.facts) == ()
    after = world_for(PACKAGE, state.facts)
    assert after.holder("secret_channel") == "player"
