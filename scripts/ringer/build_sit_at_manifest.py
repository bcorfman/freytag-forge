"""Ringer manifest: "sit down at the workstation" seats Kristin in the chair and a seated Kristin stays seated (owner yes, 2026-12-19).

Two independent tasks, one change each, run side by side with 8 test workers each (16 cores / 2 runs):
  seat   - the engine seats Kristin when the command sits at a thing that has (or is) a seat.
  stay   - a narrator reply that only restates a seated Kristin's place no longer lifts her out of the seat.
Evidence: a billed replay on 2026-12-19 showed the narrator replying place "Michelle's kitchen" for the sit turn (never the
chair), and a probe showed a seated Kristin replied into "Michelle's kitchen" or "Michelle's workstation" lands in the kitchen.
"""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/sit-at"

PREAMBLE = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here; never edit anything outside it. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (that link is only the shared virtualenv; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 0 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing, run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files. Edit only the files the WHERE paragraph names; never delete or rewrite other files and never touch data/, docs/, scripts/ or .plans/. New test files must be added to tests/shard_durations.json (only for files under tests/; run `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src .venv/bin/python scripts/regen_shard_durations.py --missing-only`; that is the one allowed use of scripts/).

BACKGROUND (both tasks). In the game, player-character Kristin is in Michelle's kitchen. The wooden chair (id workstation_chair, kind seat, seat_for friend_workstation, enter_pole upright, right_text "$player set the wooden chair upright.", enter_text "$player sat down in the wooden chair.") belongs to the workstation (id friend_workstation). Player command "Sit down at the workstation." was narrated as sitting in the chair, but the narrator's structured reply put Kristin's place at "Michelle's kitchen" (never at the chair), so the world never recorded her as seated; the next command "Examine the drawer." was then narrated as "Kristin walks over to the workstation and examines the drawer", and the stay-seated prompt rule (storygame/runtime/item_facts.py, search "stays sitting") was never sent. World facts are the only mutable truth, so the ENGINE must seat her, not wait for the narrator to name the chair."""

# ---------------------------------------------------------------- task: seat

SEAT_STATE = "tests/test_sit_at_state.py"
SEAT_UNIT = "tests/test_sit_at_unit.py"
SEAT_WK = "packages/worldkeeper/tests/test_seat_to_sit_at.py"
SEAT_NEIGHBOURS = [
    "tests/test_seating.py",
    "tests/test_boarding.py",
    "tests/test_boarding_already_seated.py",
    "tests/test_boarding_engine_text.py",
    "tests/test_boarding_turn_prompt.py",
    "tests/test_already_aboard_engine_reply.py",
    "tests/test_jev_questions.py",
    "tests/test_jev_batching.py",
    "tests/test_seat_scope.py",
    "tests/test_world_seats.py",
    "packages/worldkeeper/tests/test_truck_seating.py",
    "tests/test_fixed_refusal.py",
    "tests/test_observation_mode.py",
    "tests/test_observation_open_step.py",
    "tests/test_bench.py",
    "packages/worldkeeper/tests/test_seat_positions.py",
    "packages/worldkeeper/tests/test_can_represent.py",
]

SEAT_SPEC = (
    PREAMBLE
    + f"""

YOUR TASK (change 1 of 1 in this task): when the player's command sits down at a thing that is, or has, a seat, the engine seats the protagonist in that seat before the narrator is called, exactly as it already does for seated-use items.

REQUIRED BEHAVIOUR.
1. packages/worldkeeper/src/worldkeeper/model.py: add a public World method `seat_to_sit_at(self, entity_id, sitter_id) -> str | None`, placed directly after the existing `seats()` method. It is world-state-only logic, so it lives in worldkeeper. It returns: the entity itself when it is a seat (use the existing `_is_seat`) that is visible and has room for the sitter (the existing `has_room(seat_id, sitter_id)`); otherwise the first, in sorted id order, of `self.seats(entity_id)` that has room for the sitter; otherwise None. It returns None when the entity is unknown, hidden, a vehicle (vehicle boarding is a separate flow), when the sitter already is in the chosen seat (`current_seat(sitter_id)` equals it), or when no seat has room.
2. storygame/runtime/jev_questions.py: add `sits_at_thing_payload(command, thing_name)` and `sits_at_thing(ask, command, thing_name) -> bool | None`, written exactly like the existing `boards_vehicle_payload` / `boards_vehicle` pair (a `noul` question keyed `sits_at_thing`, state {{"command": command, "thing": thing_name}}). Its `true` text: "The command has the player sit down, take a seat, or sit at or in the thing." Its `false` text: "The command only walks to, looks at, examines, touches, uses, or talks about the thing, stands up from it, or sits somewhere else." Its instructions: "Decide whether the command has the player sit down at or in the thing."
3. storygame/runtime/seating.py: add `sit_at_thing(world, package, player_input, sits_at) -> SeatingResult` where `sits_at(command, thing_name) -> bool | None`. It considers, in sorted id order, each package item that is visible, shares the protagonist's area (`world.area`), is named in the command (reuse `_command_names_thing` with `world.names(item_id)`), and for which `world.seat_to_sit_at(item_id, protagonist)` is not None. It returns the no-op `SeatingResult(player_input, (), False, ())` when the protagonist is already seated somewhere (`world.current_seat(protagonist)` is not None; changing seats is out of scope) or when there is no such candidate. For the first candidate it asks `sits_at(player_input, world.name(item_id))`: an answer of None appends the issue text `sitting question unanswered for '<name>'` and moves to the next candidate; False moves on to the next candidate; True performs the sit and returns. Asking at least once sets asked=True. The sit copies what `seat_before_use` already does for a chosen seat: if `world.declared_enter_pole(seat)` is set and not in `world.axis_values(seat).values()`, `world.set_axis(seat, pole)` and add the seat item's `right_text` step; then `world.move(protagonist, seat)` and add its `enter_text` step (a failed move appends the issue text `could not move protagonist into '<seat name>': <reason>` and adds no step). The result is `SeatingResult(" ".join((*steps, player_input)), tuple(steps), asked, tuple(issues))`, not consumed (command_consumed False), because the narrator still narrates the walk and the sit.
4. storygame/runtime/capture.py: in the turn flow that already computes `standing`, `taking`, `boarding` and `seating` (search `seat_before_use(`), compute `sitting = sit_at_thing(world, package, command, lambda c, t: sits_at_thing(adapter, c, t))` only when `standing.steps` and `boarding.steps` are empty; otherwise, and also in the `fixed and fixed.refused` branch, `sitting = SeatingResult(command, (), False, ())`. Compute `seating` (the existing seat_before_use call) only when `standing.steps`, `boarding.steps` and `sitting.steps` are all empty. Put `sitting.steps` in `provider_steps` right after `boarding_steps` (so the narrator is told "Just before this: <steps>") and into the command record the same way. Add the keys `sitting_steps`, `sitting_asked` and `sitting_issues` to the turn record next to the `seating_*` keys, add `"sitting": sitting.asked` to its `asked` dict and its issues to the combined `issues`, wherever the seating keys are added (also in the already-aboard early record, with empty values). If bench/core.py copies the `seating_*` keys into its turn records, copy the `sitting_*` keys the same way. If the Jev batching or prefetch code keeps a list of known question keys, register `sits_at_thing` there the way `boards_vehicle` is.
5. Behaviour that must NOT change: a command that names no seat or furniture-with-a-seat asks nothing new (no Jev question, no extra request); the truck/boarding flow and the laptop `seat_before_use` flow are unchanged; commands issued while already seated are unchanged.

WHERE. Edit only: packages/worldkeeper/src/worldkeeper/model.py, storygame/runtime/seating.py, storygame/runtime/jev_questions.py, storygame/runtime/capture.py, other storygame/runtime/*.py files only if requirement 4 needs them (name each in your final message), bench/core.py (only the `sitting_*` key copy), and files under tests/ and packages/worldkeeper/tests/. If an existing test pins the exact set of turn-record keys or Jev question keys and legitimately needs the new key, update that expectation minimally and say so; never weaken any other assertion.

TESTS (write them first, watch the state test fail, then implement). Create exactly three new files:
A) {SEAT_STATE} - ONE state test file that uses ONLY APIs that exist today, so that on today's engine it FAILS ON ASSERTIONS and not on ImportError, AttributeError or fixture errors. Model its setup on tests/test_already_aboard_engine_reply.py (`build_capture_provider`, `WorldCapture` with a stub `ask` that answers by question key; answer True for the key `sits_at_thing`, and False or no answer for every other key). Use the shipped continuity-initiative package from RuntimeState.bootstrap, with Kristin in the kitchen and the chair overturned (the start state). Required tests: (i) the command "Sit down at the workstation." run through the capture layer leaves `world.parent("player") == "workstation_chair"`, `world.current_seat("player") == "workstation_chair"`, the chair axis upright, and the capture record's steps equal exactly [sw("$player set the wooden chair upright."), sw("$player sat down in the wooden chair.")] (import `sw` from tests.story_words; read tests/test_bench_item_facts.py for how it is used); (ii) after that, provider._system_prompt(opening=False) contains sw("$player.first stays sitting in the wooden chair."); (iii) "Examine the drawer." run through the capture layer afterwards still leaves her seated and the capture asks no `sits_at_thing` question for it; (iv) when the stub answers False for `sits_at_thing`, "Sit down at the workstation." leaves Kristin in the kitchen with no steps; (v) a command that names no seat ("Examine the drawer." from the start state) never asks `sits_at_thing`.
B) {SEAT_UNIT} - unit tests (new functions may be imported here): `sit_at_thing` on the shipped 1A world with stub `sits_at` callables: the workstation named -> seated in workstation_chair with steps exactly the two texts above and command == " ".join(steps) + " Sit down at the workstation."; the chair named directly ("Sit in the wooden chair.") -> seated; stub returning False -> nothing moves, steps empty, asked True; stub returning None -> issues == ["sitting question unanswered for 'workstation'"], nothing moves; a command naming no seat -> the stub is never called and asked is False; protagonist already seated (move her to the chair first) -> stub never called, no steps; the chair already upright -> only the enter_text step, no right_text step; and `sits_at_thing_payload("Sit down at the workstation.", "workstation")` returns state == {{"command": "Sit down at the workstation.", "thing": "workstation"}} and a question keyed `sits_at_thing` of type `noul` whose true/false texts are the ones in requirement 2.
C) {SEAT_WK} - worldkeeper tests on a tiny fixture schema in the style of packages/worldkeeper/tests/test_seat_positions.py (kinds with enterable supporters): `seat_to_sit_at` returns the seat itself when given a seat with room; returns the furniture's seat when given the furniture; returns the first free seat by sorted id when the furniture has two seats and the first is occupied; returns None when the only seat is occupied by another character; returns None when the sitter already sits in it; returns None for a vehicle; returns None for a hidden seat; returns None for furniture with no seat; returns None for an unknown id.
Every new test must be complete and useful, finish in under 10 s, and its name must be listed in your final message with a one-line reason. Never skip or xfail anything. Also report the measured time of the three new files.

WHEN DONE the neighbouring tests must still pass: {" ".join(SEAT_NEIGHBOURS)}. If something cannot be done without editing a file outside the allowed list, stop and say exactly why in your final message."""
)

# ---------------------------------------------------------------- task: stay

STAY_STATE = "tests/test_seated_reply_stays.py"
STAY_WK = "packages/worldkeeper/tests/test_seated_place.py"
STAY_NEIGHBOURS = [
    "tests/test_bench_item_facts.py",
    "tests/test_seating.py",
    "tests/test_boarding.py",
    "tests/test_boarding_already_seated.py",
    "tests/test_already_aboard_engine_reply.py",
    "packages/worldkeeper/tests/test_truck_seating.py",
    "packages/worldkeeper/tests/test_seat_positions.py",
]

STAY_SPEC = (
    PREAMBLE
    + f"""

YOUR TASK (change 1 of 1 in this task): when the protagonist is seated in a seat that is not in a vehicle, a narrator reply whose place for her only restates where she already is (the seat, the furniture the seat belongs to, or the area the seat is in) must not move her out of the seat.

PROBLEM, measured on 2026-12-19. Kristin seated in workstation_chair; `provider.apply_item_facts({{"Kristin": {{"place": P}}}}, player_input="Examine the drawer.")` leaves her in the chair only for P = "wooden chair"; for P = "Michelle's kitchen", "the kitchen" and "Michelle's workstation" she lands in the kitchen (stood up with no narration), and the stay-seated rule disappears from the next prompt. A real move such as P = "back hall" must still land (the engine stands her up before the narrator for commands that leave the seat, so a reply that names a different place is a real move). The truck seat (a vehicle seat) already behaves correctly and must not change (see test_reply_moving_a_seated_kristin_is_kept in tests/test_bench_item_facts.py).

REQUIRED BEHAVIOUR.
1. packages/worldkeeper/src/worldkeeper/model.py: add a public World method `restates_seated_place(self, entity_id, place_id) -> bool`, placed directly after the existing `current_seat()` method. World-state-only logic, so it lives in worldkeeper. It returns True only when the entity is seated (`current_seat(entity_id)` is a seat), the seat's anchor (`seat_anchor`) is not a vehicle, and `place_id` is one of: the seat itself, the seat's anchor (the furniture it is declared for), or `self.area(seat)`. It returns False in every other case, including an entity that is not seated, an unknown place, and any vehicle seat.
2. storygame/runtime/item_facts.py: in `_apply_move`, for the protagonist only (`entity_id == self.state.package.world.protagonist_id`), right after the existing `if entity_id == place_parent: return` check, return without moving when `world.restates_seated_place(entity_id, place_parent)` is True. Do not record an issue for this quiet no-op. Nothing else in `_apply_move` changes, and the order of checks for non-protagonists and for vehicles is unchanged.

WHERE. Edit only: packages/worldkeeper/src/worldkeeper/model.py, storygame/runtime/item_facts.py, and files under tests/ and packages/worldkeeper/tests/. If an existing test legitimately pins the old behaviour (a seated protagonist replied into the seat's own area or furniture landing there), update it minimally and say so; never weaken any other assertion.

TESTS (write them first, watch the state test fail, then implement). Create exactly two new files:
A) {STAY_STATE} - ONE state test file that uses ONLY APIs that exist today (model it on test_reply_moving_a_seated_kristin_is_kept and `_seeded_provider` in tests/test_bench_item_facts.py; seat Kristin with `provider._world().move("player", "workstation_chair")` before each reply). On today's engine it must FAIL ON ASSERTIONS. Required tests, each asserting `world_for(PACKAGE, provider.state.facts).parent("player")` and `issues == []`: (i) reply place "Michelle's kitchen" leaves her in workstation_chair; (ii) "the kitchen" leaves her in workstation_chair; (iii) "Michelle's workstation" (the furniture) leaves her in workstation_chair; (iv) "wooden chair" leaves her in workstation_chair (passes today; pins the behaviour); (v) "back hall" still moves her to back_hall; (vi) after (i), `provider._system_prompt(opening=False)` contains sw("$player.first stays sitting in the wooden chair."); (vii) not seated (she starts in the kitchen) a reply of "Michelle's workstation" still leaves her in the kitchen and a reply of "back hall" still moves her to back_hall (pins non-seated behaviour). Import `sw` from tests.story_words as the neighbouring tests do.
B) {STAY_WK} - worldkeeper tests on a tiny fixture schema in the style of packages/worldkeeper/tests/test_seat_positions.py: `restates_seated_place` is True for the seat itself, True for its declared anchor furniture (give the seat `seat_for`), True for the area holding the seat, False for a different area, False for an entity that is not seated, False for an unknown place id, False when the seat is inside a vehicle (vehicle seat, give the vehicle its own seat entity declared for it), and False for an unknown entity id.
Every new test must be complete and useful, finish in under 10 s, and its name must be listed in your final message with a one-line reason. Never skip or xfail anything. Also report the measured time of the two new files.

WHEN DONE the neighbouring tests must still pass: {" ".join(STAY_NEIGHBOURS)}. If something cannot be done without editing a file outside the allowed list, stop and say exactly why in your final message."""
)


def check(key, state_test, new_tests, neighbours, allowed_case, impl_dirs, must_grep, n_workers):
    new_list = " ".join(new_tests)
    return f"""set -eo pipefail
start=$(date +%s)
mkdir -p {WORK}/out
[ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv
git add -A
git diff --cached HEAD > {WORK}/out/{key}.patch
changed=$(git diff --cached --name-only --diff-filter=ACMR HEAD)
deleted=$(git diff --cached --name-only --diff-filter=D HEAD)
[ -z "$deleted" ] || {{ echo "files were deleted: $deleted"; exit 1; }}
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case "$f" in
    {allowed_case}|tests/*|packages/worldkeeper/tests/*) ;;
    *) echo "file not allowed: $f"; exit 1;;
  esac
done
for f in {new_list}; do
  [ -f "$f" ] || {{ echo "missing new test file $f"; exit 1; }}
done
for f in {new_list}; do
  case "$f" in tests/*) grep -q "$(basename "$f")" tests/shard_durations.json || {{ echo "$f is not listed in tests/shard_durations.json"; exit 1; }};; esac
done
for f in $changed; do
  case "$f" in tests/*.py|packages/worldkeeper/tests/*.py)
    before=$(git show HEAD:"$f" 2>/dev/null | grep -c "^ *def test_" || true)
    after=$(grep -c "^ *def test_" "$f" || true)
    [ "$after" -ge "$before" ] || {{ echo "$f lost tests: $before -> $after"; exit 1; }}
    skips=$(git diff --cached HEAD -U0 -- "$f" | grep -E '^\\+' | grep -E 'pytest\\.(mark\\.)?(skip|xfail)' || true)
    [ -z "$skips" ] || {{ echo "$f adds skip/xfail: $skips"; exit 1; }}
  ;; esac
done
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$' || true)
[ -z "$pyfiles" ] || .venv/bin/python -m ruff format --check $pyfiles
[ -z "$pyfiles" ] || .venv/bin/python -m ruff check $pyfiles
{must_grep}
# red run: the state tests must fail on assertions against the untouched engine
git diff --cached HEAD -- {impl_dirs} > {WORK}/out/{key}-impl.patch
[ -s {WORK}/out/{key}-impl.patch ] || {{ echo "no engine change was made"; exit 1; }}
git apply -R {WORK}/out/{key}-impl.patch
set +e
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 {state_test} > {WORK}/out/{key}-red.txt 2>&1
red=$?
set -e
git apply {WORK}/out/{key}-impl.patch
[ "$red" -ne 0 ] || {{ echo "the state tests PASS on the untouched engine: they prove nothing"; exit 1; }}
if grep -qE "ImportError|ModuleNotFoundError|AttributeError|NameError|SyntaxError|fixture '.*' not found" {WORK}/out/{key}-red.txt; then
  echo "the state tests fail on the untouched engine for the wrong reason (must be assertions only):"; grep -nE "ImportError|ModuleNotFoundError|AttributeError|NameError|SyntaxError|not found" {WORK}/out/{key}-red.txt | head -10; exit 1
fi
grep -q "AssertionError" {WORK}/out/{key}-red.txt || {{ echo "red run shows no AssertionError"; tail -30 {WORK}/out/{key}-red.txt; exit 1; }}
# green run
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 {new_list} --durations=5 -rs > {WORK}/out/{key}-green.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-green.txt; exit 1; }}
if grep -qE "skipped|xfailed" {WORK}/out/{key}-green.txt; then echo "a new test was skipped or xfailed"; tail -30 {WORK}/out/{key}-green.txt; exit 1; fi
slow=$(grep -E "^[0-9.]+s (call|setup|teardown)" {WORK}/out/{key}-green.txt | awk '{{ sub("s","",$1); if ($1+0 > 10) print }}' || true)
[ -z "$slow" ] || {{ echo "a new test took over 10 s:"; echo "$slow"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n {n_workers} {neighbours} -rs > {WORK}/out/{key}-neighbours.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-neighbours.txt; exit 1; }}
if grep -qE " skipped| xfailed" {WORK}/out/{key}-neighbours.txt; then echo "a neighbouring test was skipped or xfailed"; tail -30 {WORK}/out/{key}-neighbours.txt; exit 1; fi
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_regen_shard_durations.py > {WORK}/out/{key}-shard.txt 2>&1 || {{ tail -30 {WORK}/out/{key}-shard.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 900 ] || {{ echo "check took $elapsed s, budget 900 s"; exit 1; }}
echo "ok in $elapsed s"
"""


SEAT_CHECK = check(
    "seat",
    SEAT_STATE,
    [SEAT_STATE, SEAT_UNIT, SEAT_WK],
    " ".join(SEAT_NEIGHBOURS),
    "packages/worldkeeper/src/worldkeeper/model.py|storygame/runtime/*.py|bench/core.py",
    "storygame packages/worldkeeper/src bench/core.py",
    'grep -q "def seat_to_sit_at" packages/worldkeeper/src/worldkeeper/model.py || { echo "World.seat_to_sit_at not found in model.py"; exit 1; }\n'
    'grep -q "def sit_at_thing" storygame/runtime/seating.py || { echo "sit_at_thing not found in seating.py"; exit 1; }\n'
    'grep -q "sits_at_thing" storygame/runtime/jev_questions.py || { echo "sits_at_thing not found in jev_questions.py"; exit 1; }\n'
    'grep -q "sitting_steps" storygame/runtime/capture.py || { echo "sitting_steps not found in capture.py"; exit 1; }\n'
    '[ -z "$(git diff --cached --name-only HEAD -- data docs)" ] || { echo "data/ and docs/ must not change"; exit 1; }',
    8,
)
STAY_CHECK = check(
    "stay",
    STAY_STATE,
    [STAY_STATE, STAY_WK],
    " ".join(STAY_NEIGHBOURS),
    "packages/worldkeeper/src/worldkeeper/model.py|storygame/runtime/item_facts.py",
    "storygame packages/worldkeeper/src",
    'grep -q "def restates_seated_place" packages/worldkeeper/src/worldkeeper/model.py || { echo "World.restates_seated_place not found in model.py"; exit 1; }\n'
    'grep -q "restates_seated_place" storygame/runtime/item_facts.py || { echo "item_facts.py does not use restates_seated_place"; exit 1; }\n'
    '[ -z "$(git diff --cached --name-only HEAD -- data docs)" ] || { echo "data/ and docs/ must not change"; exit 1; }',
    8,
)

manifest = {
    "run_name": "sit-at-and-stay-seated",
    "workdir": WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "seat",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 1200,
            "spec": SEAT_SPEC,
            "check": SEAT_CHECK,
            "expect_files": [f"{WORK}/out/seat.patch"],
            "verified": "State test fails on assertions on the untouched engine and passes with the change; worldkeeper, unit and neighbour tests pass; only allowed files changed; ruff clean.",
        },
        {
            "key": "stay",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 1200,
            "spec": STAY_SPEC,
            "check": STAY_CHECK,
            "expect_files": [f"{WORK}/out/stay.patch"],
            "verified": "State test fails on assertions on the untouched engine and passes with the change; worldkeeper and neighbour tests pass; only allowed files changed; ruff clean.",
        },
    ],
}
Path(__file__).with_name("sit-at-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
