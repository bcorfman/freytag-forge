"""Offline: what the narrator is actually asked, one turn after the drawer clue. Fake transport, no network."""
import pytest
from tests.test_recent_cue_reference import _engine, _state

for cmd in ("Search beneath CJD.", "Do not open the back door.", "Ask what Frank did.", "Do not leave.",
            "Ask if she did it.", "Search the kitchen."):
    mp = pytest.MonkeyPatch()
    mp.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state, captured = _state(), []
    engine = _engine(mp, state, captured, with_capture=True)
    first = engine.turn("Go in the house.")
    shown = any("newly carved" in s.text for s in first.segments)
    result = engine.turn(cmd)
    line = captured[-1]["user"].rstrip().splitlines()[-1]
    card = any(f.predicate == "memory_card_recovered" and f.value == "true" for f in state.facts.asserted)
    print(f"clue shown={shown} | {line!r:62} reveals={result.selected_knowledge_ids} card_taken={card}")
    mp.undo()
