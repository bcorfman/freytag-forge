from common import *

# Owner, 2026-12-16: heading to the truck must end in the driver's seat (real replies report a walk "outside the house").
SPEC = PREAMBLE + r'''TASK TRUCK-BOARD. Small and quick: a few lines in storygame/runtime/draft_judge.py and its test. Reproduce first: .venv/bin/python .plans/new-game-plan/truck-board-repro.py.
_automatic_boarding_change returns None when the reply already lists a place change for the player, so a reply that moves her "outside the house" (the real narrator often does) leaves her standing beside the truck. It also returns None when she is already in the vehicle's area. And _command_vehicle matches single words of a name, so "Go to Kristin's old apartment" or "the front seat of the bus" would seat her in her truck.
Fix: when the command goes to her own vehicle and she is not aboard, the game adds the boarding move whether the reply lists no move, or a move of her to an area, and whether or not she already stands in the vehicle's area. Leave the reply's own change alone when it already puts her in that vehicle or one of its seats. Match only whole names of the vehicle or its seats (the names list already holds "truck" and "driver's seat"), never a single word of a longer name. Keep the reachability and shut-route checks.
Add test_a_reported_walk_outside_still_seats_her and test_part_of_the_vehicles_name_does_not_seat_her to tests/test_draft_vehicle_seat.py. Edit only storygame/runtime/draft_judge.py and tests/. Do not run the whole suite or the mutation gate.
'''
CHECK = r'''set -eu
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
.venv/bin/ruff check .
$PY .plans/new-game-plan/truck-board-repro.py > /tmp/board.log 2>&1 || { grep '^FAIL' /tmp/board.log | cut -c1-200; exit 1; }
$PY .plans/new-game-plan/truck-sure-repro.py > /tmp/board-sure.log 2>&1 || { grep '^FAIL' /tmp/board-sure.log | cut -c1-200; exit 1; }
$PY .plans/new-game-plan/truck-flow-repro.py > /tmp/board-flow.log 2>&1 || { grep -v '^ ' /tmp/board-flow.log | tail -12; exit 1; }
grep -q 'def test_a_reported_walk_outside_still_seats_her' tests/test_draft_vehicle_seat.py
grep -q 'def test_part_of_the_vehicles_name_does_not_seat_her' tests/test_draft_vehicle_seat.py
timeout 500 $PY -m pytest -q -p no:cacheprovider -n 6 tests/test_draft_vehicle_seat.py tests/test_draft_missing_move.py tests/test_boarding.py tests/test_boarding_already_seated.py tests/test_boarding_engine_text.py tests/test_1a_kitchen_start.py tests/test_bench.py > /tmp/board-t.log 2>&1 || { tail -30 /tmp/board-t.log; exit 1; }
tail -2 /tmp/board-t.log
rm .venv
git add -A
git diff --cached > /home/bcorfman/dev/ringer-work/truck-board/truck-board.patch
extra=$(git diff --cached --name-only | grep -v -E '^tests/|^storygame/runtime/draft_judge\.py$' || true)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
'''
m = {"run_name": "m-fixes-truck-board", "repo": REPO, "workdir": "/home/bcorfman/dev/ringer-work/truck-board", "max_parallel": 1, "worktrees": True,
     "tasks": [{"key": "truck-board", "engine": "codex", "model": "gpt-5.6-luna", "engine_args": ["-c", "model_reasoning_effort=medium"],
                "task_type": "code-fix", "max_attempts": 2, "timeout_s": 900, "check_timeout_s": 700,
                "verified": "Heading to the truck ends in the driver's seat whatever move the reply reports", "spec": SPEC, "check": CHECK}]}
json.dump(m, open(f"{REPO}/scripts/ringer/mfix-truck-board-manifest.json", "w"), indent=2)
