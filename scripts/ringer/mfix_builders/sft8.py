from common import *

# SFT8 (all-scenes screenplay design, step 3): a free replay of every recorded paid reply through today's engine,
# once with SFT5's unplaceable-move rule and once with it switched off, to show the rule changes no recorded result
# for the worse in any scene. Runs after SFT5 (a6125192) and SFT6/SFT7. Script and tests only.
# Prediction checked free before writing (SFT5 at HEAD): the 24 recorded C6 lines of m7-sfa..sfd give 16 improved
# (12 rejected turns now kept, plus 4 kept turns that no longer need a repair) and 8 same, 0 changed.
OUT = ".plans/new-game-plan/step4-run/screenplay-allscenes/replay.md"
GATE_CMD = (".venv/bin/python scripts/mutation_gate.py --base HEAD --paths scripts/screenplay_replay_audit.py "
            "--tests tests/test_screenplay_replay_audit.py --max-mutants 400 --jobs 8 "
            "--exempt scripts/mutation_exemptions/sft8.json")

SPEC = r'''TASK SFT8 (screenplay form in every scene, step 3: a free replay; no model or network call; script and tests only, no runtime code change). Only this one Ringer run is going; parallel pytest at most `-n 16`; `-n 0` for targeted runs. Do NOT touch storygame/ or packages/.

GOAL. The engine now drops, and records, a person's move to a spot the world cannot hold her in (World.unplaceable_move_reason, the turn record's dropped_moves). Show, for free, that this rule changes no recorded paid result for the worse in any scene: replay every recorded reply twice on today's story, with the rule on and with it off, and compare.

THE SCRIPT scripts/screenplay_replay_audit.py (importable as scripts.screenplay_replay_audit):
- Sources: every `.plans/new-game-plan/step4-run/live/lines-*.jsonl`, rows in file order. A row's proof is row["proof"].
  - proof in {"gate_s", "m3", "m4", "m8"}: harness step4_proofs. Cases come from cases.json (key "gate_s" is a list of groups; keys "m3", "m4", "m8" are one group each). The command is the group's command whose "id" == row["case"]. State: storygame.runtime.step4_proofs._prepare_group(group, []), or `_prepare_people_full(group, [], case=command["id"])` for the commands step4_proofs.run_dry prepares that way (read run_dry and copy its rule exactly). Run: `run_draft_line(copy.deepcopy(state), command["text"], model)` with no line_index, as step4_proofs._run_line does.
  - proof starting "m6" or "m7": the cue harness. Cases come from `cases-<proof>.json` when it exists, else from cases-m6.json or cases-m7.json for a proof whose name starts with "m6-before"/"m6-1"/"m7-before" (use the part before "-before" or "-1-"). The group is the one whose "id" == row["case"] (or row["group"] when present). State: storygame.runtime.step4_cues._prepare(group, []). Run: inside `line_settings(group, row["sample"])`'s context, `run_draft_line(copy.deepcopy(state), group["commands"][0]["text"], model, line_index=<its index>)`, exactly as step4_live_cues._run_line does.
  - any other proof (c, probe, probe-smoke, status_trial and the like): status "skipped", reason "not a replayable proof".
  - A row whose group or command is not found: status "stale", reason "no case"; a state that fails to prepare: "stale", reason "setup".
- Model: the recorded raw replies of all the row's records, concatenated in record order, are returned in call order whatever the request kind; when they run out, the model raises `ReplayExhausted` (a module exception), and that replay's status is "diverged".
- Speed: prepare each (harness, group) state once and reuse deep copies (the full replay is about 1,400 rows, twice); a plain replay of the 24 C6 rows takes about 13 s without caching, so cache.
- Rule off: patch `worldkeeper.World.unplaceable_move_reason` to return None (unittest.mock.patch.object) for the whole replay.
- `summary(result) -> list[dict]`: per record, exactly {"outcome", "stop", "refusals": [codes], "dropped_moves": [model_dump of each], "changes": [the record's landed changes, model_dump], "committed_facts", "text"}.
- `classify(off: list[dict], on: list[dict]) -> str`, a pure function: "same" when equal; "improved" when they differ AND every on-record has outcome "committed", no refusals and at least one on-record has dropped_moves, AND some off-record has a refusal code "name_not_available" or "move_refused"; otherwise "changed". (A turn kept only because a person's impossible move was dropped and recorded is an improvement; any other difference is a change the owner must see.)
- `replay_rows(paths) -> list[dict]`: rows with EXACTLY the keys file, proof, case, sample, scene (the last record's scene in the recorded row, or "" when none), status (one of same, improved, changed, diverged, stale, skipped), reason ("" when none), off, on (the two summaries, [] when not run).
- `render_markdown(rows) -> str`: a title "# Replay of recorded replies with the unplaceable-move rule on and off", a blank line, the totals line "replay: <n> rows, <same> same, <improved> improved, <changed> changed, <diverged> diverged, <stale> stale, <skipped> skipped", a per-scene table "| scene | same | improved | changed | diverged | stale |" (scenes sorted, "" shown as "(none)"), then one section per improved or changed row "## <status>: <file> <case> sample <sample>" with the off and on summaries as JSON (indent 1, sort_keys) and each record's text verbatim. Ends with exactly one newline.
- `main(argv=None) -> int`: `--out PATH` (required), optional `--files PATH ...` (default: all lines files); writes the report, prints exactly the totals line, returns 1 when any row is "changed", else 0.
Run it once over all lines files to write ''' + OUT + r''' (keep it). If any row is "changed", do not hide it: stop and report the rows in your final message; the check fails on it.

EXACT NEW TESTS (names exact) in a NEW file tests/test_screenplay_replay_audit.py; add its row to tests/shard_durations.json with its measured seconds. Write them FIRST and see each fail on its assertion; then run the gate below; make every assertion exact so every mutant dies on the first run.
- test_classify_rules: built summaries: equal -> "same"; off rejected with refusal "name_not_available", on committed with no refusals and one dropped move -> "improved"; the same with off code "move_refused" -> "improved"; on committed but without a dropped move -> "changed"; on with a refusal left -> "changed"; on with outcome "rejected" -> "changed"; off whose refusal is "out_of_reach" -> "changed"; a two-record pair where only the second on-record has the dropped move and both on-records are committed -> "improved".
- test_replay_of_the_c6_lines: replay_rows over the four files lines-m7-sfa.jsonl to lines-m7-sfd.jsonl, keeping rows whose case ends "-C6": 24 rows; status "improved" for exactly (arm, sample) a6, b1..b6, c1..c6, d1, d3, d5 (16 rows) and "same" for a1..a5, d2, d4, d6 (8 rows); every improved row's on-records have exactly one dropped move whose person is "Kristin".
- test_replay_sources_and_statuses: a row with proof "probe" -> "skipped" with reason "not a replayable proof"; a cue row with an unknown case -> "stale" with reason "no case"; a cue row whose recorded raw replies are cut to none -> "diverged"; a gate_s row from lines-gate_s.jsonl (its first row) replays to "same" or "improved" (not "stale", not "skipped"); the cases file for proof "m7-before-rename" resolves to cases-m7.json and for "m6-1-before-audit" to cases-m6.json.
- test_render_and_main: render_markdown on two built rows equals an exact expected string written out in the test (one improved row with its section, one same row without); main(["--out", tmp, "--files", <lines-m7-sfd.jsonl>]) returns 0, prints exactly the totals line for that file, writes render_markdown of its rows; main([]) raises SystemExit with code 2; with classify monkeypatched to return "changed", main returns 1.

THE GATE (one command line; mutates every line you add against HEAD):
''' + GATE_CMD + r'''
Create scripts/mutation_exemptions/sft8.json as `[]`. Zero survivors is the goal; at most 2 entries, only for the `if __name__ == "__main__":` block or a mutant that cannot change behaviour, named in your final message. ERRORs "pytest exited 3" on an `if __name__ == "__main__":` line are allowed; no other ERROR.
Edit only: scripts/screenplay_replay_audit.py (new), tests/test_screenplay_replay_audit.py (new), tests/shard_durations.json, scripts/mutation_exemptions/sft8.json (new), ''' + OUT + r''' (new).
'''
names = ["test_classify_rules", "test_replay_of_the_c6_lines", "test_replay_sources_and_statuses", "test_render_and_main"]
CHECK = r'''bad=$(git status --porcelain -- data tests/golden docs storygame packages || true)
[ -z "$bad" ] || { echo "no story, doc or runtime file may change: $bad"; exit 1; }
other_plans=$(git status --porcelain --untracked-files=all -- .plans | awk '{print $NF}' | grep -v -x "''' + OUT + r'''" || true)
[ -z "$other_plans" ] || { echo "only the replay report may change under .plans: $other_plans"; exit 1; }
grep -q '"tests/test_screenplay_replay_audit.py"' tests/shard_durations.json || { echo "the new test file needs its shard_durations row"; exit 1; }
timeout 1500 $PY scripts/screenplay_replay_audit.py --out $W/out/replay.md > $W/out/replay.log 2>&1 || { tail -20 $W/out/replay.log; echo "the replay found a changed result or failed"; exit 1; }
grep -E "^replay: [0-9]+ rows, [0-9]+ same, [0-9]+ improved, 0 changed, " $W/out/replay.log || { cat $W/out/replay.log; exit 1; }
cmp $W/out/replay.md ''' + OUT + r''' || { echo "the committed replay report differs from a fresh run"; exit 1; }
$PY - <<'EOF'
import copy
import json
from pathlib import Path
from unittest import mock

from worldkeeper import World

from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_cues import _prepare, _review_reply, line_settings

R = Path(".plans/new-game-plan/step4-run")
improved = 0
for arm in "abcd":
    groups = {g["id"]: g for g in json.loads((R / f"cases-m7-sf{arm}.json").read_text())["groups"]}
    for line in (R / f"live/lines-m7-sf{arm}.jsonl").read_text().splitlines():
        row = json.loads(line)
        if not row["case"].endswith("-C6"):
            continue
        group = groups[row["case"]]
        state = _prepare(group, [])
        raws = [raw for record in row["records"] for raw in record["raw_replies"]]
        outcomes = []
        for rule_on in (True, False):
            queue = list(raws)

            def model(request, queue=queue):
                return queue.pop(0) if queue else _review_reply()

            index, form = line_settings(group, row["sample"])
            with form:
                if rule_on:
                    result = run_draft_line(copy.deepcopy(state), group["commands"][0]["text"], model, line_index=index)
                else:
                    with mock.patch.object(World, "unplaceable_move_reason", lambda self, a, b: None):
                        result = run_draft_line(copy.deepcopy(state), group["commands"][0]["text"], model, line_index=index)
            outcomes.append([(r.outcome, len(r.dropped_moves)) for r in result.records])
        if outcomes[0] != outcomes[1]:
            improved += 1
assert improved == 16, improved
print("independent C6 replay: 16 rows differ between rule on and off, as predicted")
EOF
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 0 --durations=0 tests/test_screenplay_replay_audit.py > $W/out/durations.log 2>&1 || { tail -30 $W/out/durations.log; exit 1; }
slow=$(awk '/s call / { t=$1; sub(/s$/, "", t); if (t + 0 > 20) print }' $W/out/durations.log)
[ -z "$slow" ] || { echo "a new test takes over 20 s: $slow"; exit 1; }
test -f scripts/mutation_exemptions/sft8.json || { echo "scripts/mutation_exemptions/sft8.json is missing"; exit 1; }
$PY -c "import json; e = json.load(open('scripts/mutation_exemptions/sft8.json')); assert isinstance(e, list) and len(e) <= 2 and all(set(x) == {'file', 'text', 'reason'} and x['reason'].strip() for x in e), e; print(len(e), 'exemptions')"
set +e
timeout 1500 ''' + GATE_CMD.replace(".venv/bin/python", "$PY") + r''' > $W/out/sft8-gate.log 2>&1
gate_status=$?
set -e
grep -q "^baseline passed" $W/out/sft8-gate.log || { tail -20 $W/out/sft8-gate.log; echo "the gate baseline did not pass"; exit 1; }
if grep -E "^SURVIVED" $W/out/sft8-gate.log; then echo "every mutant of the new script must die"; exit 1; fi
$PY - $W/out/sft8-gate.log <<'EOF'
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
[ "$gate_status" -le 2 ] || { tail -20 $W/out/sft8-gate.log; echo "the gate crashed"; exit 1; }
grep -E "^mutation gate" $W/out/sft8-gate.log
'''
allowed = ("^scripts/screenplay_replay_audit\\.py$|^tests/test_screenplay_replay_audit\\.py$|^tests/shard_durations\\.json$"
           "|^scripts/mutation_exemptions/sft8\\.json$|^" + OUT.replace(".", "\\.") + "$")
m = manifest("sft8", SPEC, CHECK, allowed, "Every recorded paid reply replays on today's story with the unplaceable-move rule on and off; no row changes for the worse (0 changed), the C6 lines show exactly the 16 predicted improvements, the report lists each improvement word for word, and every mutant of the new script dies.", names, 5400, 16)
task = m["tasks"][0]
task["check"] = task["check"].replace("-le 1100 ] || { echo \"check took $((end-start)) s, budget 1100 s\"", "-le 2700 ] || { echo \"check took $((end-start)) s, budget 2700 s\"")
assert "budget 2700 s" in task["check"]
task["check_timeout_s"] = 3000
write("sft8", m)
