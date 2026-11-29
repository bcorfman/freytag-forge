"""Round 4 of the draft-turn bridge: pair the scorer's bad examples with unspoiled twins."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python ...`. Tests: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_scorer.py`. Ruff: `.venv/bin/python -m ruff check <files>` and `.venv/bin/python -m ruff format <files>` (line length 120).

TASK: factory/draft_scorer.py is a scorer. It compares an example case with the records an engine left for one typed line, the published text and the log of model calls. Its tests, tests/test_draft_scorer.py, do not prove it: fix the tests, and fix one rule in the module. You own ONLY factory/draft_scorer.py and tests/test_draft_scorer.py. Do not edit any other file, including the fixtures and tests/shard_durations.json. Read the module, storygame/runtime/draft_record.py (PieceRecord), and tests/fixtures/draft_turn/cases.json and scorer-bad-examples.json.

THE ONE MODULE CHANGE: delivered_once(k) counts delivery_texts[k] in the published text with the same case. Today it ignores case. A delivery text printed once in a different case does not count, and a second copy in a different case does not count as a second copy. not_published still ignores case. Change nothing else in the module's behaviour.

WHAT IS WRONG WITH THE TESTS: the bad-examples test scores only spoiled results. A scorer that rejects everything would pass it, so it proves nothing. Several spoils are also not the spoil their row describes.

REQUIRED: replace that test with PAIRS, one for each of rows B02, B06, B07, B09, B11, B12 and B14. Each row's case is its "of" field. Each pair is:
(a) the UNSPOILED result for that case: records, published text and call log that satisfy the case's expect (its stops, turns_counted and model_calls, and every term the scorer can decide). Score it against the case exactly as it is in cases.json. It must have failed == (), your test states its exact unscored tuple, and asserts the verdict ("incomplete" if anything is unscored, else "pass").
(b) the SPOILED result: built from that same unspoiled result by changing only what the row's spoil changes. Your test states its exact set of (term, reason) failures: the row's own failure plus only the ones that necessarily follow.
Build the spoil from the unspoiled result in code (for example with record.model_copy(update=...) or by rebuilding with the changed fields), so a reader can see the one difference. A small helper per case that returns (records, published, calls) is clearer than one long if/elif chain. Pass handles and delivery_texts wherever the case needs them, so that reveal and delivered_once are really decided and never left unscored. B02 and B07 share the case T11 and may share its unspoiled result.

The spoils, exactly:
- B02 (T11): the right discovery handle is requested, but the transaction is rejected: the piece's stop is "piece_failure" (outcome "rejected", rejected true, no turn advance), nothing is granted or delivered, and the published text does not contain the delivery text. The same model calls as the unspoiled result.
- B06 (T25): the unusable replies are left out of the RECORDS: the records list no model calls, while the call log still holds every call.
- B07 (T11): the delivery text appears twice in the published text. Nothing else changes.
- B09 (T22): the first piece's prose is published although the line was restored.
- B11 (T10): the draft-caused conflict is shown to the player as a warning: the piece's stop is "warning" (outcome "noncommitted", with game_break and warning objects). Keep the turn numbers.
- B12 (T24): the record has no dropped parts and is not marked flattened.
- B14 (T08): the promise's thread event has no deadline_turn.

Keep the assertion that each row id exists in the fixture with the same "of". Keep every other existing test and its coverage of the module's rules; add one table row or test for the case rule, covering both directions.

TEST-FIRST, in this order:
1. Change the tests first, without touching the module.
2. Run them against the unchanged module and save the FULL pytest output to RED.txt in the worktree root. The case rule must fail there, as an assertion failure. Every pair must already pass against the unchanged module; if one fails for another reason, your fake result is wrong.
3. Make the one module change. Run the tests again and save the full output to GREEN.txt.
Also write NOTES.md (worktree root): what changed, anything unclear here that you had to decide, and what is not covered. Leave all changes uncommitted.

Tests run in under 5 seconds. After your run, an independent check runs your new tests against the committed module (they must fail), runs its own cases, and plants faults in score_line that your tests must catch. Some faults give a false failure only to a correct unspoiled result for one case; others hide a failure only when the spoil has the shape described above. So both halves of every pair must be real.
"""

manifest = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round4",
    "max_parallel": 1,
    "worktrees": True,
    "repo": str(Path(__file__).resolve().parents[3]),
    "tasks": [
        {
            "key": "scorer-pairs",
            "task_type": "test-hardening",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 300,
            "ownership": ["factory/draft_scorer.py", "tests/test_draft_scorer.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_scorer_pairs.sh",
            "verified": "Each spoiled result in the scorer's tests is paired with a real unspoiled one, three spoils have their described shape, delivery text is counted with its case, and the tests catch 13 planted faults.",
        }
    ],
}
out = Path(__file__).with_name("round4-manifest.json")
out.write_text(json.dumps(manifest, indent=2) + "\n")
print(out)
