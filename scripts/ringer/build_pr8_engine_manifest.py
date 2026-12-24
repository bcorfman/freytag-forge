"""Ringer manifest: PR8 engine fixes (unclaimed finds keep custody; absent named people are stated)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-middle"
WORK = "/home/bcorfman/dev/ringer-work/pr8-engine"

COMMON = """Your current working directory IS a git worktree of the freytag-forge repository. Edit files here directly and only here. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never use repository indexing (codebase-memory-mcp is off); Serena read tools are fine, Serena write and onboarding tools are not used. FIRST run: [ -e .venv ] || ln -s "$(cd "$(git rev-parse --git-common-dir)/.." && pwd)/.venv" .venv   (shared virtualenv only; do not edit it). Run tests as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python -m pytest -q -p no:cacheprovider -n 8 <files>`. Leave changes uncommitted; the check exports the diff. Before finishing run `.venv/bin/python -m ruff check --fix` and `.venv/bin/python -m ruff format` on the changed .py files only. Do not edit anything under data/, docs/, scripts/, packages/ or .plans/. Do not edit the red test files named below; they define the behaviour."""

S1 = COMMON + '\nWork in your current directory. Do not index the repo. Run ruff format and ruff check on the .py files you touch before finishing.\n\n## Problem\nWhen a reply asks for no discovery, it can still hand a thing to a person even though a listed find owns that thing\'s move (its establishes -> fact_effects move). The engine accepts the handoff. A later find then applies its on_assert move and teleports the thing out of the new holder\'s hands.\nLive case, 2C: the model swaps the cases with Brandon and asks for no discovery. "Hand my data case to Rebecca." then grants k_sl_2c_d_r4, which moves evidence_case from Brandon straight to Rebecca. Both cases end up with Rebecca.\n\n## Change (storygame/runtime/draft_judge.py, judge_draft, after _build_context and before the review/commit branch)\n- owned = for every offered handle in prepared.request.handles other than the reply\'s claimed handle: the non-character, non-group `effect.move` ids of its establishes facts. Then remove the claimed find\'s own owned moves. Reuse the logic of `_discovery_owned_moves` by passing in a claim id; do not copy it.\n- Refuse each change in context.change_result.records where op == "place", thing in owned, and `to` is a character or group (a custody transfer to a person). Place changes to places, supporters or containers stay allowed.\n- If any change is refused, return finish_refusal(context.base, stop="piece_failure", refusals=[refusal(12, "find_owns_custody", fields, term=<handles>)], raw_replies=[context.raw], parsed=context.parsed, prose=context.reply.prose, model_calls=context.draft_calls, usable=True). Here <handles> is " or ".join of the sorted offered handles that own the refused things.\n- storygame/runtime/draft_repair.py: add `_REASONS["find_owns_custody"] = "Only a listed discovery can hand that to someone. Leave it where it is."` In the problems loop, when code == "find_owns_custody" and refusal.get("term") is set, use: f"Only a listed discovery can hand that to someone. If the command does what {term} asks, put {term} in the discovery field. If not, leave it where it is."\n- Do not change E4 (_commit_without_discovery_context) or PR7 (_find_covers_reply).\n\n## Red tests: new file tests/test_find_owns_custody.py (add a tests/shard_durations.json entry)\nSetup: scene_engine(PACKAGE, "2C", true_facts=("theorist_identified",), turn_index=1); engine._activate_pacing(). Command: "Swap my data case with Brandon\'s matching case."\nSWAP = [{"op":"place","thing":"Steel data case","to":"Brandon","by":"Kristin"},{"op":"place","thing":"empty twin","to":"Kristin","by":"Kristin"}]\n1. test_unclaimed_find_refuses_custody_transfer: the first reply has no discovery and changes SWAP. The repair reply is the same with discovery "o:k_sl_2c_d_r5", followed by review OK. Assert:\n   - result.records[0].refusals has code "find_owns_custody" with fields ["changes.0","changes.1"];\n   - the published text contains "Brandon slides the empty twin from his strap";\n   - evidence_case\'s parent is "player" and decoy_case\'s parent is "executive";\n   - case_swapped is asserted.\n2. test_custody_repair_names_the_handle: same script. The repair request payload text contains the handle that request.handles maps to k_sl_2c_d_r5.\n3. test_custody_repair_without_claim_keeps_world: the repair reply has no discovery and no changes. Assert evidence_case\'s parent is "player" and decoy_case\'s parent is "theorist".\n4. test_claimed_find_may_move_its_own_things (twin): the first reply has discovery "o:k_sl_2c_d_r5" and the change empty twin -> Rebecca, followed by review OK. Assert no find_owns_custody refusal and decoy_case\'s parent is "executive".\n5. test_setting_owned_thing_down_is_allowed (twin): no discovery; the change is Steel data case -> "command levels" (the player\'s area). Assert no find_owns_custody refusal.\nEach test must fail on the current tree on its assertions, not on fixtures (verify the red run). Time each new test; report any over 10 s.\n\n## Check\n- pytest -q -p no:cacheprovider -n 0 tests/test_find_owns_custody.py\n- pytest -q -p no:cacheprovider -n 8 tests/test_authored_find_replaces_retelling.py tests/test_2c_choice_coherence.py tests/test_2c_paths_repro.py tests/test_2c_probe_fixes.py tests/test_middle_act_heist.py tests/test_draft_finale_evidence.py\nBudget: 120 s. One gate per line.\n\n\n\nYou may edit ONLY: storygame/runtime/draft_judge.py, storygame/runtime/draft_repair.py, and existing tests under tests/ that pin the old behaviour (say in your final message why each was changed; any old test you cannot justify: stop and report it). The red test file tests/test_find_owns_custody.py is already written: do NOT edit it; it must pass at the end. Do not run the whole suite.'
S2 = COMMON + '\n## Problem\n1A turn 3, "Question the officer.": the officer has not arrived yet. He has no parent, so he is not in the request. The only person anywhere in the request is "Walt" (outside). The model merges the two: "question the officer, Walt." The same happens after patrol_departed, when the officer sits in patrol_staging.\n\n## Change (storygame/runtime/draft_request.py, _build_draft_payload, where standing_facts is built)\n- people = character and group ids, minus the protagonist. named_here = people in world.named_in(command or narrow_on, shown, extra_names, replaced_names). absent = world.named_in(same text, people - shown).\n- If absent is non-empty and named_here is empty, append one standing_facts line per absent id: f"{Name} is not here.", where Name is display_name(state.package, state.facts, world, id) with its first letter capitalized. It respects named_by, so "the officer" appears, never the surname. Drop any line where contains_blocked(line, blocked) is not None.\n- No new instruction line, and no change to the no-model people-elsewhere answer.\n\n## Red tests: add to tests/test_draft_request.py, or a new file with a shard_durations entry\n1. test_absent_named_person_is_stated: 1A turn_index=2, "Question the officer.". Payload standing_facts contains "The officer is not here." The payload JSON does not contain the officer\'s surname (read it from the catalog, not a literal).\n2. test_departed_person_is_stated: 1A true_facts=("patrol_departed",). Same line.\n3. twin test_present_person_not_stated: 1A true_facts=("patrol_in_house",). No "is not here." line.\n4. twin test_absent_person_beside_present_target_not_stated: 2C true_facts=("theorist_identified",), "Ask Rebecca where Michelle is.". No "is not here." line.\n5. twin test_reachable_person_keeps_located_answer: 1A turn_index=2, "Talk to Walt.". The model is not called, and the people-elsewhere line is published.\nRegenerate any baseline prompt fixture only if a test proves it changed (prototype: 1072 request tests passed unchanged).\n\n## Check\n- pytest -q -p no:cacheprovider -n 0 <new tests>\n- pytest -q -p no:cacheprovider -n 8 tests/test_draft_request.py tests/test_draft_turn.py\nBudget: 120 s.\n\n\nYou may edit ONLY: storygame/runtime/draft_request.py and existing tests under tests/ that pin the old behaviour (say in your final message why each was changed; any old test you cannot justify: stop and report it). The red test file tests/test_absent_person_is_stated.py is already written: do NOT edit it; it must pass at the end. Do not run the whole suite.'
R1 = "tests/test_authored_find_replaces_retelling.py tests/test_2c_choice_coherence.py tests/test_2c_paths_repro.py tests/test_2c_probe_fixes.py tests/test_middle_act_heist.py tests/test_draft_finale_evidence.py tests/test_forced_find_drops_a_denying_lead.py tests/test_refused_find_keeps_its_moves.py tests/test_find_owns_custody.py"
R2 = "tests/test_draft_request.py tests/test_draft_turn.py tests/test_absent_person_is_stated.py"


def check(key: str, allowed_src: str, new: str, reg: str, budget: int) -> str:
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
    {allowed_src}) ;;
    tests/{new.split('/')[-1]}) echo "red test file must not be edited: $f"; exit 1;;
    tests/*.py) ;;
    *) echo "file not allowed: $f"; exit 1;;
  esac
done
git diff --cached HEAD --stat -- {new} | grep . && {{ echo "red tests were edited"; exit 1; }}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
pyfiles=$(git diff --cached --name-only --diff-filter=ACMR HEAD | grep '\\.py$')
.venv/bin/python -m ruff format --check $pyfiles
.venv/bin/python -m ruff check $pyfiles
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {new} > {WORK}/out/{key}-new.txt 2>&1 || {{ tail -60 {WORK}/out/{key}-new.txt; exit 1; }}
grep -i "skipped" {WORK}/out/{key}-new.txt && {{ echo "a new test was skipped"; exit 1; }}
.venv/bin/python -m pytest -q -p no:cacheprovider -n 8 --tb=short -rs {reg} > {WORK}/out/{key}-reg.txt 2>&1 || {{ tail -80 {WORK}/out/{key}-reg.txt; exit 1; }}
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le {budget} ] || {{ echo "check took $elapsed s, budget {budget} s"; exit 1; }}
echo "ok in $elapsed s"
"""


def task(key: str, spec: str, allowed_src: str, new: str, reg: str, budget: int) -> dict:
    return {
        "key": key,
        "task_type": "code-fix",
        "engine": "codex",
        "model": "gpt-5.6-luna",
        "engine_args": ["-c", "model_reasoning_effort=high"],
        "max_attempts": 2,
        "timeout_s": 2400,
        "check_timeout_s": 1200,
        "spec": spec,
        "check": check(key, allowed_src, new, reg, budget),
        "expect_files": [f"{WORK}/out/{key}.patch"],
        "verified": "Red tests pass, regression files pass, only allowed files changed, ruff clean.",
    }


manifest = {
    "run_name": "pr8-engine",
    "workdir": WORK,
    "max_parallel": 2,
    "worktrees": True,
    "repo": REPO,
    "tasks": [
        task("c1-unclaimed-find-keeps-custody", S1, "storygame/runtime/draft_judge.py|storygame/runtime/draft_repair.py", "tests/test_find_owns_custody.py", R1, 900),
        task("c2-absent-person-is-stated", S2, "storygame/runtime/draft_request.py", "tests/test_absent_person_is_stated.py", R2, 900),
    ],
}
Path(__file__).with_name("pr8-engine-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
