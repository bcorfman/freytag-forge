import pytest
from tests.test_recent_cue_reference import _engine, _state
for cmd in ("Search for Josephine's work bag and any clue to where she went.", "Search the house.", "Call Josephine."):
    mp = pytest.MonkeyPatch(); mp.setenv("FREYTAG_SEMANTIC_REVEAL", "0")
    state, captured = _state(), []
    engine = _engine(mp, state, captured, with_capture=True)
    assert engine.turn("Read the messages on Josephine's phone.").selected_knowledge_ids == ("k_sl_1a_j_r1",)
    engine.turn(cmd)
    print(repr(captured[-1]["user"].rstrip().splitlines()[-1])); mp.undo()
