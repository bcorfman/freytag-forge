"""Ringer manifest: update tests and bench code for the 1C numbers-beat rewrite (owner approved, 2026-12-09)."""

import json
from pathlib import Path

REPO = "/home/bcorfman/dev/freytag-forge"
WORK = "/home/bcorfman/dev/ringer-work/t5-tests"
CLI = ".venv/bin/python -m storygame.story_cli --story continuity-initiative"
NPROC = 5  # 16 cores divided by 3 concurrent runs

G1 = """tests/test_1c_closeout.py tests/test_1c_reading_pointer.py tests/test_1c_stall_exit.py tests/test_1c_offers.py tests/test_continuity_1c_incident.py tests/test_incident_characterization.py tests/test_richer_1c.py tests/test_richer_1c_voice.py tests/test_scene_1c_grounding.py tests/test_seating.py tests/test_affordance_map.py tests/test_world_placements.py tests/test_delivery_echo.py tests/test_place_scoped_feed.py tests/test_discovery_continuity.py tests/test_observation_prompt.py tests/test_observation_context.py tests/test_1a_kitchen_start.py tests/test_world_model.py tests/test_scene_commands_reach_reveals.py tests/test_late_scene_repro.py tests/test_canon_journey.py tests/test_cue_text_safety.py tests/test_game_path_completion.py tests/test_cue_spent_reveal.py tests/test_stall_exit_audit.py tests/test_judge_input.py""".split()
G1_EXTRA = ["tests/fixtures/scene_commands.json"]
G2 = """tests/test_entry_variants.py tests/test_scene_2a_advantages.py tests/test_scene_2a_corridors.py tests/test_scene_2a_grounding.py tests/test_richer_3a.py tests/test_richer_2b.py tests/test_richer_2c.py tests/test_2c_ledger_guard.py tests/test_3c_cue_chain.py tests/test_spine_expected_reveals.py tests/test_voiceable_knowledge.py tests/test_scene_relative_pacing.py tests/test_package_view_scope.py tests/test_recovery_after_choice.py tests/test_cloudflare_transport.py tests/test_markdown_story_package.py tests/test_web_demo.py tests/test_narration_corpus.py tests/story_source/test_cli_rename.py tests/test_report_telemetry.py tests/test_coverage_ledger.py""".split()
G3 = """tests/test_penalty_rubric.py tests/test_evidence_penalty.py tests/test_verbatim_complication.py tests/test_bench_seeding.py tests/test_evidence_gap_journeys.py tests/test_audit_unbound_item.py tests/test_audit_budget_branches.py""".split()
G3_EXTRA = [
    "bench/checks/penalty_rubric.py",
    "bench/variations/evidence-gap-processing-3c.json",
    "bench/variations/evidence-gap-all-3c.json",
    "docs/retired-code.md",
]

STORY = f"""WHAT CHANGED IN THE STORY (already in this tree; it is the source of truth). The one-time "copy the prisoner numbers" beat in scene 1C was redesigned.
- 1C old: the player copied identification numbers off a board seen from an observation shaft over a processing line (fact processing_numbers_copied, claim k_sl_1c_c_copy_numbers, items identification_numbers and prisoner_number_record, the phrases "observation shaft", "processing line", "prisoner numbers"). All of that is GONE. The catalog item/placement ids identification_numbers and prisoner_number_record, the fact processing_numbers_copied, the fact evidence_gap_processing_numbers and the claim k_sl_1c_c_copy_numbers no longer exist.
- 1C new: a transfer van backs up to the top of the dock ramp and captives in grey blankets walk down it (items transfer_van, blanket_stencils, player_watch, coded_clue). Storylet SL-1C-B shows one blanket numbered C-118-06 (the story variable $designation_group is "C-118"; $friend_designation is "C-118-07"). SL-1C-C: the player crosses the dock and presses her watch into the hooded woman's hand. Claim k_sl_1c_c_reach_her sets fact possible_friend_reached (the watch moves to friend with the text "in the hand of a hooded captive on the ramp"). Claim k_sl_1c_c_secure_route sets possible_friend_unreached. New storylet SL-1C-H "The Last Line" (claim k_sl_1c_h_r1, fact designation_compared, window turns 3 to 4) compares the number seen on the ramp with the player's own number sequence. New beat ramp_closing_1c (fact ramp_closing_warned). Fact captives_confirmed_alive is set by SL-1C-B. Fact service_level_access_known is unchanged in meaning. The possible_friend_reached delivery has no nudge_text (the stall beat does that job) and is no longer delivered in 2A.
- 1A and 1B: the player's wristwatch is now an item (player_watch). 2A: the entry text and outline changed (the bare-wrist sentence replaces the copied-numbers sentence); fact processing_numbers_used_in_confrontation is gone. 2B: variant sl_2b_f has a text_when keyed to designation_compared. 2C and 3A: the wrist/cart tag date reads "already past" instead of "a week old" (2B keeps "a week"). 3A: new fact watch_with_friend and beat watch_with_friend_3a; the wrist_tags placement text changed; four text_when entries in sl_3a_a depend on possible_friend_reached / possible_friend_unreached. 3C: the "could not copy the full set of prisoner numbers" line is gone from beat collapse_3c's say list (two entries remain: development record, then the default); the 3C evidence gap for processing numbers is removed, so only the development-record gap and the marked-site-list gap remain; a new item phase_file ("$secret_system program file", placed among the archive copies) makes the Phase Two file a declared thing, and its cue, fallback and earn_when were reworded.
- About 27 deliveries got new nudge_text lines (fewer "wonders" lines). Entry snapshots under data/stories/continuity-initiative/entry were regenerated and are already correct.

HOW TO READ THE NEW STORY: read raw values straight from the YAML files in data/stories/continuity-initiative/source (scenes/1C.yaml, 1C.match.yaml, and so on) with python or sed. The story CLI `show` resolves variables to names (Kristin, Brandon), so do not use it for raw text. Tests that need the resolved text already use helpers such as story_text(...) or load the package; copy their pattern.

RULES FOR UPDATING A TEST. The test's intent stays; only the story facts it points at change. Replace each removed id or phrase with the nearest new equivalent (for example, the copy-numbers outcome becomes the reach-her outcome: claim k_sl_1c_c_reach_her, fact possible_friend_reached, command wording like "Give the hooded woman my watch."). Never loosen an assertion just to pass, never delete a test to hide a failure, never mark a test skip or xfail. A test that checks behavior that no longer exists in the story (for example a case that exists only for the removed 3C processing-numbers evidence gap, or a pin that only compared old text) may be deleted or rewritten only if its name contains one of: copy_numbers, processing, numbers, shaft. Every other test keeps its name. If a failure is NOT explained by the story change above (a real engine or code bug), do not paper over it: leave that test failing and say so in your final message with the node id and the error.

HARD RULES. Your current working directory IS a git worktree of {REPO}. Edit files here directly. NEVER touch {REPO} itself. FIRST run: [ -e .venv ] || ln -s {REPO}/.venv .venv . THEN apply the story and code work done so far: `git apply {WORK}/base.patch`. Never git commit, never run `uv` (use .venv/bin/python), never call a model or the network, never pass --cov to pytest, never edit anything under data/, .plans/ or scripts/ringer/. Run pytest with `TMPDIR=/tmp PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src .venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n {NPROC} <files>`. Leave changes uncommitted; the check exports the diff as a patch. Time every new test you add (`--durations=5`) and report any over 10 seconds."""


def spec(files, extra, group_text):
    allowed = "\n".join(f"- {f}" for f in files + extra)
    return f"""You are updating existing tests so they match a finished story rewrite. You may change ONLY these files:
{allowed}

{group_text}

{STORY}

DONE WHEN: every file listed above passes. Run them all together with the pytest command above before you finish."""


G1_TEXT = """YOUR GROUP: scene 1C, 1A and shared engine tests that pin old 1C text or ids. Known failures now: about 36 tests in these files fail, mostly on KeyError 'k_sl_1c_c_copy_numbers', the unknown place observation_shaft, old processing-line phrases, a WorldEffectRefusal pin in test_discovery_continuity (the watch effect is now valid: update the assertion only if it pins old text), and ProposalValidationError 'selected knowledge is not eligible' (this comes from the old claim id; switch the claim and the facts it needs).
ADDITIONS THAT ARE REQUIRED (the check greps for each):
1. tests/test_richer_1c.py: add guards (a) SL-1C-B r1 and r2 text each contain the designation "C-118-06" (use the $designation_group variable resolved the way neighbouring tests resolve names, or the literal "C-118-06"), and contain no other designation number; (b) no 1C text outside storylet SL-1C-H contains the friend designation ("C-118-07"); (c) no 1C text contains the phrases "in order" or "in sequence". Name them test_sl_1c_b_names_only_the_ramp_designation, test_friend_designation_appears_only_in_sl_1c_h and test_1c_text_never_says_in_order_or_in_sequence.
2. tests/fixtures/scene_commands.json: line 3 ("Study the prisoners.") stays. The entry that used the old copy-numbers command becomes command "Give the hooded woman my watch." with expected "k_sl_1c_c_reach_her". Add the entry {{"scene": "1C", "true_facts": ["facility_proof", "captives_confirmed_alive"], "command": "Compare the blanket number with my sequence.", "expected": "k_sl_1c_h_r1", "turn_index": 0}}. Keep the JSON valid and keep its existing formatting style. tests/test_scene_commands_reach_reveals.py consumes it; make both pass.
3. tests/test_continuity_1c_incident.py: the incident i_1c_freight_transfer outcomes now follow reach-her (possible_friend_reached) and secure-route (possible_friend_unreached); keep the exclusivity, recovery and enters-2A tests, rewritten for the new outcome."""

G2_TEXT = """YOUR GROUP: 2A, 2B, 2C, 3A, 3C, package-level and hosted-adapter tests that pin old text or ids. Known failures now: about 51 tests in these files fail (entry text of 2A, the old claim id k_sl_1c_c_copy_numbers, 'a week old' text in 3A/2C, collapse_3c say strings, processing_numbers_used, spine expected-reveal ids, the markdown package round trip, hosted transport and recovery-after-choice suites). Several suites are large; run a failing file alone first, find the shared cause, fix it once, then rerun.
ADDITIONS THAT ARE REQUIRED (the check greps for each):
1. tests/test_richer_3a.py (the lines near 531-535): the "week" asserts become "already past". Add twin tests for the sl_3a_a text_when entries: with possible_friend_reached the reunion text includes the watch sentence; with possible_friend_unreached it does not and uses the unreached sentence. Name them test_sl_3a_a_text_when_with_reach and test_sl_3a_a_text_when_without_reach.
2. tests/test_richer_2c.py (near line 115): the "week" term becomes "already past".
3. tests/test_richer_2b.py (near line 114): the "a week" assert stays. Add one twin pair for the sl_2b_f text_when: the extra line appears only when designation_compared is true, and it never names the friend (no "$friend" value and no first name). Name them test_sl_2b_f_text_when_with_designation_compared and test_sl_2b_f_text_when_without_designation_compared.
4. tests/test_entry_variants.py and tests/test_scene_2a_advantages.py: 2A entry text and fact lists.
Pre-existing failures in other files (tests/test_bench_item_facts.py, tests/test_three_c_prefix.py, tests/test_step4_live_cues.py) are NOT yours and are not in your list; do not touch them."""

G3_TEXT = """YOUR GROUP: the retired 3C processing-numbers evidence gap, in bench code and its tests. The evidence-gap fact evidence_gap_processing_numbers no longer exists in the story package (only evidence_gap_development_record and evidence_gap_marked_site_list remain). Known failures now: test_penalty_rubric.py errors with 'story package does not contain all evidence-gap realizations', and several evidence-penalty, verbatim-complication and bench-seeding cases still assume three gaps.
DO THESE (the check verifies each):
1. bench/checks/penalty_rubric.py: drop the "processing" state and the evidence_gap_processing_numbers mapping; the state "all" now means development plus marked. Keep the module's public behavior otherwise unchanged.
2. Delete bench/variations/evidence-gap-processing-3c.json (use git rm via plain deletion of the file). Edit bench/variations/evidence-gap-all-3c.json so its entry facts no longer include evidence_gap_processing_numbers. Add a short dated entry for the deleted variation to docs/retired-code.md in that file's existing format (what it did, why it was removed: the 3C processing-numbers evidence gap was retired with the 1C numbers-beat redesign on 2026-12-09, and bench "all" results no longer compare with earlier runs).
3. Update the seven test files above to the two-gap world: where a test is generic, use another gap fact; where it exists only for the removed gap (names containing "processing"), delete or rewrite it."""

CHECK_TMPL = """set -eo pipefail
start=$(date +%s)
mkdir -p {work}/out
[ -e .venv ] || ln -s {repo}/.venv .venv
if git apply --check {work}/base.patch 2>/dev/null; then echo "base.patch was not applied by the worker"; exit 1; fi
tmpidx=$(mktemp -u)
GIT_INDEX_FILE=$tmpidx git read-tree HEAD
GIT_INDEX_FILE=$tmpidx git apply --cached {work}/base.patch
base=$(GIT_INDEX_FILE=$tmpidx git write-tree)
rm -f $tmpidx
git add -A
git diff --cached $base > {work}/out/{key}.patch
changed=$(git diff --cached --name-only $base)
[ -n "$changed" ] || {{ echo "no changes made"; exit 1; }}
for f in $changed; do
  case " {allowed} " in *" $f "*) ;; *) echo "file not allowed: $f"; exit 1;; esac
done
git diff --cached -U0 $base -- {testfiles} | grep -E '^-[[:space:]]*(async )?def test_' | sed -E 's/^-[[:space:]]*(async )?def (test_[A-Za-z0-9_]*).*/\\2/' | sort -u > {work}/out/{key}.removed || true
git diff --cached -U0 $base -- {testfiles} | grep -E '^\\+[[:space:]]*(async )?def test_' | sed -E 's/^\\+[[:space:]]*(async )?def (test_[A-Za-z0-9_]*).*/\\2/' | sort -u > {work}/out/{key}.added || true
comm -23 {work}/out/{key}.removed {work}/out/{key}.added > {work}/out/{key}.gone
if [ -s {work}/out/{key}.gone ]; then
  bad=$(grep -v -E 'copy_numbers|processing|numbers|shaft' {work}/out/{key}.gone || true)
  [ -z "$bad" ] || {{ echo "tests removed or renamed without an allowed reason:"; echo "$bad"; exit 1; }}
fi
if git diff --cached -U0 $base -- {testfiles} | grep -E '^\\+.*(pytest\\.mark\\.(skip|xfail)|pytest\\.skip\\(|importorskip)'; then echo "a test was skipped or xfailed"; exit 1; fi
{extra_checks}
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
{cli} fmt --check
{cli} names --check
.venv/bin/python -m pytest -q --no-cov -p no:cacheprovider -n {nproc} -rs {testfiles} > {work}/out/{key}.log 2>&1 || {{ tail -150 {work}/out/{key}.log; exit 1; }}
tail -3 {work}/out/{key}.log
! grep -q "is not built yet" {work}/out/{key}.log || {{ echo "a test skipped because a story_source API is missing"; exit 1; }}
skipped=$(grep -o "[0-9]* skipped" {work}/out/{key}.log | grep -o "[0-9]*" || echo 0)
[ "$skipped" -le {max_skipped} ] || {{ echo "skipped $skipped tests, allowed {max_skipped}"; exit 1; }}
pyfiles=$(echo "$changed" | grep "[.]py$" || true)
[ -z "$pyfiles" ] || .venv/bin/ruff format --check $pyfiles
[ -z "$pyfiles" ] || .venv/bin/ruff check $pyfiles
elapsed=$(( $(date +%s) - start ))
[ "$elapsed" -le 480 ] || {{ echo "check took $elapsed s, budget 480 s"; exit 1; }}
echo "ok in $elapsed s"
"""

G1_CHECKS = """grep -q "test_sl_1c_b_names_only_the_ramp_designation" tests/test_richer_1c.py || { echo "missing guard test_sl_1c_b_names_only_the_ramp_designation"; exit 1; }
grep -q "test_friend_designation_appears_only_in_sl_1c_h" tests/test_richer_1c.py || { echo "missing guard test_friend_designation_appears_only_in_sl_1c_h"; exit 1; }
grep -q "test_1c_text_never_says_in_order_or_in_sequence" tests/test_richer_1c.py || { echo "missing guard test_1c_text_never_says_in_order_or_in_sequence"; exit 1; }
.venv/bin/python -c "import json; d=json.load(open('tests/fixtures/scene_commands.json')); rows=d if isinstance(d,list) else d.get('commands', d.get('cases', d)); s=json.dumps(rows); assert 'Give the hooded woman my watch.' in s, 'missing the reach-her command'; assert 'k_sl_1c_c_reach_her' in s, 'missing the reach-her expectation'; assert 'Compare the blanket number with my sequence.' in s, 'missing the compare command'; assert 'k_sl_1c_h_r1' in s, 'missing the SL-1C-H expectation'; assert 'k_sl_1c_c_copy_numbers' not in s, 'old claim id still in the fixture'"
! grep -rn "k_sl_1c_c_copy_numbers\\|observation_shaft\\|processing_numbers_copied" tests/test_1c_closeout.py tests/test_1c_reading_pointer.py tests/test_1c_stall_exit.py tests/test_1c_offers.py tests/test_continuity_1c_incident.py tests/test_incident_characterization.py tests/test_richer_1c.py tests/test_richer_1c_voice.py tests/test_scene_1c_grounding.py tests/test_seating.py tests/test_affordance_map.py tests/test_world_placements.py tests/test_delivery_echo.py tests/test_canon_journey.py || { echo "old 1C ids are still pinned in the tests"; exit 1; }"""

G2_CHECKS = """grep -q "test_sl_3a_a_text_when_with_reach" tests/test_richer_3a.py || { echo "missing twin test_sl_3a_a_text_when_with_reach"; exit 1; }
grep -q "test_sl_3a_a_text_when_without_reach" tests/test_richer_3a.py || { echo "missing twin test_sl_3a_a_text_when_without_reach"; exit 1; }
grep -q "test_sl_2b_f_text_when_with_designation_compared" tests/test_richer_2b.py || { echo "missing twin test_sl_2b_f_text_when_with_designation_compared"; exit 1; }
grep -q "test_sl_2b_f_text_when_without_designation_compared" tests/test_richer_2b.py || { echo "missing twin test_sl_2b_f_text_when_without_designation_compared"; exit 1; }
grep -q "already past" tests/test_richer_3a.py || { echo "3A week asserts did not move to already past"; exit 1; }
grep -q "already past" tests/test_richer_2c.py || { echo "2C week term did not move to already past"; exit 1; }
! grep -rn "k_sl_1c_c_copy_numbers\\|processing_numbers_used\\|observation_shaft" tests/test_entry_variants.py tests/test_scene_2a_advantages.py tests/test_scene_2a_corridors.py tests/test_scene_2a_grounding.py tests/test_2c_ledger_guard.py tests/test_spine_expected_reveals.py tests/test_voiceable_knowledge.py tests/test_recovery_after_choice.py tests/test_markdown_story_package.py || { echo "old ids are still pinned in the tests"; exit 1; }"""

G3_CHECKS = """[ ! -e bench/variations/evidence-gap-processing-3c.json ] || { echo "processing variation was not deleted"; exit 1; }
! grep -q "evidence_gap_processing_numbers" bench/variations/evidence-gap-all-3c.json || { echo "evidence-gap-all-3c.json still lists the processing gap"; exit 1; }
! grep -q "evidence_gap_processing_numbers" bench/checks/penalty_rubric.py || { echo "penalty_rubric.py still maps the processing gap"; exit 1; }
grep -qi "processing" docs/retired-code.md || { echo "docs/retired-code.md has no entry for the retired processing variation"; exit 1; }
.venv/bin/python -c "import json; json.load(open('bench/variations/evidence-gap-all-3c.json'))"
! grep -rn "evidence_gap_processing_numbers\\|evidence-gap-processing-3c" bench --include=*.py --include=*.json || { echo "bench still references the retired gap"; exit 1; }"""

GROUPS = {
    "t5-1c": (G1, G1_EXTRA, G1_TEXT, G1_CHECKS, 23),
    "t5-downstream": (G2, [], G2_TEXT, G2_CHECKS, 0),
    "t5-gap-bench": (G3, G3_EXTRA, G3_TEXT, G3_CHECKS, 0),
}

tasks = []
for key, (files, extra, text, checks, max_skipped) in GROUPS.items():
    allowed = " ".join(files + extra)
    check = CHECK_TMPL.format(
        work=WORK,
        repo=REPO,
        key=key,
        allowed=allowed,
        testfiles=" ".join(files),
        extra_checks=checks,
        cli=f"{REPO}/{CLI}" if False else CLI,
        nproc=NPROC,
        max_skipped=max_skipped,
    )
    tasks.append(
        {
            "key": key,
            "task_type": "code-fix",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=high"],
            "max_attempts": 2,
            "timeout_s": 3000,
            "check_timeout_s": 600,
            "spec": spec(files, extra, text),
            "check": check,
            "expect_files": [f"{WORK}/out/{key}.patch"],
            "verified": "every listed test file passes against the new story, required guards exist, no test was skipped or silently removed, and only the allowed files changed.",
        }
    )

manifest = {
    "run_name": "t5-tests",
    "workdir": WORK,
    "max_parallel": 3,
    "worktrees": True,
    "repo": REPO,
    "tasks": tasks,
}
Path(__file__).with_name("t5-tests-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
