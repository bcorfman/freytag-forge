from common import *

# SFT7 (all-scenes screenplay design, step 2): a free audit of the screenplay-form request in every scene of both
# stories. Runs after SFT5 and SFT6 are applied. Script and test only; no runtime code changes.
# Feasibility checked free before writing: all 16 gate S groups in cases.json prepare through
# storygame.runtime.step4_cues._prepare with their first command added to the prelude (scenes LH1A, 1A x2, 1B,
# 1C x2, 2A, 2B, 2C x2, 3A x2, 3B x2, 3C x2); Lighthouse 1B (no gate S group) prepares at its entry.
OUT = ".plans/new-game-plan/step4-run/screenplay-allscenes/audit.md"
GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths scripts/screenplay_scene_audit.py "
            "--tests tests/test_screenplay_scene_audit.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft7.json")

SPEC = r'''TASK SFT7 (screenplay form in every scene, step 2: a free audit; no model or network call; script and tests only, no runtime code change). Only this one Ringer run is going; any parallel pytest uses at most `-n 16`; use `-n 0` for targeted runs. Do NOT touch storygame/ or packages/ at all.

GOAL. For every scene of both stories, show exactly what the screenplay form (arm B) adds to today's request (arm A), and flag anything that broke the 1C trial or could leak. Brandon's rule: every scene must work with the form, and every rule is story-agnostic.

THE SCRIPT scripts/screenplay_scene_audit.py (importable as scripts.screenplay_scene_audit), with these functions:
- `audit_groups() -> list[dict]`: the 16 groups of `.plans/new-game-plan/step4-run/cases.json` key "gate_s", in file order, each turned into a cue group `{**group, "cue": "nudge_follow", "prelude": [*group["prelude"], group["commands"][0]["text"]], "expect_lines": [], "samples": 1, "commands": [{"id": group["id"] + "-audit", "text": group["commands"][1]["text"]}]}`, followed by one more group for Lighthouse 1B, which has no gate S group: {"id": "S-LH1B-entry", "story": "lighthouse-keeper-discovery", "scene": "1B", "visit": "first", "cue": "nudge_follow", "prelude": [], "expect_lines": [], "samples": 1, "commands": [{"id": "S-LH1B-entry-audit", "text": "Look around the lamp room."}]}. 17 groups in all.
- `not_known_yet_for(story: str, scene: str) -> list[str]`: ["The number under the hooded woman's hood."] for ("continuity-initiative", "1C"), else [] (owner decision: NOT KNOWN YET stays 1C-only for now). This is the only story-specific line in the script; it is a test input, not a rule.
- `audit_row(group) -> dict`: prepare the state with storygame.runtime.step4_cues._prepare; run the command once with `run_draft_line(copy.deepcopy(state), text, model)` (no line_index: the command is its own line) with a model returning `_final_reply(request, group)` and keeping the last non-review payload, once without the switch (A) and once inside `screenplay_form(not_known_yet_for(...))` (B). It returns a dict with EXACTLY the keys: id, story, scene, visit, command, a_user, b_user, a_system, b_system, standing_facts, already_shown, not_known_yet, flags, error. standing_facts, already_shown and not_known_yet are B's payload lists ([] when absent). error is None, or the text of a ValueError raised while building B (then the B fields are empty and flags == ["error"]).
- `flags_for(standing_facts, already_shown, not_known_yet, situation, blocked, a_size, b_size, a_trimmed, b_trimmed) -> list[str]`: a pure function returning, in this order, each that applies:
  - "sub-position": standing_facts has an item other than `situation` (a person line from the world's place text);
  - "quoted-line": an already_shown item contains a straight double quote or a curly quote (U+201C or U+201D);
  - "leak": an item of any of the three lists has `contains_blocked(item, blocked)` not None;
  - "size": b_size > REQUEST_LIMIT_BYTES (storygame.runtime.draft_request) or b_trimmed > a_trimmed;
  - "no-not-known": not_known_yet is empty.
  In audit_row, blocked is `blocked_terms_for_state(package, scene, [ids of the committed knowledge in the B request's state])` (from SFT6; the committed ids come from `KnowledgeProjector().project(state, PLAYER_AUDIENCE, command).committed_knowledge`), sizes are `len(json.dumps(payload))` and trimmed counts are the last record's request_trimmed.
- `render_markdown(rows) -> str`: a title line "# Screenplay form audit: every scene", a blank line, a table header "| id | story | scene | visit | command | standing | shown | not known | flags |" and its separator, one row per audit row (the three counts are list lengths; flags joined with ", " or "none"), then for each row a section "## <id>" with "COMMAND: <command>" and, for each of the three lists in order, the heading ("STANDING FACTS:", "ALREADY SHOWN:", "NOT KNOWN YET:") and its items as "- <item>" lines, verbatim; a row with an error shows "ERROR: <error>". Text ends with exactly one newline.
- `main(argv=None) -> int`: `--out PATH` (required) writes render_markdown(rows) for all 17 groups; prints exactly "audit written: <n> rows, <e> errors"; returns 1 when any row has an error, else 0.
Run it once to write ''' + OUT + r''' (keep the file).

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_scene_audit.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate below; make every assertion exact so every mutant dies on the first run.
- test_flags_for_each_rule: on built inputs: no person line, no quotes, nothing blocked, small sizes, a NOT KNOWN YET line -> []; each condition alone gives exactly its one flag (["sub-position"], ["quoted-line"] for a straight quote and again for each curly quote, ["leak"] for a blocked term in each of the three lists in turn, ["size"] for b_size == REQUEST_LIMIT_BYTES + 1 and again for b_trimmed == a_trimmed + 1, ["no-not-known"]); b_size == REQUEST_LIMIT_BYTES and b_trimmed == a_trimmed give no "size"; all five together come back in the order sub-position, quoted-line, leak, size, no-not-known; a situation of "" and standing_facts ["x"] gives "sub-position".
- test_audit_covers_every_scene: audit_groups() has 17 groups; the (story, scene) pairs cover all 9 continuity-initiative scenes 1A to 3C and lighthouse-keeper-discovery 1A and 1B; the last group is S-LH1B-entry.
- test_audit_rows_are_a_plus_only_the_new_lines: for every row of [audit_row(g) for g in audit_groups()]: error is None; the B user lines with the three blocks removed (each heading line and its "- " item lines) equal the A user lines; the B system lines with every BRIEFING_LINES line removed equal the A system lines; a second A build of the same group gives the same a_user (switch off is stable); not_known_yet == not_known_yet_for(story, scene); the 1C rows have "no-not-known" not in flags and every other row has it.
- test_render_markdown_and_main: render_markdown on two built rows (one with an error) equals an exact expected string you write out in the test; main(["--out", tmp]) returns 0, prints exactly "audit written: 17 rows, 0 errors\n" and writes render_markdown of the 17 rows; main with a monkeypatched audit_row raising for one row through the error path returns 1; main([]) raises SystemExit with code 2.

THE GATE (one command line; mutates every line you add against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft7.json as `[]`. Zero survivors is the goal; at most 2 entries, only for the `if __name__ == "__main__":` block or a mutant that cannot change behaviour, named in your final message. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
Edit only: scripts/screenplay_scene_audit.py (new), tests/test_screenplay_scene_audit.py (new), tests/shard_durations.json, scripts/mutation_exemptions/sft7.json (new), ''' + OUT + r''' (new).
'''
names = ["test_flags_for_each_rule", "test_audit_covers_every_scene", "test_audit_rows_are_a_plus_only_the_new_lines",
         "test_render_markdown_and_main"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs storygame packages || true)
[ -z "$bad" ] || { echo "no story, doc or runtime file may change: $bad"; exit 1; }
other_plans=$(git status --porcelain --untracked-files=all -- .plans | awk '{print $NF}' | grep -v -x "''' + OUT + r'''" || true)
[ -z "$other_plans" ] || { echo "only the audit file may change under .plans: $other_plans"; exit 1; }
grep -q '"tests/test_screenplay_scene_audit.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
timeout 600 $PY scripts/screenplay_scene_audit.py --out $W/out/audit.md > $W/out/audit.log 2>&1 || { tail -20 $W/out/audit.log; echo "the audit found an error or failed"; exit 1; }
grep -x "audit written: 17 rows, 0 errors" $W/out/audit.log || { cat $W/out/audit.log; exit 1; }
cmp $W/out/audit.md ''' + OUT + r''' || { echo "the committed audit file differs from a fresh run"; exit 1; }
$PY - $W/out/audit.md <<'EOF'
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text(encoding="utf-8")
rows = [line for line in text.splitlines() if line.startswith("| S-")]
assert len(rows) == 17, len(rows)
scenes = {(r.split("|")[2].strip(), r.split("|")[3].strip()) for r in rows}
want = {("continuity-initiative", s) for s in ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")}
want |= {("lighthouse-keeper-discovery", "1A"), ("lighthouse-keeper-discovery", "1B")}
assert scenes == want, scenes ^ want
assert "ERROR:" not in text
for row in rows:
    scene = row.split("|")[3].strip()
    story = row.split("|")[2].strip()
    flags = row.split("|")[9]
    assert ("no-not-known" in flags) == (not (story == "continuity-initiative" and scene == "1C")), row
print("audit covers 17 states in 11 scenes, no errors")
EOF
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_scene_audit.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft7.json || { echo "scripts/mutation_exemptions/sft7.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft7.json')); assert isinstance(e, list) and len(e) <= 2 and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() for x in e), e; print(len(e), 'exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft7-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft7-gate.log || { tail -20 $W/out/sft7-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft7-gate.log; then echo "every mutant of the new script must die"; exit 1; fi
$PY - $W/out/sft7-gate.log <<'EOF'
import re
import sys
from pathlib import Path

bad = []
for line in Path(sys.argv[1]).read_text().splitlines():
    match = re.match(r"ERROR (\S+):(\d+) ", line)
    if match is None:
        continue
    source = Path(match.group(1)).read_text().splitlines()[int(match.group(2)) - 1].strip()
    if source != 'if __name__ == "__main__":':
        bad.append(line)
assert not bad, f"errors outside the __main__ guard: {bad}"
print("only __main__-guard errors")
EOF
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft7-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft7-gate.log
'''
allowed = ("^scripts/screenplay_scene_audit\\.py$|^tests/test_screenplay_scene_audit\\.py$|^tests/shard_durations\\.json$"
           "|^scripts/mutation_exemptions/sft7\\.json$|^" + OUT.replace(".", "\\.").replace("/", "/") + "$")
m = manifest("sft7", SPEC, CHECK, allowed, "A free audit renders arm A and arm B in 17 states covering all 11 scenes of both stories, shows every added line word for word with story-agnostic flags (sub-position, quoted-line, leak, size, no-not-known), finds no build error, and every mutant of the new script dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft7", m)
