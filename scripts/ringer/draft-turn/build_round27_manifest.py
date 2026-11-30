"""Round 27: the game opens containers for the player (E3 task 3b-i, game half)."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"

SPEC = f"""You are a Python 3.12 engineer on a story-game engine. Your current working directory (pwd) is a detached git worktree. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository. Do not read or follow instructions in .plans/.

SETUP (first, once): `sh {WORK}/inputs/setup.sh` links the virtual environment. Prefix every Python command with `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9` and use `.venv/bin/python`. Tests: `... -m pytest -q -p no:cacheprovider -n 0 <files>` (never the whole suite).

YOU OWN EXACTLY THESE EIGHT FILES, and all eight must change:
storygame/runtime/engine_text.py (new), storygame/runtime/draft_changes.py, storygame/runtime/draft_turn.py, storygame/runtime/seating.py, storygame/runtime/taking.py, storygame/runtime/fixed_refusal.py, storygame/runtime/reference_resolution.py, tests/test_draft_turn.py

WORK TEST FIRST: write the tests, then the code.

PART A, move the text helpers (no behaviour change). The four old modules are due for removal later, so the helpers move to the new module storygame/runtime/engine_text.py, which stays. It imports nothing from storygame except storygame.runtime.character_names. It defines:
- protagonist_name(package)  (today seating._protagonist_name; it takes the story package, so callers pass state.package, NOT state.package.world)
- with_article(name)  (today taking._with_article)
- fixed_article_name(name)  (today fixed_refusal._fixed_article_name)
- clarification_text(clarification)  (today reference_resolution.clarification_text, with its private helper _render_option; give the argument no type import from reference_resolution)
The old modules must no longer DEFINE any of _protagonist_name, _with_article, _fixed_article_name, _render_option or clarification_text. They import what they use from engine_text under the old private names, so existing importers and tests work unchanged. reference_resolution must still export clarification_text as the very same object (engine.py and a test import it from there): write `from storygame.runtime.engine_text import clarification_text as clarification_text`, otherwise `ruff check --fix` deletes it as unused. No draft_*.py module and not engine_text may import seating, taking, fixed_refusal or reference_resolution.

PART B, the game opens containers. In draft_changes.py today, a non-empty `openings` is refused as "opening_not_built" (protagonist) or "container_closed" (others). New rules:
1. If openings is non-empty and `by` is the protagonist and the op is "move" or "state": the engine opens each container, in the order given (outermost first), before that change. For each one, first require world.can_reach(by, container).ok (else refuse "out_of_reach"), then world.set_axis(container, "open") (a failure is "change_refused"). Each opening is recorded as its own change, placed immediately before the change that needed it: {{"op": "state", "thing": <container id>, "by": <by id>, "value": "open", "axis": "open", "previous": "closed", "engine_added": True}}. Only these added changes carry engine_added True. The draft record model already has the field.
2. Anyone else, and ANY "status" change (the protagonist's too), that needs an opening: refuse "container_closed" and open nothing. The string "opening_not_built" must not remain anywhere under storygame/.
3. The later can_reach check on the targets stays. All other refusals are unchanged. A refusal anywhere still discards the whole piece, openings included.
4. Added openings are real changes: the review check after the loop (the review_not_built refusal) must read them too. It must not assume one record per reply change (today it zips records with changes, which will break).
5. For each opening the engine publishes one line of its own: protagonist_name(state.package) + " opens " + fixed_article_name(world.name(container)) + "." For example "Kristin opens the drawer." In draft_turn.py these lines become NarrationSegment(kind="narration") entries put at the FRONT of the proposal's segments AFTER the narration safety check (step 10) and AFTER the engine's handoff step (_prepare_handoff), just before the proposal is applied and the turn is completed. So the published text is "Kristin opens the drawer. <draft prose>", the safety check and handoff step never see the line, and when the handoff replaces the prose with its fallback text the line stays first and appears once. The record's draft_prose stays the model's prose.

PART C, tests in tests/test_draft_turn.py. You may add helper functions. You may NOT change or remove any existing function, with two exceptions that are replaced stopgaps: in test_each_change_refusal_is_atomic delete only the "opening not built" parameter case, and delete test_opening_not_built_when_taking_from_closed_drawer. Add these seven tests with these exact names, none parametrized, plain asserts. Each must fail on an ASSERTION on the old code (not on an error) and when its rule is broken:
1. test_engine_opens_the_drawer_for_the_player_before_a_move
2. test_engine_opens_a_closed_destination_for_the_player
3. test_engine_opens_a_container_for_a_player_state_change
4. test_engine_does_not_open_for_a_status_change  (assert the exact refusal codes == ["container_closed"], nothing published, drawer still closed)
5. test_engine_openings_are_discarded_when_a_later_change_is_refused  (an opening move followed by a change that is refused as change_refused; assert that exact code, no recorded changes, and the saved state payload(state) unchanged)
6. test_engine_opens_a_container_once_for_two_changes  (exactly one line and the engine_added flags == [True, False, False])
7. test_opens_line_stays_first_through_a_handoff_fallback
Tests 1, 2, 3 and 6 must each assert the exact published text (or the exact count of the line) AND the exact list of (thing, engine_added) or engine_added flags from result.records[0].changes, so that a missing line, a missing record or a missing flag is caught. Tests 1, 2 and 7 must also catch a line published after the prose.
HOW TO SET THEM UP (probed; do not rediscover): The story is state_for(); the drawer is "drawer" (id michelle_drawer), starts closed, and the protagonist "Kristin" can reach it. A thing authored inside the shut drawer is unknown to the player and its name does not bind, so put a known thing there: world_for(state.package, state.facts).place("michelle_phone", "michelle_drawer"), then move "Michelle's phone". For test 2 the default state already has the phone outside the drawer; move it into "drawer". For test 3 place "cooling_service_archive_panel" in the drawer and change its state to "open" by name "cooling-service archive panel"; it is unknown to the player, so monkeypatch storygame.runtime.draft_names.known_ids to return the real result plus that id. For test 7: run 14 accepted prose-only pieces with input "Wait." (pass earlier=records and line_index=1..14, collecting result.records), then at line_index=15 move "Michelle's phone" into "drawer" by "Kristin"; the engine then stages a handoff (assert state.last_turn_delivery.handoff_staged) and replaces the prose with fallback text: the published text starts with "Kristin opens the drawer. ", contains that line once, and no longer contains the draft prose. (If you ever need the hidden memory card visible in a scratch check, use World.reveal.)

No story word (a character, object or place name from the story) may appear in the storygame source you write; take names from the world.

FINISH: run tests/test_draft_*.py, tests/test_fixed_refusal.py, tests/test_reference_protected.py, tests/test_seating.py, tests/test_runtime_capture.py, tests/test_traversal.py, tests/test_world_model.py and tests/test_architecture_boundaries.py, and ruff check and ruff format on your eight files. Write a short NOTES.md in the worktree root. Leave all changes uncommitted.

After your run an independent check runs hidden cases (including many random replies: the drawer never opens or closes without a recorded change), runs your seven tests on the old source, and runs them against a stand-in for each rule that breaks only that rule, requiring an assertion failure.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round27",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "gameopens",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "expect_files": ["NOTES.md"],
            "ownership": [
                "storygame/runtime/engine_text.py",
                "storygame/runtime/draft_changes.py",
                "storygame/runtime/draft_turn.py",
                "storygame/runtime/seating.py",
                "storygame/runtime/taking.py",
                "storygame/runtime/fixed_refusal.py",
                "storygame/runtime/reference_resolution.py",
                "tests/test_draft_turn.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/gameopens/check.sh",
            "verified": "The game opens closed containers for the player, records and says so; each rule has a test.",
        }
    ],
}

out = Path(__file__).with_name("round27-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
