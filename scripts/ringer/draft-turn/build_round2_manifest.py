"""Round 2 of the draft-turn bridge: fix E0 so nested record entries are named fields."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python ...`. Tests: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_record.py`. Ruff: `.venv/bin/python -m ruff check <files>` and `.venv/bin/python -m ruff format <files>` (line length 120).

TASK: fix a defect in the turn record, storygame/runtime/draft_record.py. You own ONLY that file and tests/test_draft_record.py. Do not edit any other file, including tests/shard_durations.json. Nothing else imports the module. It must stay story-agnostic: no player verb, story name or story word.

THE DEFECT: seven kinds of nested entry are stored as position-only tuples: refusals, additions, changes, cues, thread_events, model_calls, and review.conflicts. So an entry written with named fields is refused, and an entry written by position is accepted. The module already defines labelled models for these entries and never uses them.

REQUIRED: each of the seven is a list of named, frozen, strict nested records that refuse unknown keys. A plain dict with the field names is accepted. A tuple or a list in place of an entry is refused. `model_validate_json(record.model_dump_json()) == record` still holds with every nested type filled. Type and value limits stay as they are today (for example refusal step 1..14, token counts and latency >= 0, the allowed enum values, strict types with no coercion).

Fields and defaults. A field with no default listed is required.
- refusals: step, code.
- additions: ref, id, kind, role, points_to (default None), downgraded (default False), origin_turn.
- changes: op, thing, by, to (default None), value (default None), under (default False).
- cues: kind ("pressure"|"goal"|"closing"|"remembered"|"near_miss"), thread_id, entity_id, opportunity_id (all three str or None, default None). Not every cue has a thread or an entity, so each kind needs only these: pressure needs none; goal needs entity_id; closing needs thread_id; remembered needs entity_id; near_miss needs both opportunity_id and entity_id. A cue lacking an id its kind needs fails validation. Extra ids are allowed. (Background: .plans/outcome-prototype/fun.md sections 4 to 7 and 14.)
- thread_events: thread_id, event (same values as today), promiser (default None), deadline_turn (default None).
- model_calls: kind ("draft"|"review"), usable, input_tokens, output_tokens, latency_ms.
- review.conflicts: caused_by ("command"|"draft"), fact, uncertain.

Everything else in the module keeps its behaviour: the other fields, the consistency rules and classifier_run.

TEST-FIRST, in this order, and the order matters. Today's module is the starting point, so do not stub anything.
1. Change the tests first, without touching the module. Some existing rows build entries by position (for example `refusals=[(0, "bad")]`, `cues=[("wrong", ...)]`, `model_calls=[("draft", True, "1", 2, 3)]`). After the fix they would still be refused, but for the wrong reason, so rewrite each as a named entry that is invalid ONLY for its stated reason, and first show the same entry with that one thing corrected is accepted. Add table-driven rows covering all seven kinds: the named entry is accepted and read back by field name; an unknown key is refused; the same values given by position are refused. Add rows for the cue rules. Fill all seven kinds in one record and round-trip it through JSON.
2. Run the tests against the unchanged module and save the FULL pytest output to RED.txt in the worktree root. It must show failures caused by this defect, and no ImportError, ModuleNotFoundError, SyntaxError or collection error.
3. Fix the module. Run the tests again and save the full output to GREEN.txt.
Also write NOTES.md (worktree root): what changed, anything unclear here that you had to decide, and what is not covered. Leave all changes uncommitted.

Tests must be complete and useful, not numerous, and run in under 5 seconds. After your run, an independent check runs your new tests against the unfixed module (they must fail), runs its own cases against the interface above, and plants faults in the module that your tests must catch. Follow the field names exactly.
"""

manifest = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round2",
    "max_parallel": 1,
    "worktrees": True,
    "repo": str(Path(__file__).resolve().parents[3]),
    "tasks": [
        {
            "key": "record-nested",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1800,
            "check_timeout_s": 300,
            "ownership": ["storygame/runtime/draft_record.py", "tests/test_draft_record.py"],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/check_record_nested.sh",
            "verified": "Every nested entry in the turn record is named and refuses unknown keys and position-only forms; the worker's new tests fail on the old module and catch four planted faults; an independent check passes.",
        }
    ],
}
out = Path(__file__).with_name("round2-manifest.json")
out.write_text(json.dumps(manifest, indent=2) + "\n")
print(out)
