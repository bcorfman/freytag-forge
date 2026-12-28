import json
from pathlib import Path

import pytest

from storygame.runtime.candidate_matcher import uniquely_matched_authored_handoff
from storygame.runtime.capture import build_capture_provider, capture_prompt_variant
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.engine import RuntimeEngine
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package
from storygame.story_source.lookup import story_text
from tests.story_words import sw

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
CUE_TEXT = sw(
    "Fresh initials are scratched into the drawer at $friend.first's workstation. In college they used to leave notes for each other under desk drawers."  # noqa: E501
)
friend_KNEW_SENTENCE = sw("$friend.first always knew where $player.first would look.")


@pytest.mark.parametrize(
    "address",
    [
        "claim:k_sl_1a_b_r0.text",
        "claim:k_sl_1a_b_r0w.text",
    ],
)
def test_1a_friend_codes_reach_the_player(address: str) -> None:
    assert friend_KNEW_SENTENCE in story_text(address, package=PACKAGE)
    assert sw(
        "$friend.first titled the folders after their old dorm, so only $player.first would read them as a message."
    ) in story_text("claim:k_sl_1a_b_r1.text", package=PACKAGE)


def test_1a_handoff_does_not_repeat_the_card_find() -> None:
    assert friend_KNEW_SENTENCE not in story_text("delivery:federal_program_known.fallback_text", package=PACKAGE)


def _projected_handoff(player_input: str):
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-E")
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    return uniquely_matched_authored_handoff(player_input, projection.candidates)


class _Response:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode()


def _captured_engine(monkeypatch) -> tuple[RuntimeEngine, list[dict[str, object]]]:
    captured: list[dict[str, object]] = []

    def open_request(request, **_kwargs: object) -> _Response:
        captured.append(json.loads(request.data))
        return _Response({"narration": '{"segments":[{"kind":"narration","text":"The house remains quiet."}]}'})

    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", open_request)
    state = RuntimeState.bootstrap(PACKAGE)
    engine = RuntimeEngine(
        state,
        CloudflareTurnProvider(worker_url="https://worker.example/turn", token="", state=state),
    )
    engine.opening()
    return engine, captured


@pytest.mark.parametrize(
    "player_input",
    [
        "Examine the drawer's lower edge.",
        "Feel along the drawer's lower edge.",
        "Inspect the bottom edge of the drawer.",
        sw("Check the lower edge of the $player.initials.upper drawer."),
        sw("Search the lower edge of $friend.first's workstation."),
        "Feel the drawer's lower edge.",
        sw("Inspect the gap beneath the $player.initials.upper drawer."),
        "Search beneath the drawer.",
        sw("Look under the $player.initials.upper drawer."),
        "Look underneath the drawer.",
        "Check the underside of the workstation.",
        "Feel beneath the drawer.",
        "Check the bottom of the drawer.",
    ],
)
def test_1a_drawer_words_select_drawer_reveal(player_input: str) -> None:
    handoff = _projected_handoff(player_input)

    assert handoff is not None
    assert handoff.candidate.id == "k_sl_1a_b_r0"


@pytest.mark.parametrize(
    "player_input",
    [
        sw("Open the $player.initials.upper drawer."),
        "Open the high-riding drawer.",
        "Inspect the workstation.",
        "Inspect the drawer.",
        "Examine the drawer's top edge.",
        "Inspect the edge of the drawer.",
        "Pull the drawer open.",
        sw("Lift the $player.initials.upper drawer."),
        "Open the workstation drawer.",
        "Take the note.",
    ],
)
def test_1a_drawer_words_select_nothing(player_input: str) -> None:
    assert _projected_handoff(player_input) is None


@pytest.mark.parametrize("player_input", ["Inspect the back door.", "Inspect the gate."])
def test_1a_other_places_do_not_select_drawer_reveal(player_input: str) -> None:
    handoff = _projected_handoff(player_input)

    assert handoff is None or handoff.candidate.id != "k_sl_1a_b_r0"


def test_1a_handoff_cue_points_to_the_drawer_without_revealing_the_clue() -> None:
    handoff = next(handoff for handoff in PACKAGE.deliveries if handoff.scene_id == "1A")

    assert handoff.cue_text == CUE_TEXT
    assert "gap" not in handoff.cue_text
    assert sw("$player.initials.upper") not in handoff.cue_text


def test_1a_drawer_cue_is_only_composed_once_at_the_provider_boundary(monkeypatch) -> None:
    engine, captured = _captured_engine(monkeypatch)

    door_turn = engine.turn("Inspect the back door.")
    first_turn = engine.turn("Check the kitchen floor.")
    second_turn = engine.turn("Look at the chair.")

    for payload in captured:
        user_prompt = payload["user"]
        if "SCENE:\n" not in user_prompt:
            continue
        scene_material = user_prompt.split("SCENE:\n", 1)[1].split("\n\nCONSTRAINTS:", 1)[0]
        assert "newly carved into it" not in scene_material
        assert sw("$player.initials.upper initials carved in drawer") not in scene_material
        assert CUE_TEXT not in user_prompt
        guarded = user_prompt.casefold()
        assert sw("$key_evidence.noun") not in guarded
        assert "gap" not in guarded
        assert "taped" not in guarded
        assert "under the drawer" not in guarded
        assert "beneath the drawer" not in guarded

    assert all(segment.text != CUE_TEXT for segment in door_turn.segments)
    assert sum(segment.text == CUE_TEXT for segment in first_turn.segments) == 1
    assert sum(segment.text == CUE_TEXT for segment in second_turn.segments) == 0


@pytest.mark.parametrize("player_input", ("Search the kitchen.", sw("Read the messages on $friend.first's phone.")))
def test_shipped_capture_prompt_delivers_1a_beat_details_not_prose(
    monkeypatch: pytest.MonkeyPatch, player_input: str
) -> None:
    monkeypatch.setenv("CLOUDFLARE_WORKER_URL", "https://worker.example/turn")
    state = RuntimeState.bootstrap(PACKAGE)
    state.active_event_ids.add("SL-1A-E")
    shipped_variant = capture_prompt_variant(PACKAGE)
    provider = build_capture_provider(state)

    assert provider.prompt_variant["beat_delivery"] == shipped_variant["beat_delivery"]
    shipped_prompt = provider.assemble_turn_prompt(player_input)
    whole_shipped_prompt = "\n".join(
        (str(shipped_prompt["system"]), provider._section_user_prompt(shipped_prompt["context"]))
    )
    assert "how they left notes beneath desk drawers" not in whole_shipped_prompt

    prose_provider = build_capture_provider(state)
    prose_provider.prompt_variant = {**shipped_variant, "beat_delivery": "prose"}
    prose_prompt = prose_provider.assemble_turn_prompt(player_input)
    whole_prose_prompt = "\n".join(
        (str(prose_prompt["system"]), prose_provider._section_user_prompt(prose_prompt["context"]))
    )
    assert "how they left notes beneath desk drawers" in whole_prose_prompt
