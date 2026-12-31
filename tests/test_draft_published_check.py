from pathlib import Path

from storygame.runtime.draft_line import composed_line_rejected
from storygame.runtime.draft_record import PieceRecord
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))


def _record(*, draft_prose_published: bool) -> PieceRecord:
    return PieceRecord(
        line_index=1,
        piece_index=1,
        command="Search the desk drawer.",
        scene="1A",
        freytag_phase="exposition",
        objective_id="objective",
        turn_before=0,
        turn_after=1,
        outcome="committed",
        draft_prose="The selection system watches the room.",
        draft_prose_published=draft_prose_published,
    )


def test_discarded_draft_with_guarded_phrase_does_not_reject_line() -> None:
    state = RuntimeState.bootstrap(PACKAGE)

    assert not composed_line_rejected(state, (_record(draft_prose_published=False),))


def test_published_draft_with_guarded_phrase_still_rejects_line() -> None:
    state = RuntimeState.bootstrap(PACKAGE)

    assert composed_line_rejected(state, (_record(draft_prose_published=True),))
