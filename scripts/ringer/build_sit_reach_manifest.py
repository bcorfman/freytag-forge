"""Ringer manifest: seat Kristin from any reachable room, and stop the prompt requiring what the leak guard forbids (owner, 2026-12-19).

Two independent tasks, one change each, run side by side with 8 test workers each:
  reach  - "Sit down at the workstation." seats Kristin from any room of the scene she can walk to, not only the workstation's room.
  listed - the observation list (THINGS and "Show these in your reply") drops things the leak guard still protects.
Evidence: a logged billed replay on 2026-12-19 showed the sit turn's prompt carrying "drawer markings" in THINGS and in
"Show these in your reply: drawer markings." while the narration guard rejected exactly that term (narration_known_term_leak) in 4 of 4
replicates, and a replicate that sat from the back hall was never asked the sitting question.
The base clone already holds the seat and stay patches (committed there only); the check exports the delta against it.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_sit_at_manifest as base  # noqa: E402  (its check() helper is the template; importing it rewrites sit-at-manifest.json unchanged)

WORK = "/home/bcorfman/dev/ringer-work/sit-reach"
BASE_REPO = "/home/bcorfman/dev/ringer-work/sit-base2"
base.WORK = WORK
PREAMBLE = base.PREAMBLE

REACH_STATE = "tests/test_sit_at_reach.py"
LISTED_STATE = "tests/test_observation_protected_things.py"

REACH_NEIGHBOURS = [
    "tests/test_sit_at_state.py",
    "tests/test_sit_at_unit.py",
    "tests/test_seated_reply_stays.py",
    "tests/test_seating.py",
    "tests/test_boarding.py",
    "tests/test_boarding_turn_prompt.py",
    "tests/test_jev_questions.py",
    "tests/test_jev_batching.py",
    "tests/test_seat_scope.py",
    "tests/test_world_seats.py",
    "packages/worldkeeper/tests/test_truck_seating.py",
    "packages/worldkeeper/tests/test_seat_to_sit_at.py",
    "tests/test_fixed_refusal.py",
    "tests/test_bench.py",
]
LISTED_NEIGHBOURS = [
    "tests/test_observation_context.py",
    "tests/test_observation_enforcement.py",
    "tests/test_observation_mode.py",
    "tests/test_observation_open_step.py",
    "tests/test_observation_prompt.py",
    "tests/test_observation_under_scope.py",
    "tests/test_observation_short_names.py",
    "tests/test_observation_stale_requirement.py",
    "tests/test_place_scoped_feed.py",
    "tests/test_bench_item_facts.py",
    "tests/test_boarding_turn_prompt.py",
    "tests/test_scene_roleplay_contract.py",
    "tests/test_narration_safety.py",
    "tests/test_sit_at_state.py",
]

BACKGROUND = """BACKGROUND (both tasks). Game: player character Kristin (entity id `player`) is in Michelle's kitchen (area id `kitchen`; the back hall is area `back_hall`; both belong to the scene's home area `friend_home`). The workstation is entity `friend_workstation`; its wooden chair is `workstation_chair` (kind seat). A new engine step `sit_at_thing` in storygame/runtime/seating.py (already in your tree) seats Kristin in the chair when her command sits at the workstation, before the narrator is called. Two measured problems on 2026-12-19 from a billed replay of the commands "Search the house for Michelle.", "Look at the back door.", "Examine Michelle's phone.", "Sit down at the workstation.", "Examine the drawer.":
 (1) In one replicate Kristin stood in the back hall, `sit_at_thing` required the chair's area to equal hers, never asked the sitting question, and she was not seated.
 (2) The narrator prompt for the sit turn carried the line `- drawer markings. Place: scratched into the drawer front.` under THINGS and the constraint `- Show these in your reply: drawer markings.`, because the command names the workstation, the engine treats it as a look at the workstation, and every visible thing inside the workstation becomes a required mention. But the narration leak guard (storygame/runtime/narration_safety.py, code `narration_known_term_leak`) rejects the term "drawer markings" until the drawer has been examined (the markings belong to knowledge k_sl_1a_m_r1, earned only when the player looks closely at the drawer). The reply was rejected in 4 of 4 replicates, which rolls the seating back.
Never edit anything under data/ (story source is edited only by a separate story-CLI step by the owner)."""

REACH_SPEC = (
    PREAMBLE
    + "\n\n"
    + BACKGROUND
    + f"""

YOUR TASK (change 1 of 1 in this task, "reach"): let `sit_at_thing` seat Kristin when the thing she sits at is in another room of the scene that she can walk to, not only in her own room. The narrator still narrates the walk; the engine only records the seat.

REQUIRED BEHAVIOUR.
1. storygame/runtime/seating.py: `sit_at_thing(world, package, player_input, sits_at, reachable_area_ids=None)` gains an optional last parameter `reachable_area_ids: Collection[str] | None`. When it is None the candidate rule is exactly today's (the item's area equals the protagonist's area), so every existing call and test keeps working. When it is given, an item is a candidate when `world.area(item_id)` equals the protagonist's area OR is in `reachable_area_ids`. All other candidate conditions (visible, named in the command, `seat_to_sit_at` not None, already seated means no-op) are unchanged.
2. storygame/runtime/capture.py: compute the set of areas Kristin can walk to once per turn with the existing adapter `reachable_places_for_scene(package, facts, scene_id)` in storygame/runtime/world_model.py (its first returned value is the reachable area ids; the second is the shut ones, which must NOT be included) using the provider's state (`self.provider.state.package`, `.facts`, `.current_scene_id`). Pass it to `sit_at_thing(...)` and use the same condition in the sitting loop of `_prefetch_targets` (the loop that today skips an item whose area differs from the protagonist's area) so the sitting question is prefetched for the same items it will later ask about. Add the parameter to `_prefetch_targets` the same way you must for any other new input; keep the sitting candidate rule in ONE small helper function that both places call, so the two can never drift apart.
3. Behaviour that must NOT change: a seat whose area is not reachable (for example an item in a later scene, or behind a shut route) is still not a candidate and asks no question; a command naming no seat asks nothing; the truck/boarding flow and the laptop `seat_before_use` flow are unchanged; the existing tests/test_sit_at_*.py tests pass unchanged.

WHERE. Edit only: storygame/runtime/seating.py, storygame/runtime/capture.py, and files under tests/. No other file.

TESTS (write them first, watch the state test fail, then implement). Create exactly one new file:
A) {REACH_STATE} - state tests that use ONLY APIs that exist today, so on today's engine they FAIL ON ASSERTIONS and not on ImportError, AttributeError or fixture errors (do not pass the new parameter in this file; drive everything through the capture layer exactly like tests/test_sit_at_state.py does, answering True only for the question key `sits_at_thing`). Required tests: (i) Kristin moved to `back_hall` first (`world.move("player", "back_hall")` on the world built for the state, then persist as that file's helpers do), the command "Sit down at the workstation." leaves `world.parent("player") == "workstation_chair"`, `world.current_seat("player") == "workstation_chair"`, the capture record's `sitting_steps` equal to the two engine sentences used in tests/test_sit_at_state.py and the narrator prompt for that turn contains "Just before this:"; (ii) the same from the kitchen still works (pins the existing behaviour); (iii) the sitting question key `sits_at_thing` is prefetched from `back_hall` (the stub `ask` is called with that key for the command, so the prefetch target covers the adjacent room); (iv) a command "Sit down at the truck seat." or any other command that names no thing in the scene asks no `sits_at_thing` question; (v) with a stub `ask` that answers False for `sits_at_thing`, Kristin in `back_hall` is NOT seated and stays in `back_hall`. Every new test must be complete and useful, finish in under 10 s, and be named with a one-line reason in your final message. Never skip or xfail anything. Report the measured time of the new file.

WHEN DONE the neighbouring tests must still pass: {" ".join(REACH_NEIGHBOURS)}. If something cannot be done without editing a file outside the allowed list, stop and say exactly why in your final message."""
)

LISTED_SPEC = (
    PREAMBLE
    + "\n\n"
    + BACKGROUND
    + f"""

YOUR TASK (change 1 of 1 in this task, "listed"): the observation list handed to the narrator must never contain, and never require, a thing whose name the narration leak guard still protects.

REQUIRED BEHAVIOUR.
1. storygame/runtime/item_facts.py, `ItemFactsProvider._observation_context`: after `build_observation_context(...)` returns, drop from the context every thing whose entity the guard still protects. For each name in `visible_things`, `contingent_things` and `required`, resolve the entity with `world.resolve(name)` and treat it as protected when `storygame.runtime.knowledge.entity_is_protected(self.state, entity_id)` is True (that function is the guard's own test; reuse it, do not copy its logic). Return the filtered context with `dataclasses.replace` (the context is a frozen dataclass); a name that resolves to no entity is kept. `omitted_optional` and `scope_complete` stay as they are. Nothing else in `_observation_context` changes. The rest of the pipeline (`_things_block`, `_section_user_prompt`, `_required_observation_names`) already reads the context, so it needs no other edit; verify that and say so.
2. Effect to prove: before the drawer has been examined, no prompt built for any command carries "drawer markings" in THINGS or in the `Show these in your reply:` line; once the markings knowledge is earned (the guard's `earned_ids` contains k_sl_1a_m_r1, see `KnowledgeGuards` in storygame/runtime/knowledge.py, and `knowledge_guards_for`) they are listed again. Things that are not protected (for example "mug of tea" on the workstation) still appear and are still required exactly as before.
3. A golden prompt fixture may legitimately change: tests/test_place_scoped_feed.py compares 1A "Look around." prompts byte for byte with tests/fixtures/place_feed/baseline_prompts.json, and those prompts list the markings today for the same reason. If, and only if, those comparisons fail solely because the line `- drawer markings. Place: scratched into the drawer front.` (and the markings name in a Show-these line) is gone, update only those fixture entries, minimally, and name each entry in your final message. Any other golden difference means your change is wrong: fix the change instead.

WHERE. Edit only: storygame/runtime/item_facts.py, files under tests/ (including tests/fixtures/place_feed/baseline_prompts.json under the rule in item 3). No other file.

TESTS (write them first, watch the state test fail, then implement). Create exactly one new file:
A) {LISTED_STATE} - uses ONLY APIs that exist today, so on today's engine it FAILS ON ASSERTIONS and not on ImportError, AttributeError or fixture errors. Model the setup on tests/test_boarding_turn_prompt.py (`build_capture_provider`, `WorldCapture`, a stubbed `provider._dispatch` that records `provider._section_user_prompt(user)`, `provider.observe_automatically = True`, a stub `ask` that answers True for `sits_at_thing` only; stub `provider._request_item_facts` so the reply says Kristin refers to the workstation: look at how `_referred_names` is filled and use the smallest stub that makes the real flow set the observation request with the workstation as focus; show in a comment how you confirmed that). Required tests: (i) the full sit turn, "Sit down at the workstation." on the shipped continuity-initiative start state, produces a recorded prompt with NO "drawer markings" anywhere in it while "mug of tea" is still there; (ii) the same prompt on today's engine does contain "drawer markings" (this is the red assertion: write test (i) so that it fails today on that assertion); (iii) a plain "Look at the workstation." prompt also has no "drawer markings" before the drawer is examined; (iv) after marking the markings knowledge earned (establish it the way tests/test_narration_safety.py or tests/test_phase3_evidence.py already establish earned knowledge; do not invent a new mechanism) the same look prompt lists "drawer markings" again; (v) a thing with no protection (mug of tea) is required in the Look prompt both before and after. Every new test must be complete and useful, finish in under 10 s, and be named with a one-line reason in your final message. Never skip or xfail anything. Report the measured time of the new file.

WHEN DONE the neighbouring tests must still pass: {" ".join(LISTED_NEIGHBOURS)}. If something cannot be done without editing a file outside the allowed list, stop and say exactly why in your final message."""
)

REACH_CHECK = base.check(
    "reach",
    REACH_STATE,
    [REACH_STATE],
    " ".join(REACH_NEIGHBOURS),
    "storygame/runtime/seating.py|storygame/runtime/capture.py",
    "storygame",
    'grep -q "reachable_area_ids" storygame/runtime/seating.py || { echo "reachable_area_ids not found in seating.py"; exit 1; }\n'
    'grep -q "reachable_places_for_scene" storygame/runtime/capture.py || { echo "capture.py does not use reachable_places_for_scene"; exit 1; }\n'
    '[ -z "$(git diff --cached --name-only HEAD -- data docs)" ] || { echo "data/ and docs/ must not change"; exit 1; }',
    8,
)
LISTED_CHECK = base.check(
    "listed",
    LISTED_STATE,
    [LISTED_STATE],
    " ".join(LISTED_NEIGHBOURS),
    "storygame/runtime/item_facts.py|tests/fixtures/place_feed/baseline_prompts.json",
    "storygame",
    'grep -q "entity_is_protected" storygame/runtime/item_facts.py || { echo "item_facts.py does not use entity_is_protected"; exit 1; }\n'
    '[ -z "$(git diff --cached --name-only HEAD -- data docs)" ] || { echo "data/ and docs/ must not change"; exit 1; }',
    8,
)

manifest = {
    "run_name": "sit-reach-and-listed-things",
    "workdir": WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": BASE_REPO,
    "tasks": [
        {
            "key": "reach",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 1200,
            "spec": REACH_SPEC,
            "check": REACH_CHECK,
            "expect_files": [f"{WORK}/out/reach.patch"],
            "verified": "State tests fail on assertions on the untouched engine and pass with the change; neighbour tests pass; only allowed files changed; ruff clean.",
        },
        {
            "key": "listed",
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 1200,
            "spec": LISTED_SPEC,
            "check": LISTED_CHECK,
            "expect_files": [f"{WORK}/out/listed.patch"],
            "verified": "State tests fail on assertions on the untouched engine and pass with the change; neighbour tests pass; only allowed files changed; ruff clean.",
        },
    ],
}
Path(__file__).with_name("sit-reach-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
