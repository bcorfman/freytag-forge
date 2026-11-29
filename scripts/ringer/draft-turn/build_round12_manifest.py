"""Round 12 of the draft-turn bridge: rung E10, first half. Progress, stall count and quiet count from records."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Your tests: `... -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_pacing.py tests/test_draft_record.py`. Another task may run beside yours: use at most 4 workers and never run the whole test suite. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Time budget: your test files together must finish in under 20 s.

BACKGROUND. A new engine path, not built yet, writes one typed record per command it runs (storygame/runtime/draft_record.py, class PieceRecord). A typed line may split into several pieces, which share line_index. Pacing counters tell the engine when a player is stuck or a scene has gone quiet. They are DERIVED from records every time; nothing stores a separate counter, so undoing a turn (dropping its record) restores them. This task builds the counters only. It does not choose what the engine does about them (no cues). Also read factory/outcome_contract.py, function _pacing, and classifier_run in draft_record.py.

YOU OWN ONLY: storygame/runtime/draft_record.py (ADD lines only), storygame/runtime/draft_pacing.py (new), tests/test_draft_record.py, tests/test_draft_pacing.py (new). Do not edit tests/shard_durations.json or any other file. In tests/test_draft_record.py you may only (a) add new names to the expected field-name set in test_all_record_fields_exist_and_round_trip_strictly, (b) add the keys "axis": None, "previous": None, "previous_under": False to the expected readback dict of the "changes" row in the parametrize table, and (c) add new test functions. Every other existing line stays.

PART 1: new record fields (all with defaults, same strict style as the other nested models: named fields, unknown keys and position-only forms refused).
- PieceRecord.about_ids: list[str] = []  (the entity ids this piece's action is about)
- PieceRecord.commitments: list of a new nested model with fields kind ("promise" or "relationship"), by: str, to: str | None = None, about: list[str]  (the ACCEPTED commitments; ids)
- PieceRecord.objective_changed: bool = False
- on the nested change model: axis: str | None = None (the state axis, for op "state"), previous: str | None = None (the value before the change: the parent id for "move", the old pole for "state", None if there was none), previous_under: bool = False
In a record's accepted changes and commitments, thing, by, to and about hold entity ids. No new validators are required.

PART 2: new module storygame/runtime/draft_pacing.py. Story-agnostic, pure functions over records; it never reads command text, prose or the parsed reply, and uses no World. Public interface, exactly (tests call these by module attribute, and the other functions should call is_charged as a module-level function):
```python
@dataclass(frozen=True)
class SceneBaseline:
    preplay_ids: frozenset[str]            # every thing, person, group and place that existed before play
    preplay_character_ids: frozenset[str]  # the characters among them, protagonist included
    protagonist_id: str
    start_values: Mapping[tuple[str, str], object] = <empty>  # values at scene start

def is_charged(record: PieceRecord) -> bool
def progress_kind(record: PieceRecord, earlier: Sequence[PieceRecord], baseline: SceneBaseline) -> str | None
def npc_move_actor(record: PieceRecord, baseline: SceneBaseline) -> str | None
def stall_count(records: Sequence[PieceRecord], scene: str) -> int
def pressure_seen(records: Sequence[PieceRecord], scene: str) -> bool
def quiet_count(records: Sequence[PieceRecord], scene: str) -> int
```
`earlier` may hold records of any scene and of any kind; every function considers only records of the scene in question (for progress_kind: record.scene).

CHARGED. A record is charged (it was a real turn that took effect) if line_restored is False and either stop is None, or stop is "warning" and warning.choice is "continue". Nothing else: not a piece_failure, not a warning that is pending or taken back ("go_back"), not clarification, fixed, infrastructure or composed_rejected. An uncharged record is never progress, never an NPC move, never counted as quiet or pressure, and nothing in it counts as history for later records.

progress_kind returns the first of these that applies, else None (None for an uncharged record). "History" means the charged records of the same scene in `earlier`.
1. "reveal": discovery is set and discovery.granted is True (asked for but denied does not count).
2. "exploration": some id in about_ids is in preplay_ids and is in no about_ids of history.
3. "change": at least one of record.changes is new and old-world. A change's FIELD is (thing, "place") for move, (thing, axis) for state, (thing, "status") for status. Its VALUE is the pair (to, under) for move, otherwise value; its previous value is (previous, previous_under) for move, otherwise previous, and there is none when previous is None. A change counts only if (a) every entity it names is in preplay_ids: thing, by, and for a move also to; and (b) its new value was never reached before for that field in this scene. Reached values are: start_values[(thing, field)] if given (field is "place" with value (parent_id, under), or the axis name with the pole); every previous and new value of that field in history's changes; the previous and new values of earlier changes in THIS record (even ones that did not themselves count); and this change's own previous value. So going back to an earlier value, including the starting one, never counts.
4. "commitment": some commitment where `by` is in preplay_ids (something created during play commits nothing that counts), AND by or to is in preplay_character_ids, AND about contains an id in preplay_ids or the record's objective_id, AND history has no commitment with the same kind, by, to and set of about.
5. "thread": a thread event "paid_off". No other thread event counts (in particular not "closed_empty").
6. "objective": objective_changed is True.
Creating things (additions) is never progress by itself.

npc_move_actor: for a charged record, the first actor, looking at changes' `by` in order and then commitments' `by`, that is in preplay_character_ids and is not the protagonist; else None.

stall_count: typed lines without progress in a row. Group the scene's records by line_index, in line order. For each line: if any of its records is line_restored, the whole line changes nothing. Otherwise, if any charged record has record.progress True, the count becomes 0. Otherwise add 1 (at most 1 per line, however many pieces) if the line has a charged record that is not an authored recovery turn, or a record with stop "piece_failure"; otherwise leave the count unchanged. An authored recovery turn is one where recovery is set and BOTH cost_committed and cost_shown are True. stall_count reads the stored record.progress; it does not recompute it, and ignores progress on uncharged records.

pressure_seen: True if any charged record of the scene has pressure_event True.

quiet_count: the number of charged turns since something happened. Over the scene's charged records in order: it is 0 until the first record with pressure_event True (that record leaves it at 0; an npc_move or a reveal does not start it). After that, a record resets it to 0 if it has pressure_event True, npc_move True, or a granted discovery; otherwise it adds 1. Uncharged records never change it (this deliberately differs from _pacing, which also counts rejected turns). On a run where every record is committed with stop None, and a granted discovery always comes with a new attributed grounding id, the highest quiet_count over all prefixes equals classify_run's pacing quiet_stretch.

TESTS (tests/test_draft_pacing.py). The project owner requires a test for everything that must NOT happen. In each scenario the rule named must be the ONLY reason for the expected result: everything else must be valid and eligible, so that code ignoring just that rule would fail on a plain assertion. For every "does not count", give the nearby case that does. Cover:
- charged: each uncharged kind, and line_restored, is not progress / not an NPC move / not quiet / not pressure / not history (for exploration, change and commitment history); a continued warning counts.
- reveal: denied does not count. exploration: a second visit does not; another scene's visit and an uncharged record's do not block it; an id not in preplay_ids does not count.
- change: separately an invented thing, invented destination and invented by; value reached in an earlier record; start_values only (no earlier record, and the change's previous is a third value); previous only (the value is known only from some record's previous, including this change's own); a value reached earlier in the same piece by a change that itself did not count; another scene's history does not block; under makes a different place; the same pole word on a different axis is a different field.
- commitment: by an invented actor (even to the protagonist); with no old character (by an old group, to nobody); about only invented things; a repeat; and the may case where about names only the objective id.
- thread: closed_empty and every other non-paid_off event do not count. additions alone do not count.
- npc_move_actor: protagonist, invented actor and uncharged record give None; a commitment's actor counts.
- stall: once per line; a piece_failure line adds one; each free stop, a go_back and a pending warning change nothing; a restored line changes nothing, even with progress; a recovery turn changes nothing but a half recovery does; progress on an uncharged record does not reset; other scenes are ignored; progress resets, whichever piece of the line has it.
- quiet and pressure: nothing counts before the first pressure; an npc_move does not start it; piece_failure, go_back, pending and free stops change nothing even if they carry pressure_event; each of the three resets; a denied discovery does not reset; other scenes ignored.
- the comparison with classify_run on several committed runs.
Parametrize and use a small record builder to keep it compact.

TEST-FIRST, two-sided, in this order. Add the record fields (Part 1) first, with your record tests.
1. Write draft_pacing.py as an ALLOW-EVERYTHING stub: is_charged True; progress_kind "reveal"; npc_move_actor "someone"; stall_count 99; pressure_seen True; quiet_count 99. Write all the tests. Run tests/test_draft_pacing.py with --junitxml=RED-allow.xml.
2. Change it to REFUSE EVERYTHING: False, None, None, 0, False, 0. Run again with --junitxml=RED-refuse.xml.
In BOTH runs every failure must be a plain assertion failure (a TypeError, AttributeError, ValidationError or setup error means a test is broken: fix it and rerun that stage).
3. Implement. Run `... -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_pacing.py tests/test_draft_record.py tests/test_draft_reply.py tests/test_draft_scorer.py tests/test_outcome_contract.py tests/test_architecture_boundaries.py` and save the output to GREEN.txt.
Keep RED-allow.xml, RED-refuse.xml, GREEN.txt and NOTES.md (what you decided, anything unclear or that did not hold, what is not covered) in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms the allowed edits only; reads your two XML files; runs its own acceptance cases; then reruns YOUR tests about 60 times, each time with one rule above switched off, and requires some test of yours to fail on an assertion every time; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round12",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "e10-pacing-counters",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "ownership": [
                "storygame/runtime/draft_record.py",
                "storygame/runtime/draft_pacing.py",
                "tests/test_draft_record.py",
                "tests/test_draft_pacing.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/e10a/check_e10a.sh",
            "verified": (
                "Progress, stall and quiet counts come only from turn records; walking back, inventing things, "
                "failed and taken-back turns never count, and switching off any one rule makes a test fail."
            ),
        }
    ],
}

out = Path(__file__).with_name("round12-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
