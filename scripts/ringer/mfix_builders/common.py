import json
REPO = "/home/bcorfman/dev/freytag-forge"
PREAMBLE = r'''Your current working directory IS a git worktree of the repository. Edit only inside it. Never git commit, never run `uv`, never call a model or the network, never pass --cov to pytest, never run `git stash`, never run the whole test suite. First run: [ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv   (only link it; never write anywhere under that path). Then: export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp and use .venv/bin/python. Story source is edited only with the story CLI (`.venv/bin/python -m storygame.story_cli --story continuity-initiative ...`, long text through a Python subprocess with list arguments), then `.venv/bin/python -m storygame.runtime.entry_snapshots write`. People go by first name only in story text; `$name` variables are written as the scene files write them. Write tests first, then the code. Update old tests that pin old behaviour; never weaken a test of behaviour that stays. Never add a test of third-party code. Time every new pytest test (`--durations=10`) and say in your final message if any takes over 10 seconds. A new test FILE needs a row in tests/shard_durations.json (its measured seconds, keys in the file's existing order); the quick tier fails without it. Repository indexing is switched off for you. Read code with rg, grep, sed and Serena's read tools (find_symbol, get_symbols_overview, find_referencing_symbols); do not use Serena's write or onboarding tools. Edit only the files this task names or clearly needs: never delete, rename or rewrite any other file, and never touch other files under .plans. Before you finish, run `.venv/bin/ruff check --fix` and `.venv/bin/ruff format` on every .py file you changed (lines are at most 120 characters), then `.venv/bin/ruff check .`, and fix what it reports. Leave all changes uncommitted.
'''
CHECK_HEAD = r'''set -eu
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
W=/home/bcorfman/dev/ringer-work/%(key)s
[ -z "${RINGER_SELF_CHECK:-}" ] || W=$(mktemp -d /tmp/selfcheck.XXXXXX)
R=.plans/new-game-plan/step4-run
rm -rf $W/out && mkdir -p $W/out
start=$(date +%%s)
.venv/bin/ruff check . || { echo "ruff check failed: fix every reported line before anything else"; exit 1; }
changed_py=$(git status --porcelain | awk '{print $NF}' | grep '\.py$' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
[ -z "$changed_py" ] || .venv/bin/ruff format $changed_py
# fail fast: the tests that mention what changed run first, so an old pinned test fails in about a minute
src_now=$(git status --porcelain | awk '{print $NF}' | grep -E '^(storygame|scripts)/.*\.py$' | grep -v -E '^scripts/(ringer|mutation_gate|impact_scan|context_pack)' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
tests_now=$( { git diff --numstat HEAD -- 'tests/test_*.py' | awk '$1>0{print $3}'; git ls-files --others --exclude-standard -- 'tests/test_*.py'; } | while read f; do [ -f "$f" ] && echo "$f"; done || true)
impacted_now=""
src_old=$(for f in $src_now; do git cat-file -e "HEAD:$f" 2>/dev/null && echo "$f"; done || true)
[ -z "$src_old" ] || impacted_now=$($PY scripts/impact_scan.py --files $src_old --base HEAD --tests-only 2>/dev/null | head -25 || true)
run_now=$(printf '%%s\n' $tests_now $impacted_now | awk 'NF && !seen[$0]++' | tr '\n' ' ' | xargs || true)
[ -z "$run_now" ] || timeout 400 $PY -m pytest -q -p no:cacheprovider -n 6 $run_now > $W/out/impacted.log 2>&1 || { tail -40 $W/out/impacted.log; echo "fix these first: they are the tests that mention what you changed"; exit 1; }
'''
CHECK_TAIL = r'''.venv/bin/ruff check .
changed=$(git status --porcelain | awk '{print $NF}' | grep '\.py$' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
[ -z "$changed" ] || .venv/bin/ruff format $changed
quick_pid=""
trap '[ -z "$quick_pid" ] || kill $quick_pid 2>/dev/null || true' EXIT
if [ "${RINGER_SELF_CHECK_TREE_OK:-}" = 1 ]; then
  echo "quick tier skipped: the worker's self-check passed on these exact files"
else
  timeout 900 $PY scripts/quick_suite.py --also tests/test_entry_snapshots.py tests/test_markdown_story_package.py -- -n %(n)d > $W/out/pytest.log 2>&1 &
  quick_pid=$!
fi
# mutation gate: break only the lines this task added; every breakage must fail a test (or be exempted with a reason in scripts/mutation_exemptions/%(key)s.json)
src_changed=$(git status --porcelain | awk '{print $NF}' | grep -E '^(storygame|scripts)/.*\.py$' | grep -v -E '^scripts/(ringer|mutation_gate|impact_scan|context_pack)' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
tests_changed=$( { git diff --numstat HEAD -- 'tests/test_*.py' | awk '$1>0{print $3}'; git ls-files --others --exclude-standard -- 'tests/test_*.py'; } | while read f; do [ -f "$f" ] && echo "$f"; done || true)
if [ -n "$src_changed" ] && [ -n "$tests_changed" ] && [ "${RINGER_SELF_CHECK_TREE_OK:-}" != 1 ]; then
  src_old=$(for f in $src_changed; do git cat-file -e "HEAD:$f" 2>/dev/null && echo "$f"; done || true)
  impacted=""
  [ -z "$src_old" ] || impacted=$($PY scripts/impact_scan.py --files $src_old --base HEAD --tests-only 2>/dev/null | head -25 || true)
  gate_tests=$(printf '%%s\n' $tests_changed $impacted | awk '!seen[$0]++' | tr '\n' ' ')
  exempt=""; [ ! -f scripts/mutation_exemptions/%(key)s.json ] || exempt="--exempt scripts/mutation_exemptions/%(key)s.json"
  timeout 1200 $PY scripts/mutation_gate.py --base HEAD --paths $src_changed --tests $gate_tests --max-mutants 60 $exempt > $W/out/gate.log 2>&1 || { grep -E "^(SURVIVED|ERROR)|^mutation gate" $W/out/gate.log | head -30; if grep -q "^baseline failed" $W/out/gate.log; then grep -A 40 "^baseline failed" $W/out/gate.log | head -45; fi; echo "mutation gate: add a test that fails for each listed breakage (or, only if it cannot change behaviour, an exemption with a reason in scripts/mutation_exemptions/%(key)s.json)"; exit 1; }
  tail -1 $W/out/gate.log
fi
# the quick tier ran beside the gate: both must pass
if [ -n "$quick_pid" ]; then
  if wait $quick_pid; then
    tail -3 $W/out/pytest.log
  else
    tail -40 $W/out/pytest.log
    exit 1
  fi
  quick_pid=""
fi
end=$(date +%%s)
[ $((end-start)) -le 1100 ] || { echo "check took $((end-start)) s, budget 1100 s"; exit 1; }
[ -z "${RINGER_SELF_CHECK:-}" ] || { echo "self-check passed: Ringer exports the patch when it runs the real check"; exit 0; }
rm .venv
git add -A
git diff --cached --stat | tail -30
git diff --cached > $W/%(key)s.patch
extra=$(git diff --cached --name-only | grep -v -E '%(allowed)s' || true)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
'''
# rebuild every frozen dry run and require it to equal the committed file
DRY_SAME = r'''$PY -m storygame.runtime.step4_proofs dry-run --cases $R/cases.json --out $W/out/gs > $W/out/gs.log 2>&1 &
p_gs=$!
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m6.json --out $W/out/m6 > $W/out/m6.log 2>&1 &
p_m6=$!
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7.json --out $W/out/m7 > $W/out/m7.log 2>&1 &
p_m7=$!
wait $p_gs || { tail -20 $W/out/gs.log; exit 1; }
wait $p_m6 || { tail -20 $W/out/m6.log; exit 1; }
wait $p_m7 || { tail -20 $W/out/m7.log; exit 1; }
cmp $W/out/gs/payloads.jsonl $R/dry/payloads.jsonl || { echo "gate S / M3 / M4 / M8 requests changed"; exit 1; }
cmp $W/out/m6/payloads.jsonl $R/dry/m6/payloads.jsonl || { echo "M6 requests changed"; exit 1; }
cmp $W/out/m7/payloads.jsonl $R/dry/m7/payloads.jsonl || { echo "M7 requests changed"; exit 1; }
'''
FAST_CHECK = r'''set -eu
[ -e .venv ] || ln -s /home/bcorfman/dev/freytag-forge/.venv .venv
export PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp
PY=.venv/bin/python
.venv/bin/ruff check . || { echo "ruff check failed"; exit 1; }
changed_py=$(git status --porcelain | awk '{print $NF}' | grep '\.py$' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
[ -z "$changed_py" ] || .venv/bin/ruff format $changed_py
src_now=$(git status --porcelain | awk '{print $NF}' | grep -E '^(storygame|scripts)/.*\.py$' | grep -v -E '^scripts/(ringer|mutation_gate|impact_scan|context_pack)' | while read f; do [ -f "$f" ] && echo "$f"; done || true)
tests_now=$( { git diff --numstat HEAD -- 'tests/test_*.py' | awk '$1>0{print $3}'; git ls-files --others --exclude-standard -- 'tests/test_*.py'; } | while read f; do [ -f "$f" ] && echo "$f"; done || true)
impacted_now=""
src_old=$(for f in $src_now; do git cat-file -e "HEAD:$f" 2>/dev/null && echo "$f"; done || true)
[ -z "$src_old" ] || impacted_now=$($PY scripts/impact_scan.py --files $src_old --base HEAD --tests-only 2>/dev/null | head -25 || true)
run_now=$(printf '%s\n' $tests_now $impacted_now | awk 'NF && !seen[$0]++' | tr '\n' ' ' | xargs || true)
[ -z "$run_now" ] || timeout 400 $PY -m pytest -q -p no:cacheprovider -n 6 $run_now > /tmp/fast-check-$$.log 2>&1 || { tail -40 /tmp/fast-check-$$.log; exit 1; }
[ -z "$run_now" ] || tail -2 /tmp/fast-check-$$.log
echo "FAST CHECK PASSED (ruff, your new tests, and the tests that mention what you changed). This is NOT the full self-check: run the full one once, at the end."
'''
FAST_LINE = "ITERATING FAST: while you work, run `sh /home/bcorfman/dev/ringer-work/%(key)s/%(key)s.fast.sh` (about a minute: ruff, your new tests and the tests that mention what you changed). It does not replace the full self-check: run the full one named at the end of this brief once, when the fast one passes.\n"
def need_tests(names, roots=("tests",)):
    if not names:
        return ""
    out = ""
    rootlist = " ".join(roots)
    for n in names:
        out += f'grep -rq --include="*.py" "def {n}" {rootlist} || {{ echo "missing test {n}"; exit 1; }}\n'
    ids = " ".join(f"-k {n}" for n in names[:0])
    expr = " or ".join(names)
    out += f'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 {rootlist} -k "{expr}" -rs > $W/out/new.log 2>&1 || {{ tail -30 $W/out/new.log; exit 1; }}
grep -q " passed" $W/out/new.log || {{ tail -20 $W/out/new.log; exit 1; }}
grep -qi "skipped" $W/out/new.log && {{ echo "a new test was skipped"; cat $W/out/new.log | tail -20; exit 1; }}
n=$(grep -oE "[0-9]+ passed" $W/out/new.log | head -1 | cut -d' ' -f1)
[ "$n" -ge {len(names)} ] || {{ echo "only $n of {len(names)} new tests ran"; exit 1; }}
'''
    return out
def manifest(key, spec, check_body, allowed, verified, names, timeout=3000, n=8, roots=("tests",)):
    check = (CHECK_HEAD % {"key": key}) + check_body + need_tests(names, roots) + (CHECK_TAIL % {"key": key, "allowed": allowed + "|^scripts/mutation_exemptions/" + key + "\\.json$", "n": n})
    return {"run_name": "m-fixes-" + key, "repo": REPO, "workdir": f"/home/bcorfman/dev/ringer-work/{key}", "max_parallel": 1, "worktrees": True,
            "tasks": [{"key": key, "engine": "codex", "model": "gpt-5.6-luna", "engine_args": ["-c", "model_reasoning_effort=medium"], "task_type": "code-feature",
                       "max_attempts": 2, "timeout_s": timeout, "check_timeout_s": 1500, "verified": verified, "spec": PREAMBLE + (FAST_LINE % {"key": key}) + spec, "check": check}]}
def write(key, m):
    json.dump(m, open(f"{REPO}/scripts/ringer/mfix-{key}-manifest.json", "w"), indent=2)
    import os
    d = f"/home/bcorfman/dev/ringer-work/{key}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{key}.fast.sh", "w").write(FAST_CHECK)

REFREEZE_SPEC = r'''RE-FREEZE (free, no model): after the change, rebuild every frozen request file and replace the committed ones with the rebuilt ones:
  .venv/bin/python -m storygame.runtime.step4_proofs dry-run --cases .plans/new-game-plan/step4-run/cases.json --out /tmp/rf-gs   -> copy /tmp/rf-gs/payloads.jsonl (and summary.json, dry-run.md if the runner writes them there) over .plans/new-game-plan/step4-run/dry/ (payloads.jsonl is the file; keep the other files in that folder as the runner writes them)
  .venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m6.json --out .plans/new-game-plan/step4-run/dry/m6
  .venv/bin/python -m storygame.runtime.step4_cues dry-run --cases .plans/new-game-plan/step4-run/cases-m7.json --out .plans/new-game-plan/step4-run/dry/m7
Only replace a file when the rebuild differs. Then set each of the four entries of .plans/new-game-plan/step4-run/frozen-sha256.json to the sha256sum of its file (the dry/c/payloads.jsonl entry must stay unchanged; the matcher is not touched). Update pinned values in tests (for example EXPECTED_SCHEMA_HASH in tests/test_package_view_scope.py, entry snapshots via `.venv/bin/python -m storygame.runtime.entry_snapshots write`, and .plans/qualification/coverage-ledger.md if tests/test_coverage_ledger.py says its header counts are stale: regenerate it with the tool that test names). Do not edit any other file under .plans.
'''
DRY_FROZEN = r'''$PY -m storygame.runtime.step4_proofs dry-run --cases $R/cases.json --out $W/out/gs > $W/out/gs.log 2>&1 &
p_gs=$!
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m6.json --out $W/out/m6 > $W/out/m6.log 2>&1 &
p_m6=$!
$PY -m storygame.runtime.step4_cues dry-run --cases $R/cases-m7.json --out $W/out/m7 > $W/out/m7.log 2>&1 &
p_m7=$!
wait $p_gs || { tail -20 $W/out/gs.log; exit 1; }
wait $p_m6 || { tail -20 $W/out/m6.log; exit 1; }
wait $p_m7 || { tail -20 $W/out/m7.log; exit 1; }
cmp $W/out/gs/payloads.jsonl $R/dry/payloads.jsonl || { echo "committed gate S / M3 / M4 / M8 requests differ from a rebuild"; exit 1; }
cmp $W/out/m6/payloads.jsonl $R/dry/m6/payloads.jsonl || { echo "committed M6 requests differ from a rebuild"; exit 1; }
cmp $W/out/m7/payloads.jsonl $R/dry/m7/payloads.jsonl || { echo "committed M7 requests differ from a rebuild"; exit 1; }
python3 - <<'E'
import json,hashlib
f=json.load(open(".plans/new-game-plan/step4-run/frozen-sha256.json"))
for k,v in f.items():
    h=hashlib.sha256(open(k,"rb").read()).hexdigest()
    assert h==v, f"frozen-sha256.json is stale for {k}"
E
git diff --stat -- .plans/new-game-plan/step4-run/frozen-sha256.json | tail -1
EXTRA_PYTEST='tests/test_richer_*.py tests/test_package_view_scope.py tests/test_coverage_ledger.py tests/test_markdown_story_package.py tests/test_speaker_presence.py tests/test_delivery_restatement.py tests/test_voiceable_knowledge.py tests/test_scene_relative_pacing.py'
timeout 700 $PY -m pytest -q -p no:cacheprovider -n 8 $EXTRA_PYTEST > $W/out/extra.log 2>&1 || { tail -40 $W/out/extra.log; exit 1; }
tail -2 $W/out/extra.log
'''

import subprocess as _sp
def _run_script(*args):
    return _sp.run([REPO + "/.venv/bin/python", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.rstrip()
def pack(files, symbols=()):
    """Outline of source files for a spec: saves the worker its first orientation calls."""
    cmd = ["scripts/context_pack.py", *files] + (["--symbols", *symbols] if symbols else [])
    return "OUTLINE OF THE FILES YOU WILL EDIT (line ranges are for orientation; read the code before editing):\n" + _run_script(*cmd)
def impact(files, names, max_lines=2):
    """Tests that mention the names a change touches: the worker must update any list that pins them."""
    out = _run_script("scripts/impact_scan.py", "--files", *files, "--base", "HEAD", "--names", *names, "--max-lines", str(max_lines))
    return "TESTS THAT MENTION THE NAMES THIS CHANGE TOUCHES (check each for a pinned list of fields, ids or counts that must change with it):\n" + out
