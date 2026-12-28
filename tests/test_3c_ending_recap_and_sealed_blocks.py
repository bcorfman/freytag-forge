"""3C: the recap opens with $theorist.first's confession, and the sealed blocks get a moment where they matter.

Run 3: the recap printed "The lower levels stand." beside "went under" and "Two holding blocks never opened", and put
the burned hand ("His ... clamped on the relay") after lines that had nothing to do with him. The two blocks the 3A
lockdown sealed were only named in the recap, never met in the scene.
"""

from __future__ import annotations

from pathlib import Path

from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_request import blocked_terms_for_scene
from storygame.runtime.draft_turn import run_draft_line
from storygame.story_package.loader import load_story_package
from storygame.story_source.yamlio import load_document
from tests.scene_harness import scene_engine
from tests.story_words import sw
from tests.test_draft_turn import reply

ROOT = Path("data/stories/continuity-initiative")
PACKAGE = load_story_package(ROOT)
IDLE = reply(sw("$player.first waits."), attempt={"about": [], "relocates": []})
BURNED_HAND = "His burned hand had held the relay open long enough for that confession to go out."


def _scene() -> dict:
    return load_document(ROOT / "source" / "scenes" / "3C.yaml")


def _idle_to_the_end(facts: tuple[str, ...]):
    state, _engine = scene_engine(PACKAGE, "3C", true_facts=facts, turn_index=0)
    published = []
    for _ in range(12):
        if state.story_complete:
            break
        line = run_draft_line(
            state, "Wait.", FakeModel([{"kind": "draft", "piece": 1, "reply": IDLE}] * 3), earlier=[], line_index=1
        )
        published.append(line.published)
    return state, published


def test_the_recap_opens_with_the_confession_and_the_burned_hand_follows_it() -> None:
    additions = _scene()["ending"]["additions"]
    assert [item["when"] for item in additions[:3]] == [
        ["theorist_name_kept"],
        ["theorist_name_erased"],
        ["theorist_hurt_at_relay"],
    ]
    assert additions[2]["text"] == BURNED_HAND
    assert all("barrier_held" not in item["when"] for item in additions)
    assert additions[3]["when"] == ["friend_counted_them_out_3c"]


def test_the_ending_reads_dawn_then_confession_then_burned_hand() -> None:
    facts = ("broadcast_started", "theorist_name_kept", "theorist_hurt_at_relay", "lower_levels_lost")
    state, published = _idle_to_the_end(facts)
    assert state.story_complete
    ending = published[-1]
    assert "Their old lives are gone." in ending
    after = ending[ending.index("Their old lives are gone.") :]
    confession = after.index("confession stood beside the record.")
    assert confession < after.index(BURNED_HAND) < after.index("The lower levels went under.")
    assert "clamped" not in ending


def test_sealed_blocks_are_met_in_the_tunnel_and_the_ending_still_arrives_in_time() -> None:
    state, published = _idle_to_the_end(("broadcast_started", "blocks_sealed_late"))
    assert "Two blocks never opened." in published[3]
    assert "We come back for them." in published[3]
    assert state.story_complete
    assert len(published) <= 8


def test_the_sealed_blocks_moment_never_fires_when_the_blocks_were_not_sealed() -> None:
    state, published = _idle_to_the_end(("broadcast_started",))
    assert not any("Two blocks never opened." in line for line in published[:-1])
    assert state.story_complete


def test_the_moment_names_only_things_that_exist_in_3c() -> None:
    text = sw(_scene()["lines"]["tunnel_run_sealed_3c"]).lower()
    assert [term for term in blocked_terms_for_scene(PACKAGE, "3C") if term.lower() in text] == []
