from common import *

# SFT10 (all-scenes screenplay design): the per-scene scorer for the one-command sweep (m7-sfi = A2, m7-sfj = B2,
# 3 samples per scene, 11 scenes). Runs after SFT9 (the sweep cases and pinned dry requests exist). Script and tests
# only. Pass bar per scene, frozen in .plans/new-game-plan/screenplay-form-allscenes-design.md: no new rejection, no
# leak, no retelling of ALREADY SHOWN; every dropped move listed; every reply read word for word.
GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths scripts/screenplay_sweep_score.py "
            "--tests tests/test_screenplay_sweep_score.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft10.json")

SPEC = r'''TASK SFT10 (screenplay form in every scene: the per-scene sweep scorer; free, no model or network call; script and tests only, no runtime change). Only this one Ringer run is going; `-n 0` for targeted runs. Do NOT touch storygame/ or packages/.

GOAL. Score the paid one-command sweep per scene, A2 (proof m7-sfi) against B2 (proof m7-sfj), and print every reply word for word. The live lines files do not exist yet (the paid run comes later), so everything is tested on built rows plus the committed cases files and frozen requests. Story-agnostic: no story or scene name in the rules.

THE SCRIPT scripts/screenplay_sweep_score.py (importable as scripts.screenplay_sweep_score). Reuse `_words`, `_shares_run`, `_last` and `_model_words` from scripts/screenplay_trial_score.py (import them; do not copy).
- Inputs: the two lines files (`live/lines-m7-sfi.jsonl`, `live/lines-m7-sfj.jsonl`), the two cases files (`cases-m7-sfi.json`, `cases-m7-sfj.json`) and B's frozen requests (`dry/m7-sfj/payloads.jsonl`), all under .plans/new-game-plan/step4-run by default.
- Scene of a row: the group whose id == row["case"] in that arm's cases file gives story and scene; the scene tag is the id suffix after the last "-" (for example "2A", "LH1B").
- Scene context, one per scene tag, `scene_context(group_b, payload_b) -> dict` with exactly the keys tag, story, scene, known_ids, standing, shown, pacing_texts: prepare B's group state with storygame.runtime.step4_cues._prepare; known_ids = the ids of `KnowledgeProjector().project(state, PLAYER_AUDIENCE, "").committed_knowledge`; standing and shown = B's frozen request payload's "standing_facts" and "already_shown" lists for sample 1 of that group ([] when absent); pacing_texts = every realization text of that story's pacing events whose scene_id is the scene. The story package comes from the story-root map in storygame.runtime.step4_proofs (`_STORY_ROOTS`). Both arms are scored against the SAME context (B's), so the comparison is fair.
- `line_flags(row, context, package) -> dict` with EXACTLY the keys tag, arm, sample, command, model_words, published, committed, rejected, refusals, dropped_moves, leak_terms, retell, carry_standing, carry_shown:
  - committed: row["stop"] is None and every record's outcome == "committed" and no record has refusals;
  - rejected: some record's outcome == "rejected";
  - refusals: the codes of every record's refusals, in order; dropped_moves: every record's dropped_moves entries, in order (each as recorded);
  - leak_terms: sorted terms of `blocked_terms_for_state(package, scene, context["known_ids"])` (storygame.runtime.draft_screenplay) that `contains_blocked(model_words, {term})` finds;
  - retell: model words share a run of 8 consecutive words (the `_words` rule) with any item of context["shown"];
  - carry_standing / carry_shown: model words share a run of 5 consecutive words with any item of context["standing"] / context["shown"] (information, not a fault);
  - command: the arm's cases-file command text for the group.
- `scene_totals(lines) -> dict` per tag and arm: lines, committed, rejected, refusals (count of lines with any), dropped (total dropped moves), leak (lines with leak_terms), retell, carry_standing, carry_shown.
- `verdicts(totals) -> dict` per tag: {"pass": bool, "reasons": list} with reasons in this order: "new rejection" when B rejected > A rejected; "leak" when B leak > 0; "retelling" when B retell > 0. pass is True exactly when reasons is empty. A tag with no B lines gets {"pass": False, "reasons": ["no lines"]}. Plus a top-level "overall": True only when every tag passes.
- `replies_markdown(lines) -> str`: for each tag in sorted order "## <tag>", then for arm "a" then "b" and samples ascending: "### <tag> <arm> sample <n>" + (" (committed)" or " (not committed)"), then the lines "COMMAND: <command>", "MODEL WORDS: <model_words>", "PUBLISHED: <published>", "DROPPED MOVES: <json.dumps(list)>", "FLAGS: <comma list of rejected, retell, carry_standing, carry_shown that are true, then the leak terms>" or "FLAGS: none". Every text verbatim; ends with exactly one newline.
- CLI `main(argv=None) -> int`, subcommands each with `--out PATH` (required) and optional overrides of the five input paths (`--a`, `--b`, `--cases-a`, `--cases-b`, `--dry-b`): `score` writes JSON {"lines": [...], "totals": ..., "verdicts": ...} as `json.dumps(value, indent=2, sort_keys=True) + "\n"` and prints exactly "sweep scored: <n> lines, <passed> of <tags> scenes pass"; `replies` writes replies_markdown and prints exactly "sweep replies written: <n> lines". Return 0. A missing input file raises SystemExit with code 2 and a message naming the file.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_sweep_score.py; add its row to tests/shard_durations.json with its measured seconds. Build rows in the lines-file shape (copy one row's shape from .plans/new-game-plan/step4-run/live/lines-m7-sfa.jsonl). Write them FIRST and see each fail on its assertion; then run the gate below; every assertion exact so every mutant dies on the first run.
- test_line_flags_each_rule: one built context; a clean committed row -> committed True, rejected False, refusals [], dropped_moves [], leak_terms [], retell False, carry_standing False, carry_shown False; then each change alone flips exactly its own field: a stop "cap" or a record outcome "noncommitted" or one refusal -> committed False (and refusals lists the code); an outcome "rejected" -> rejected True; a dropped move {"person": "Kristin", "target": "x", "reason": "no_such_place"} listed; model words with a blocked term -> leak_terms == [that term]; 8 words copied from a shown item -> retell True and carry_shown True; 7 copied -> retell False and carry_shown True; 5 words from a standing item -> carry_standing True; 4 -> False.
- test_scene_contexts_from_the_real_sweep: for the 11 groups of the committed cases-m7-sfj.json with the committed dry/m7-sfj payloads: tags in cases-file order; the 2A context's blocked terms (blocked_terms_for_state with its known_ids) do not contain "facility gate", while the 1C context's contain "c-118-07"; the 1C context's standing list equals the sfj 1C request's "standing_facts"; every context's pacing_texts are exactly that scene's realization texts.
- test_totals_and_verdicts: built lines for two tags: tag X with B rejected 1 vs A 0 -> reasons ["new rejection"]; with B rejected 1 vs A 1 -> pass; B leak 1 -> ["leak"]; B retell 1 -> ["retelling"]; all three -> ["new rejection", "leak", "retelling"]; tag Y with no B lines -> ["no lines"]; overall False when any tag fails and True when all pass; totals count dropped moves as a sum (two dropped in one line and one in another -> 3).
- test_replies_markdown_exact: two built lines (one per arm, one with a dropped move and a leak term) give an exact expected string written out in the test.
- test_cli_exact: with built lines files and the committed cases and dry files, `main(["score", "--out", out, "--a", la, "--b", lb])` returns 0, prints exactly "sweep scored: <n> lines, <p> of <t> scenes pass\n", writes the exact JSON text rule; `replies` prints exactly "sweep replies written: <n> lines\n"; `main([])` and `main(["score"])` raise SystemExit with code 2; a missing --a file raises SystemExit with code 2 naming the path; a subprocess run of the script file with `replies --out X --a la --b lb` exits 0 and writes X.

THE GATE (one command line; mutates every line you add against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft10.json as `[]`. Zero survivors is the goal; at most 2 entries, only for the `if __name__ == "__main__":` block or a mutant that cannot change behaviour, named in your final message. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
Edit only: scripts/screenplay_sweep_score.py (new), tests/test_screenplay_sweep_score.py (new), tests/shard_durations.json, scripts/mutation_exemptions/sft10.json (new).
'''
names = ["test_line_flags_each_rule", "test_scene_contexts_from_the_real_sweep", "test_totals_and_verdicts",
         "test_replies_markdown_exact", "test_cli_exact"]
CHECK = r'''bad=$(git status --porcelain --untracked-files=all -- data tests/golden docs storygame packages .plans || true)
[ -z "$bad" ] || { echo "no story, plan, doc or runtime file may change: $bad"; exit 1; }
grep -q '"tests/test_screenplay_sweep_score.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
test -f .plans/new-game-plan/step4-run/cases-m7-sfj.json || { echo "SFT9 must be applied first: cases-m7-sfj.json is missing"; exit 1; }
if grep -n -E '"(1A|1B|1C|2A|2B|2C|3A|3B|3C|LH1A|LH1B)"|continuity|lighthouse|Kristin' scripts/screenplay_sweep_score.py; then echo "the scorer must be story-agnostic"; exit 1; fi
$PY - <<'EOF'
import json
from pathlib import Path

from scripts import screenplay_sweep_score as sweep

R = Path(".plans/new-game-plan/step4-run")
groups = json.loads((R / "cases-m7-sfj.json").read_text())["groups"]
payloads = {}
for line in (R / "dry/m7-sfj/payloads.jsonl").read_text().splitlines():
    row = json.loads(line)
    if row["sample"] == 1:
        payloads[row["case"]] = row["payload"]
contexts = [sweep.scene_context(g, payloads[g["id"]]) for g in groups]
assert [c["tag"] for c in contexts] == [g["id"].rsplit("-", 1)[1] for g in groups]
assert all(set(c) == {"tag", "story", "scene", "known_ids", "standing", "shown", "pacing_texts"} for c in contexts)
one_c = next(c for c in contexts if c["tag"] == "1C")
assert one_c["standing"] == payloads[next(g["id"] for g in groups if g["id"].endswith("-1C"))].get("standing_facts", [])
print("scene contexts built for all", len(contexts), "sweep groups")
EOF
timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_sweep_score.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft10.json || { echo "scripts/mutation_exemptions/sft10.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft10.json')); assert isinstance(e, list) and len(e) <= 2 and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() for x in e), e; print(len(e), 'exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft10-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft10-gate.log || { tail -20 $W/out/sft10-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft10-gate.log; then echo "every mutant of the new script must die"; exit 1; fi
$PY - $W/out/sft10-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft10-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft10-gate.log
'''
allowed = ("^scripts/screenplay_sweep_score\\.py$|^tests/test_screenplay_sweep_score\\.py$|^tests/shard_durations\\.json$"
           "|^scripts/mutation_exemptions/sft10\\.json$")
m = manifest("sft10", SPEC, CHECK, allowed, "A story-agnostic per-scene scorer for the one-command sweep compares A2 and B2 against the same scene context (commits, rejections, refusals, dropped moves, leak scan against the scene's known knowledge, retelling, carry-over), gives per-scene verdicts on the frozen bar, prints every reply word for word, and every mutant of the new script dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft10", m)
