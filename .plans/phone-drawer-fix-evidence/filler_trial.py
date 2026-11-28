"""Offline trial only: ignore filler words by patching in memory, then replay through the provider."""
import pytest
from storygame.runtime import recent_cue as rc
from tests.test_recent_cue_reference import _engine, _state

FILLER = frozenset("do does did not don't didn't is are was were be been have has had can could will would should".split())
orig = rc._content_words
rc._content_words = lambda v: orig(v) - FILLER

def run(setup, commands):
    for cmd in commands:
        mp = pytest.MonkeyPatch(); mp.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
        state, captured = _state(), []
        engine = _engine(mp, state, captured, with_capture=True)
        for line in setup:
            engine.turn(line)
        result = engine.turn(cmd)
        card = any(f.predicate == "memory_card_recovered" and f.value == "true" for f in state.facts.asserted)
        print(f"  {captured[-1]['user'].rstrip().splitlines()[-1]!r:66} card_taken={card}")
        mp.undo()

print("after the new clue:")
run(["Go in the house."], ["Do not open the back door.", "Ask what Frank did.", "Do not leave.", "Ask if she did it.",
                           "Search beneath CJD.", "Search the initials beneath."])
print("gap follow-ups after opening and closing the drawer:")
run(["Open the drawer.", "Close the drawer."], ["Search the gap.", "Feel along the gap.", "Check the gap."])
